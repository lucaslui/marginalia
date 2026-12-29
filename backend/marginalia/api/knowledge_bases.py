"""Knowledge Base CRUD (`docs/spec/user-stories.md` #1 and #6). No domain logic here —
each route opens a connection from the pool and delegates to `marginalia.ingestion`.
"""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, HTTPException
from psycopg_pool import ConnectionPool
from pydantic import BaseModel, Field

from marginalia.core.db import DictRowConnection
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


def create_router(pool: ConnectionPool[DictRowConnection]) -> APIRouter:
    router = APIRouter(prefix="/knowledge-bases", tags=["knowledge-bases"])

    @router.post("", status_code=201)
    def create_knowledge_base(body: KnowledgeBaseCreate) -> KnowledgeBaseResponse:
        with pool.connection() as conn:
            knowledge_base = repository.create(conn, name=body.name)
        return KnowledgeBaseResponse.from_domain(knowledge_base)

    @router.get("")
    def list_knowledge_bases() -> list[KnowledgeBaseResponse]:
        with pool.connection() as conn:
            knowledge_bases = repository.list_all(conn)
        return [KnowledgeBaseResponse.from_domain(kb) for kb in knowledge_bases]

    @router.get("/{knowledge_base_id}")
    def get_knowledge_base(knowledge_base_id: UUID) -> KnowledgeBaseResponse:
        with pool.connection() as conn:
            knowledge_base = repository.get(conn, knowledge_base_id)
        if knowledge_base is None:
            raise HTTPException(status_code=404, detail="Knowledge Base not found")
        return KnowledgeBaseResponse.from_domain(knowledge_base)

    @router.delete("/{knowledge_base_id}", status_code=204)
    def delete_knowledge_base(knowledge_base_id: UUID) -> None:
        with pool.connection() as conn:
            deleted = repository.delete(conn, knowledge_base_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Knowledge Base not found")

    return router
