"""Paper persistence (see `docs/GLOSSARY.md` and user stories 2/3/4/5/6) and the
`ingest_pdf` orchestration: extract -> copyright check + metadata extraction -> chunk ->
embed -> upsert, synchronous for now (the queue arrives Phase 2). Same
repository-function style as `ingestion/knowledge_bases.py` — each function takes an
already-open `AsyncSession`; the API layer commits.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID

from qdrant_client import QdrantClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marginalia.ingestion.copyright_guardrail import check_copyright
from marginalia.ingestion.metadata import extract_metadata
from marginalia.ingestion.models import CopyrightGuardrailVerdict, PaperStatus
from marginalia.ingestion.models import Paper as PaperModel
from marginalia.ingestion.pdf import extract_lines, extract_pdf_metadata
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
    title: str | None
    authors: list[str]
    year: int | None
    venue: str | None
    copyright_guardrail_verdict: CopyrightGuardrailVerdict | None
    copyright_guardrail_reason: str | None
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


async def delete(session: AsyncSession, paper_id: UUID) -> bool:
    model = await session.get(PaperModel, paper_id)
    if model is None:
        return False
    await session.delete(model)
    return True


async def reconfirm_copyright(session: AsyncSession, paper_id: UUID) -> Paper:
    """Records a renewed `copyright_confirmed_at` timestamp — a fresh explicit
    attestation after the Researcher sees the Copyright Guardrail's warning (ADR 0003).
    An audit-trail action, not a re-ingestion trigger: ingestion already ran
    synchronously at upload time, so this does not touch `copyright_guardrail_verdict`
    or re-run the guardrail."""
    model = await session.get(PaperModel, paper_id)
    if model is None:
        raise ValueError(f"Paper {paper_id} not found")
    model.copyright_confirmed_at = datetime.now(UTC)
    await session.flush()
    await session.refresh(model)
    return _from_model(model)


async def mark_ready(session: AsyncSession, paper_id: UUID) -> Paper:
    return await _update_status(session, paper_id, status=PaperStatus.READY, error_message=None)


async def mark_failed(session: AsyncSession, paper_id: UUID, *, error_message: str) -> Paper:
    return await _update_status(
        session, paper_id, status=PaperStatus.FAILED, error_message=error_message
    )


# Title/authors/year/venue are almost always on the first page — no need to feed the
# Worker model the whole document (see `ingestion.metadata`).
_METADATA_EXCERPT_LINES = 40


async def ingest_pdf(
    session: AsyncSession,
    qdrant_client: QdrantClient,
    *,
    knowledge_base_id: UUID,
    filename: str,
    pdf_bytes: bytes,
    copyright_confirmed_at: datetime | None,
) -> Paper:
    """Validates the copyright confirmation, then extracts, runs the Copyright Guardrail
    and Paper metadata extraction, and chunks/embeds/upserts into the Knowledge Base's
    Qdrant collection. The guardrail verdict and metadata are recorded on the Paper
    before chunking/embedding runs, so a later parse or embedding failure (caught below
    and recorded as `failed` with `error_message`, user story 5) never loses them — the
    `model.status`/`error_message` update below touches the same identity-mapped ORM
    object, not these fields. A malformed PDF must not 500 the request."""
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
        pdf_metadata = extract_pdf_metadata(pdf_bytes)

        guardrail_result = check_copyright(
            text="\n".join(line.text for line in lines), pdf_metadata=pdf_metadata
        )
        excerpt = "\n".join(line.text for line in lines[:_METADATA_EXCERPT_LINES])
        paper_metadata = extract_metadata(excerpt)
        await _record_extraction_results(
            session,
            paper.id,
            title=paper_metadata.title,
            authors=paper_metadata.authors,
            year=paper_metadata.year,
            venue=paper_metadata.venue,
            copyright_guardrail_verdict=guardrail_result.verdict,
            copyright_guardrail_reason=guardrail_result.reason,
        )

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


async def _record_extraction_results(
    session: AsyncSession,
    paper_id: UUID,
    *,
    title: str | None,
    authors: list[str],
    year: int | None,
    venue: str | None,
    copyright_guardrail_verdict: CopyrightGuardrailVerdict,
    copyright_guardrail_reason: str | None,
) -> Paper:
    model = await session.get(PaperModel, paper_id)
    if model is None:
        raise ValueError(f"Paper {paper_id} not found")
    model.title = title
    model.authors = authors
    model.year = year
    model.venue = venue
    model.copyright_guardrail_verdict = copyright_guardrail_verdict
    model.copyright_guardrail_reason = copyright_guardrail_reason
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
        title=model.title,
        authors=model.authors,
        year=model.year,
        venue=model.venue,
        copyright_guardrail_verdict=model.copyright_guardrail_verdict,
        copyright_guardrail_reason=model.copyright_guardrail_reason,
        created_at=model.created_at,
    )
