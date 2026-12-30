"""Paper upload and listing (`docs/spec/user-stories.md` #2, #3, #5 — current fields
only, not live progress). No domain logic here — each route opens a session from the
session factory and delegates to `marginalia.ingestion`.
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
from marginalia.ingestion.models import PaperStatus


class PaperResponse(BaseModel):
    id: UUID
    filename: str
    status: PaperStatus
    error_message: str | None
    created_at: datetime

    @classmethod
    def from_domain(cls, paper: repository.Paper) -> PaperResponse:
        return cls(
            id=paper.id,
            filename=paper.filename,
            status=paper.status,
            error_message=paper.error_message,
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

    return router
