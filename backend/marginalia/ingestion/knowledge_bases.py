"""Knowledge Base persistence (see `docs/GLOSSARY.md` and user stories 1/6). SQLAlchemy
2.0 async ORM (see `docs/spec/decisions/repository-and-operation.md`) — each function
takes an already-open `AsyncSession`; the API layer gets one from the session factory
and commits/closes it.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marginalia.ingestion.models import KnowledgeBase as KnowledgeBaseModel


@dataclass(frozen=True)
class KnowledgeBase:
    id: UUID
    name: str
    created_at: datetime


async def create(session: AsyncSession, *, name: str) -> KnowledgeBase:
    model = KnowledgeBaseModel(name=name)
    session.add(model)
    await session.flush()
    await session.refresh(model)
    return _from_model(model)


async def list_all(session: AsyncSession) -> list[KnowledgeBase]:
    result = await session.execute(
        select(KnowledgeBaseModel).order_by(KnowledgeBaseModel.created_at.desc())
    )
    return [_from_model(model) for model in result.scalars()]


async def get(session: AsyncSession, knowledge_base_id: UUID) -> KnowledgeBase | None:
    model = await session.get(KnowledgeBaseModel, knowledge_base_id)
    return _from_model(model) if model is not None else None


async def delete(session: AsyncSession, knowledge_base_id: UUID) -> bool:
    model = await session.get(KnowledgeBaseModel, knowledge_base_id)
    if model is None:
        return False
    await session.delete(model)
    return True


def _from_model(model: KnowledgeBaseModel) -> KnowledgeBase:
    return KnowledgeBase(id=model.id, name=model.name, created_at=model.created_at)
