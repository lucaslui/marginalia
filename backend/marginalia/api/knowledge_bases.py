"""Knowledge Base CRUD (`docs/spec/user-stories.md` #1 and #6). No domain logic here —
each route opens a session from the session factory and delegates to
`marginalia.ingestion`.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from marginalia.ingestion import knowledge_bases as repository


class KnowledgeBaseCreate(BaseModel):
    name: str = Field(min_length=1)


class KnowledgeBaseResponse(BaseModel):
    id: UUID
    name: str
    created_at: datetime

    @classmethod
    def from_domain(cls, knowledge_base: repository.KnowledgeBase) -> KnowledgeBaseResponse:
        return cls(
            id=knowledge_base.id,
            name=knowledge_base.name,
            created_at=knowledge_base.created_at,
        )


def create_router(session_factory: async_sessionmaker[AsyncSession]) -> APIRouter:
    router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])

    @router.post("", status_code=201)
    async def create_knowledge_base(body: KnowledgeBaseCreate) -> KnowledgeBaseResponse:
        async with session_factory() as session:
            knowledge_base = await repository.create(session, name=body.name)
            await session.commit()
        return KnowledgeBaseResponse.from_domain(knowledge_base)

    @router.get("")
    async def list_knowledge_bases() -> list[KnowledgeBaseResponse]:
        async with session_factory() as session:
            knowledge_bases = await repository.list_all(session)
        return [KnowledgeBaseResponse.from_domain(kb) for kb in knowledge_bases]

    @router.get("/{knowledge_base_id}")
    async def get_knowledge_base(knowledge_base_id: UUID) -> KnowledgeBaseResponse:
        async with session_factory() as session:
            knowledge_base = await repository.get(session, knowledge_base_id)
        if knowledge_base is None:
            raise HTTPException(status_code=404, detail="Knowledge Base not found")
        return KnowledgeBaseResponse.from_domain(knowledge_base)

    @router.delete("/{knowledge_base_id}", status_code=204)
    async def delete_knowledge_base(knowledge_base_id: UUID) -> None:
        async with session_factory() as session:
            deleted = await repository.delete(session, knowledge_base_id)
            await session.commit()
        if not deleted:
            raise HTTPException(status_code=404, detail="Knowledge Base not found")

    return router
