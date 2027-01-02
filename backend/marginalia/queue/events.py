"""The SSE event log for a Job, published through Postgres LISTEN/NOTIFY
(`docs/spec/decisions/queueing-and-streaming.md`). Every event a `GraphExecutor`
produces is appended here *and* persisted durably before a client ever sees it — that
persistence, not the `NOTIFY` itself, is what makes reconnect-catch-up possible: a
client that reconnects mid-stream replays whatever is in the table after its last seen
id, then keeps listening for new rows the same way a first-time client would.

`NOTIFY` only wakes a listener up sooner than the next poll tick; it carries no payload
a listener trusts on its own; whichever event(s) actually landed are always re-read from
the table, so a missed/duplicated notification can never cause a missed/duplicated
event.
"""

from __future__ import annotations

from collections.abc import AsyncIterator
from dataclasses import dataclass
from datetime import datetime
from typing import Any
from uuid import UUID

import psycopg
from sqlalchemy import select, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marginalia.queue import jobs as jobs_repository
from marginalia.queue.models import JobEvent as JobEventModel
from marginalia.queue.models import JobStatus

# A Job's stream ends on one of these — the SSE endpoint stops after replaying it.
TERMINAL_EVENT_TYPES = frozenset({"done", "error"})

# Once a Job is in one of these, its event log can never grow further — `stream` uses
# this to close out a reconnect that already caught up (`after_id` at or past the last
# event) instead of polling forever for an event that will never arrive.
_TERMINAL_JOB_STATUSES = frozenset({JobStatus.COMPLETED, JobStatus.FAILED})

_DEFAULT_POLL_INTERVAL_SECONDS = 2.0


@dataclass(frozen=True)
class JobEventRecord:
    id: int
    job_id: UUID
    event_type: str
    payload: dict[str, Any]
    created_at: datetime


async def append(
    session: AsyncSession, *, job_id: UUID, event_type: str, payload: dict[str, Any]
) -> JobEventRecord:
    model = JobEventModel(job_id=job_id, event_type=event_type, payload=payload)
    session.add(model)
    await session.flush()
    await session.refresh(model)
    # `pg_notify` takes the channel as a bound parameter (unlike `LISTEN`/`NOTIFY`,
    # where the channel is a SQL identifier) — safe to build from a UUID's `.hex`
    # either way, but this sidesteps needing to quote an identifier at all. Delivered to
    # listeners only once this transaction commits.
    await session.execute(text("SELECT pg_notify(:channel, '')"), {"channel": _channel(job_id)})
    return _from_model(model)


async def fetch_since(
    session: AsyncSession, *, job_id: UUID, after_id: int
) -> list[JobEventRecord]:
    result = await session.execute(
        select(JobEventModel)
        .where(JobEventModel.job_id == job_id, JobEventModel.id > after_id)
        .order_by(JobEventModel.id)
    )
    return [_from_model(model) for model in result.scalars()]


async def stream(
    session_factory: async_sessionmaker[AsyncSession],
    database_url: str,
    *,
    job_id: UUID,
    after_id: int = 0,
    poll_interval: float = _DEFAULT_POLL_INTERVAL_SECONDS,
) -> AsyncIterator[JobEventRecord]:
    """Yields every event for `job_id` after `after_id`, in order, then keeps yielding
    new ones as they're appended, until (and including) a terminal event. `after_id=0`
    (no `Last-Event-ID`) replays the whole history — the same catch-up path a
    reconnecting client takes, just starting from the beginning instead of partway
    through.

    A client can also reconnect with `after_id` already at or past the Job's last
    event (it saw everything, including `done`/`error`, before its connection dropped)
    — `fetch_since` then never returns anything to re-check, so this closes the stream
    itself once it sees the Job is already `completed`/`failed`, rather than polling
    forever for an event that can never arrive.
    """
    last_id = after_id
    connection = await psycopg.AsyncConnection.connect(database_url, autocommit=True)
    await connection.execute(f"LISTEN {_channel(job_id)}")
    try:
        while True:
            async with session_factory() as session:
                pending = await fetch_since(session, job_id=job_id, after_id=last_id)
            for event in pending:
                last_id = event.id
                yield event
                if event.event_type in TERMINAL_EVENT_TYPES:
                    return
            if not pending:
                async with session_factory() as session:
                    job = await jobs_repository.get(session, job_id)
                if job is not None and job.status in _TERMINAL_JOB_STATUSES:
                    # The Job's finalize (its last event insert + status update) is one
                    # commit (`queue.worker.process_next`) — if that commit landed in
                    # the gap between the `fetch_since` above (which legitimately saw
                    # nothing yet) and this status read, the status read already
                    # reflects it, which means a fresh `fetch_since` right now is
                    # guaranteed to see that event too. A Job's event log is frozen
                    # forever once it's terminal, so this second read is the final
                    # word — closing without it risks silently dropping the very event
                    # that just made the Job terminal.
                    async with session_factory() as session:
                        pending = await fetch_since(session, job_id=job_id, after_id=last_id)
                    for event in pending:
                        last_id = event.id
                        yield event
                    return
            # A fresh generator each tick: `notifies()`'s `timeout` is a one-shot
            # deadline, not a per-call one, so it can't be reused across iterations.
            # Whether this wakes on a real `NOTIFY` or just times out, the next loop
            # iteration re-reads the table regardless — `NOTIFY` only saves the wait.
            async for _ in connection.notifies(timeout=poll_interval, stop_after=1):
                break
    finally:
        await connection.close()


def _channel(job_id: UUID) -> str:
    # `.hex` is exactly 32 lowercase hex characters — safe to splice directly into
    # `LISTEN <channel>` without quoting, unlike the job id's canonical (hyphenated)
    # form.
    return f"job_{job_id.hex}"


def _from_model(model: JobEventModel) -> JobEventRecord:
    return JobEventRecord(
        id=model.id,
        job_id=model.job_id,
        event_type=model.event_type,
        payload=model.payload,
        created_at=model.created_at,
    )
