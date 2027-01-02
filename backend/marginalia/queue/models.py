"""SQLAlchemy ORM models for the queue module: `Conversation`/`Message` (see
`docs/GLOSSARY.md`) plus the `Job`/`JobEvent` tables backing the Postgres queue and SSE
stream (`docs/spec/decisions/queueing-and-streaming.md`). `Base` (`marginalia.core.db`)
is the one declarative base every domain concept's models share — `Conversation`'s
foreign key to `knowledge_bases.id` (`ingestion/models.py`) only resolves because both
live in the same `MetaData`; see `core.db`'s docstring for why.

A Conversation is always scoped to exactly one Knowledge Base (non-nullable foreign key,
`docs/spec/decisions/domain-and-scope.md`). `Message.id` is the client-generated
idempotency key for a Researcher's message (the API layer is handed this id, not a
server-generated one) — inserting it twice is what makes `queue.jobs.send_message`
idempotent; an Assistant's reply gets a server-generated id instead, since nothing
external needs to de-duplicate it.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum
from typing import Any

from sqlalchemy import BigInteger, DateTime, ForeignKey, Text, text
from sqlalchemy import Enum as SAEnum
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from marginalia.core.db import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    knowledge_base_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )


class MessageRole(StrEnum):
    """See `docs/GLOSSARY.md`'s Researcher entry — avoid "user" as a role name."""

    RESEARCHER = "researcher"
    ASSISTANT = "assistant"


# Same lowercase-`.value`-as-label pattern as `ingestion/models.py`'s enum columns.
_MessageRoleType = SAEnum(
    MessageRole, name="message_role", values_callable=lambda cls: [member.value for member in cls]
)


class Message(Base):
    __tablename__ = "messages"

    # Client-generated for a Researcher message (the idempotency key `queue.jobs`
    # enqueues against); server-generated (`uuid4()`) for an Assistant reply.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    conversation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False
    )
    role: Mapped[MessageRole] = mapped_column(_MessageRoleType, nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    # Populated once an Assistant reply is recorded (`graph.state.Citation`, serialized);
    # always empty on a Researcher message.
    citations: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )


class JobStatus(StrEnum):
    """A Job's lifecycle (`docs/spec/decisions/queueing-and-streaming.md`): `pending`
    until a worker claims it (`FOR UPDATE SKIP LOCKED`), `in_progress` while a graph
    invocation runs, then `completed`/`failed`."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    COMPLETED = "completed"
    FAILED = "failed"


_JobStatusType = SAEnum(
    JobStatus, name="job_status", values_callable=lambda cls: [member.value for member in cls]
)


class Job(Base):
    __tablename__ = "jobs"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    # Unique: one Job per Message, which is what makes re-sending the same
    # client-generated message id idempotent at the database level (a concurrent double
    # insert raises `IntegrityError`, caught by `queue.jobs.send_message`).
    message_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    status: Mapped[JobStatus] = mapped_column(
        _JobStatusType,
        nullable=False,
        default=JobStatus.PENDING,
        server_default=JobStatus.PENDING.value,
    )
    claimed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    claimed_by: Mapped[str | None] = mapped_column(Text, nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )


class JobEvent(Base):
    """One SSE event produced while processing a Job, in the order a client should
    replay them. `id` (a plain autoincrementing `BigInteger`, not a UUID) doubles as the
    SSE stream's cursor — `docs/spec/decisions/queueing-and-streaming.md`'s
    reconnect-catch-up contract reads "every event for this Job with `id > last_seen`".
    `event_type` is deliberately a free-form string, not a Postgres enum: unlike a
    Job's/Paper's lifecycle status, the set of event kinds (tokens, tool-calls,
    step-events, `done`, `error`) is open-ended and owned by whatever `GraphExecutor`
    produces them, not by this table.
    """

    __tablename__ = "job_events"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    job_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(Text, nullable=False)
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSONB, nullable=False, default=dict, server_default=text("'{}'::jsonb")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )
