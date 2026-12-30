"""SQLAlchemy ORM models for ingestion persistence (see `docs/GLOSSARY.md`). `Base` is
the declarative base Alembic's `env.py` points `target_metadata` at for autogenerate.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, Enum, ForeignKey, Text, text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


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
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=text("now()"), nullable=False
    )
