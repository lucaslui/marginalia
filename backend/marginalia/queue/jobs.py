"""The Postgres-backed queue itself (`docs/spec/decisions/queueing-and-streaming.md`):
idempotent enqueue keyed on a client-generated message id, and the `FOR UPDATE SKIP
LOCKED` claim query a worker uses to safely pick up a `pending` Job while other workers
run concurrently.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from marginalia.queue import conversations as conversations_repository
from marginalia.queue.models import Job as JobModel
from marginalia.queue.models import JobStatus


@dataclass(frozen=True)
class Job:
    id: UUID
    message_id: UUID
    status: JobStatus
    claimed_at: datetime | None
    claimed_by: str | None
    completed_at: datetime | None
    error_message: str | None
    created_at: datetime


async def get(session: AsyncSession, job_id: UUID) -> Job | None:
    model = await session.get(JobModel, job_id)
    return _from_model(model) if model is not None else None


async def get_by_message_id(session: AsyncSession, message_id: UUID) -> Job | None:
    result = await session.execute(select(JobModel).where(JobModel.message_id == message_id))
    model = result.scalar_one_or_none()
    return _from_model(model) if model is not None else None


async def send_message(
    session: AsyncSession, *, conversation_id: UUID, message_id: UUID, content: str
) -> Job:
    """Idempotent on `message_id` (the Researcher's client-generated id,
    `docs/spec/decisions/queueing-and-streaming.md`): a retry/duplicate send returns the
    already-enqueued Job instead of creating a second Message/Job pair. The sequential
    case (the same id sent twice, one after the other) is caught by the upfront lookup
    below; the concurrent case (two requests racing on the same id) is caught by the
    database's own unique constraint on `messages.id`/`jobs.message_id` via the
    `IntegrityError` fallback — both land on the same Job row either way.
    """
    existing = await get_by_message_id(session, message_id)
    if existing is not None:
        return existing

    savepoint = await session.begin_nested()
    try:
        await conversations_repository.create_researcher_message(
            session, message_id=message_id, conversation_id=conversation_id, content=content
        )
        model = JobModel(message_id=message_id, status=JobStatus.PENDING)
        session.add(model)
        await session.flush()
    except IntegrityError:
        await savepoint.rollback()
        existing = await get_by_message_id(session, message_id)
        if existing is None:
            raise
        return existing
    await session.refresh(model)
    return _from_model(model)


async def claim_next(session: AsyncSession, *, worker_id: str) -> Job | None:
    """Atomically claims the oldest `pending` Job, skipping any row another worker
    already has locked (`FOR UPDATE SKIP LOCKED`) rather than blocking on it — the
    mechanism that lets several worker processes run concurrently against the same
    queue without double-processing a Job. One UPDATE statement, so the claim and the
    lock-skip happen as a single atomic operation the database itself serializes;
    callers must still commit promptly afterwards to release the row for visibility.
    """
    next_job_id = (
        select(JobModel.id)
        .where(JobModel.status == JobStatus.PENDING)
        .order_by(JobModel.created_at)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    result = await session.execute(
        update(JobModel)
        .where(JobModel.id == next_job_id.scalar_subquery())
        .values(status=JobStatus.IN_PROGRESS, claimed_at=datetime.now(UTC), claimed_by=worker_id)
        .returning(JobModel)
    )
    model = result.scalar_one_or_none()
    return _from_model(model) if model is not None else None


async def mark_completed(session: AsyncSession, job_id: UUID) -> Job:
    return await _update_status(
        session, job_id, status=JobStatus.COMPLETED, error_message=None, completed=True
    )


async def mark_failed(session: AsyncSession, job_id: UUID, *, error_message: str) -> Job:
    return await _update_status(
        session, job_id, status=JobStatus.FAILED, error_message=error_message, completed=True
    )


async def _update_status(
    session: AsyncSession,
    job_id: UUID,
    *,
    status: JobStatus,
    error_message: str | None,
    completed: bool,
) -> Job:
    model = await session.get(JobModel, job_id)
    if model is None:
        raise ValueError(f"Job {job_id} not found")
    model.status = status
    model.error_message = error_message
    if completed:
        model.completed_at = datetime.now(UTC)
    await session.flush()
    await session.refresh(model)
    return _from_model(model)


def _from_model(model: JobModel) -> Job:
    return Job(
        id=model.id,
        message_id=model.message_id,
        status=model.status,
        claimed_at=model.claimed_at,
        claimed_by=model.claimed_by,
        completed_at=model.completed_at,
        error_message=model.error_message,
        created_at=model.created_at,
    )
