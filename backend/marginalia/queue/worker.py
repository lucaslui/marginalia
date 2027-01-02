"""The worker loop: claim a Job, run it through a `GraphExecutor`, append/stream its
events, and record the outcome (`docs/spec/decisions/queueing-and-streaming.md`).
`process_next` does exactly one Job and returns whether it found one — the unit both
`marginalia worker` (looping it forever, see `cli.py`) and tests (per the
`worker-testing` skill, calling it directly against a fake executor, with no CLI process
to spawn) drive.

Each event is appended and committed one at a time, not batched at the end — that's
what lets a connected SSE client see a step as soon as it happens rather than only once
the whole Job finishes. The claim itself commits immediately, before the (potentially
slow, real-model-calling) executor runs, so the row lock it held is released right away
and doesn't block other workers from claiming a different pending Job in the meantime.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marginalia.queue import conversations as conversations_repository
from marginalia.queue import events as events_repository
from marginalia.queue import jobs as jobs_repository
from marginalia.queue.executor import ExecutionRequest, GraphExecutor

logger = logging.getLogger(__name__)


async def process_next(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    executor: GraphExecutor,
    worker_id: str,
) -> bool:
    """Claims and fully processes at most one `pending` Job. Returns `False` when there
    was none to claim (the caller decides how long to wait before trying again)."""
    async with session_factory() as session:
        job = await jobs_repository.claim_next(session, worker_id=worker_id)
        await session.commit()
        if job is None:
            return False

        message = await conversations_repository.get_message(session, job.message_id)
        if message is None:
            raise ValueError(f"Job {job.id}'s Message {job.message_id} not found")
        conversation = await conversations_repository.get_conversation(
            session, message.conversation_id
        )
        if conversation is None:
            raise ValueError(f"Message {message.id}'s Conversation not found")

    request = ExecutionRequest(
        job_id=job.id,
        thread_id=str(conversation.id),
        knowledge_base_id=conversation.knowledge_base_id,
        question=message.content,
    )

    final_message: dict[str, Any] | None = None
    try:
        for event in executor.run(request):
            async with session_factory() as session:
                await events_repository.append(
                    session, job_id=job.id, event_type=event.type, payload=event.data
                )
                await session.commit()
            if event.type == "message":
                final_message = event.data
    except Exception as exc:  # noqa: BLE001 - any executor failure fails the Job, not the worker
        logger.exception("Job %s failed", job.id)
        async with session_factory() as session:
            await events_repository.append(
                session, job_id=job.id, event_type="error", payload={"message": str(exc)}
            )
            await jobs_repository.mark_failed(session, job.id, error_message=str(exc))
            await session.commit()
        return True

    async with session_factory() as session:
        if final_message is not None:
            await conversations_repository.create_assistant_message(
                session,
                conversation_id=conversation.id,
                content=str(final_message.get("content", "")),
                citations=list(final_message.get("citations", [])),
            )
        await events_repository.append(session, job_id=job.id, event_type="done", payload={})
        await jobs_repository.mark_completed(session, job.id)
        await session.commit()
    return True


async def run_forever(
    session_factory: async_sessionmaker[AsyncSession],
    *,
    executor: GraphExecutor,
    worker_id: str,
    poll_interval: float = 1.0,
) -> None:
    """The `marginalia worker` CLI command's loop (`cli.py`) — not used by tests, which
    drive `process_next` directly against a scripted event sequence (`worker-testing`
    skill) instead of spinning up a real polling loop."""
    while True:
        claimed = await process_next(session_factory, executor=executor, worker_id=worker_id)
        if not claimed:
            await asyncio.sleep(poll_interval)
