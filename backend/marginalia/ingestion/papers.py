"""Paper persistence (see `docs/GLOSSARY.md` and user stories 2/3/5) and the `ingest_pdf`
orchestration: extract -> chunk -> embed -> upsert, synchronous for now (the queue
arrives Phase 2). Same repository-function style as `ingestion/knowledge_bases.py` —
each function takes an already-open `AsyncSession`; the API layer commits.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from qdrant_client import QdrantClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marginalia.ingestion.models import Paper as PaperModel
from marginalia.ingestion.models import PaperStatus
from marginalia.ingestion.pdf import extract_lines
from marginalia.rag.chunkers import StructureChunker
from marginalia.rag.collection import collection_name
from marginalia.rag.embedders import DenseEmbedder, SparseEmbedder
from marginalia.rag.index import ensure_collection, upsert_chunks


class CopyrightNotConfirmed(ValueError):
    """Raised when `ingest_pdf` is called without a recorded copyright-confirmation
    timestamp — see ADR 0003: the Researcher must explicitly confirm the right to
    process a Paper before ingestion starts, it is never assumed."""


@dataclass(frozen=True)
class Paper:
    id: UUID
    knowledge_base_id: UUID
    filename: str
    status: PaperStatus
    error_message: str | None
    copyright_confirmed_at: datetime
    created_at: datetime


async def create(
    session: AsyncSession,
    *,
    knowledge_base_id: UUID,
    filename: str,
    copyright_confirmed_at: datetime,
) -> Paper:
    model = PaperModel(
        knowledge_base_id=knowledge_base_id,
        filename=filename,
        copyright_confirmed_at=copyright_confirmed_at,
        status=PaperStatus.PROCESSING,
    )
    session.add(model)
    await session.flush()
    await session.refresh(model)
    return _from_model(model)


async def list_by_knowledge_base(session: AsyncSession, knowledge_base_id: UUID) -> list[Paper]:
    result = await session.execute(
        select(PaperModel)
        .where(PaperModel.knowledge_base_id == knowledge_base_id)
        .order_by(PaperModel.created_at.desc())
    )
    return [_from_model(model) for model in result.scalars()]


async def get(session: AsyncSession, paper_id: UUID) -> Paper | None:
    model = await session.get(PaperModel, paper_id)
    return _from_model(model) if model is not None else None


async def mark_ready(session: AsyncSession, paper_id: UUID) -> Paper:
    return await _update_status(session, paper_id, status=PaperStatus.READY, error_message=None)


async def mark_failed(session: AsyncSession, paper_id: UUID, *, error_message: str) -> Paper:
    return await _update_status(
        session, paper_id, status=PaperStatus.FAILED, error_message=error_message
    )


async def ingest_pdf(
    session: AsyncSession,
    qdrant_client: QdrantClient,
    *,
    knowledge_base_id: UUID,
    filename: str,
    pdf_bytes: bytes,
    copyright_confirmed_at: datetime | None,
) -> Paper:
    """Validates the copyright confirmation, then extracts, chunks, embeds and upserts
    into the Knowledge Base's Qdrant collection. A parse or embedding failure is caught
    and recorded on the Paper as `failed` with `error_message` (user story 5) rather than
    raised — a malformed PDF must not 500 the request."""
    if copyright_confirmed_at is None:
        raise CopyrightNotConfirmed(
            "Ingestion requires a recorded copyright-confirmation timestamp"
        )

    paper = await create(
        session,
        knowledge_base_id=knowledge_base_id,
        filename=filename,
        copyright_confirmed_at=copyright_confirmed_at,
    )
    await session.flush()

    try:
        lines = extract_lines(pdf_bytes)
        chunks = StructureChunker().chunk(lines, paper_id=paper.id)
        if not chunks:
            raise ValueError("No extractable text found in this PDF")
        name = collection_name(knowledge_base_id)
        ensure_collection(qdrant_client, name)
        upsert_chunks(
            qdrant_client,
            name,
            chunks,
            dense_embedder=DenseEmbedder(),
            sparse_embedder=SparseEmbedder(),
        )
    except Exception as exc:  # noqa: BLE001 - any parse/embedding failure fails the Paper, not the request
        return await mark_failed(session, paper.id, error_message=str(exc))

    return await mark_ready(session, paper.id)


async def _update_status(
    session: AsyncSession, paper_id: UUID, *, status: PaperStatus, error_message: str | None
) -> Paper:
    model = await session.get(PaperModel, paper_id)
    if model is None:
        raise ValueError(f"Paper {paper_id} not found")
    model.status = status
    model.error_message = error_message
    await session.flush()
    await session.refresh(model)
    return _from_model(model)


def _from_model(model: PaperModel) -> Paper:
    return Paper(
        id=model.id,
        knowledge_base_id=model.knowledge_base_id,
        filename=model.filename,
        status=model.status,
        error_message=model.error_message,
        copyright_confirmed_at=model.copyright_confirmed_at,
        created_at=model.created_at,
    )
