"""Paper upload, listing, deletion and copyright re-confirmation
(`docs/spec/user-stories.md` #2, #3, #4, #5, #6 — current fields only, not live
progress). No domain logic here — each route opens a session from the session factory
and delegates to `marginalia.ingestion`/`marginalia.rag`.
"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from qdrant_client import QdrantClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marginalia.ingestion import knowledge_bases as knowledge_base_repository
from marginalia.ingestion import papers as repository
from marginalia.ingestion.models import CopyrightGuardrailVerdict, PaperStatus
from marginalia.rag.collection import collection_name
from marginalia.rag.index import delete_paper_chunks


class PaperResponse(BaseModel):
    id: UUID
    filename: str
    status: PaperStatus
    error_message: str | None
    title: str | None
    authors: list[str]
    year: int | None
    venue: str | None
    copyright_guardrail_verdict: CopyrightGuardrailVerdict | None
    copyright_guardrail_reason: str | None
    # Exposed so a renewed confirmation (`reconfirm-copyright` below) is actually
    # observable through the API, not just recorded silently in the database.
    copyright_confirmed_at: datetime
    created_at: datetime

    @classmethod
    def from_domain(cls, paper: repository.Paper) -> PaperResponse:
        return cls(
            id=paper.id,
            filename=paper.filename,
            status=paper.status,
            error_message=paper.error_message,
            title=paper.title,
            authors=paper.authors,
            year=paper.year,
            venue=paper.venue,
            copyright_guardrail_verdict=paper.copyright_guardrail_verdict,
            copyright_guardrail_reason=paper.copyright_guardrail_reason,
            copyright_confirmed_at=paper.copyright_confirmed_at,
            created_at=paper.created_at,
        )


def create_router(
    session_factory: async_sessionmaker[AsyncSession], qdrant_client: QdrantClient
) -> APIRouter:
    router = APIRouter(prefix="/knowledge-bases/{knowledge_base_id}/papers", tags=["papers"])

    @router.post("", status_code=201)
    async def upload_paper(
        knowledge_base_id: UUID,
        file: UploadFile = File(...),
        copyright_confirmed: bool = Form(...),
    ) -> PaperResponse:
        # Checked before anything else (ADR 0003): an unconfirmed upload never creates a
        # Paper at all, let alone attempts to ingest it.
        if not copyright_confirmed:
            raise HTTPException(
                status_code=422,
                detail="You must confirm you have the right to process this document",
            )

        async with session_factory() as session:
            knowledge_base = await knowledge_base_repository.get(session, knowledge_base_id)
            if knowledge_base is None:
                raise HTTPException(status_code=404, detail="Knowledge Base not found")

            pdf_bytes = await file.read()
            try:
                paper = await repository.ingest_pdf(
                    session,
                    qdrant_client,
                    knowledge_base_id=knowledge_base_id,
                    filename=file.filename or "upload.pdf",
                    pdf_bytes=pdf_bytes,
                    copyright_confirmed_at=datetime.now(UTC),
                )
            except repository.CopyrightNotConfirmed as exc:
                raise HTTPException(status_code=422, detail=str(exc)) from exc
            await session.commit()
        # 201: the Paper resource was created and recorded either way — a parse/embedding
        # failure is reflected in its `status`/`error_message`, not an HTTP error
        # (user story 5).
        return PaperResponse.from_domain(paper)

    @router.get("")
    async def list_papers(knowledge_base_id: UUID) -> list[PaperResponse]:
        async with session_factory() as session:
            knowledge_base = await knowledge_base_repository.get(session, knowledge_base_id)
            if knowledge_base is None:
                raise HTTPException(status_code=404, detail="Knowledge Base not found")
            papers = await repository.list_by_knowledge_base(session, knowledge_base_id)
        return [PaperResponse.from_domain(paper) for paper in papers]

    @router.delete("/{paper_id}", status_code=204)
    async def delete_paper(knowledge_base_id: UUID, paper_id: UUID) -> None:
        async with session_factory() as session:
            paper = await repository.get(session, paper_id)
            if paper is None or paper.knowledge_base_id != knowledge_base_id:
                raise HTTPException(status_code=404, detail="Paper not found")

            # Qdrant first: if this fails, the Paper (and its still-searchable chunks)
            # stays intact rather than the DB row vanishing while orphaned points remain.
            delete_paper_chunks(qdrant_client, collection_name(knowledge_base_id), paper_id)
            await repository.delete(session, paper_id)
            await session.commit()

    @router.post("/{paper_id}/reconfirm-copyright")
    async def reconfirm_copyright(knowledge_base_id: UUID, paper_id: UUID) -> PaperResponse:
        async with session_factory() as session:
            paper = await repository.get(session, paper_id)
            if paper is None or paper.knowledge_base_id != knowledge_base_id:
                raise HTTPException(status_code=404, detail="Paper not found")
            paper = await repository.reconfirm_copyright(session, paper_id)
            await session.commit()
        return PaperResponse.from_domain(paper)

    return router
