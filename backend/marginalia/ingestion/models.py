"""SQLAlchemy ORM models for ingestion persistence (see `docs/GLOSSARY.md`). `Base`
(`marginalia.core.db`) is the one declarative base every domain concept's models share
— see that module's docstring for why.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Text, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from marginalia.core.db import Base


class KnowledgeBase(Base):
    __tablename__ = "knowledge_bases"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    name: Mapped[str] = mapped_column(nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )


class PaperStatus(StrEnum):
    """See `docs/spec/user-stories.md` #5 — the Researcher is told whether ingestion
    finished or failed, not just that it started."""

    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"


# Stores the enum's lowercase `.value` (not the Python member name) as the Postgres
# native enum's labels, so a row read outside the ORM (e.g. `psql`) shows "processing",
# matching what the API serializes.
_PaperStatusType = Enum(
    PaperStatus, name="paper_status", values_callable=lambda cls: [member.value for member in cls]
)


class CopyrightGuardrailVerdict(StrEnum):
    """See `docs/GLOSSARY.md`'s Copyright Guardrail and ADR 0003 — a best-effort
    heuristic verdict recorded on the Paper at ingestion time, never a legal
    determination. `None` on the Paper means the guardrail hasn't run yet."""

    CLEAR = "clear"
    NEEDS_RECONFIRMATION = "needs_reconfirmation"


# Same lowercase-`.value`-as-label pattern as `_PaperStatusType` above.
_CopyrightGuardrailVerdictType = Enum(
    CopyrightGuardrailVerdict,
    name="copyright_guardrail_verdict",
    values_callable=lambda cls: [member.value for member in cls],
)


class Paper(Base):
    __tablename__ = "papers"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    knowledge_base_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("knowledge_bases.id", ondelete="CASCADE"), nullable=False
    )
    filename: Mapped[str] = mapped_column(nullable=False)
    status: Mapped[PaperStatus] = mapped_column(
        _PaperStatusType,
        nullable=False,
        default=PaperStatus.PROCESSING,
        server_default=PaperStatus.PROCESSING.value,
    )
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    copyright_confirmed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    # Paper metadata (user story 4), extracted best-effort by the Worker role at
    # ingestion time — any field can be missing if extraction degrades gracefully.
    title: Mapped[str | None] = mapped_column(Text, nullable=True)
    authors: Mapped[list[str]] = mapped_column(
        JSONB, nullable=False, default=list, server_default=text("'[]'::jsonb")
    )
    year: Mapped[int | None] = mapped_column(nullable=True)
    venue: Mapped[str | None] = mapped_column(Text, nullable=True)
    # The Copyright Guardrail's verdict (user story 6 / ADR 0003) — `None` until the
    # check actually runs during ingestion, not a third enum member.
    copyright_guardrail_verdict: Mapped[CopyrightGuardrailVerdict | None] = mapped_column(
        _CopyrightGuardrailVerdictType, nullable=True
    )
    copyright_guardrail_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )
