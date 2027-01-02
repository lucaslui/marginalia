"""Conversation/Message persistence (`docs/GLOSSARY.md`, `docs/spec/decisions/domain-and-scope.md`).
Same repository-function style as `ingestion/knowledge_bases.py` — each function takes
an already-open `AsyncSession`; the API layer (or, for the Assistant reply, the worker)
commits.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from marginalia.queue.models import Conversation as ConversationModel
from marginalia.queue.models import Message as MessageModel
from marginalia.queue.models import MessageRole


@dataclass(frozen=True)
class Conversation:
    id: UUID
    knowledge_base_id: UUID
    created_at: datetime


@dataclass(frozen=True)
class Message:
    id: UUID
    conversation_id: UUID
    role: MessageRole
    content: str
    created_at: datetime
    citations: list[dict[str, Any]] = field(default_factory=list)


async def create_conversation(session: AsyncSession, *, knowledge_base_id: UUID) -> Conversation:
    model = ConversationModel(knowledge_base_id=knowledge_base_id)
    session.add(model)
    await session.flush()
    await session.refresh(model)
    return _conversation_from_model(model)


async def get_conversation(session: AsyncSession, conversation_id: UUID) -> Conversation | None:
    model = await session.get(ConversationModel, conversation_id)
    return _conversation_from_model(model) if model is not None else None


async def list_messages(session: AsyncSession, conversation_id: UUID) -> list[Message]:
    result = await session.execute(
        select(MessageModel)
        .where(MessageModel.conversation_id == conversation_id)
        .order_by(MessageModel.created_at)
    )
    return [_message_from_model(model) for model in result.scalars()]


async def get_message(session: AsyncSession, message_id: UUID) -> Message | None:
    model = await session.get(MessageModel, message_id)
    return _message_from_model(model) if model is not None else None


async def create_researcher_message(
    session: AsyncSession, *, message_id: UUID, conversation_id: UUID, content: str
) -> Message:
    """Inserts the Researcher's message with its client-generated id. Left to the
    caller (`queue.jobs.send_message`) to catch the `IntegrityError` a duplicate id
    raises — that's the idempotency contract, not this function's job."""
    model = MessageModel(
        id=message_id,
        conversation_id=conversation_id,
        role=MessageRole.RESEARCHER,
        content=content,
    )
    session.add(model)
    await session.flush()
    await session.refresh(model)
    return _message_from_model(model)


async def create_assistant_message(
    session: AsyncSession,
    *,
    conversation_id: UUID,
    content: str,
    citations: list[dict[str, Any]],
) -> Message:
    model = MessageModel(
        id=uuid.uuid4(),
        conversation_id=conversation_id,
        role=MessageRole.ASSISTANT,
        content=content,
        citations=citations,
    )
    session.add(model)
    await session.flush()
    await session.refresh(model)
    return _message_from_model(model)


def _conversation_from_model(model: ConversationModel) -> Conversation:
    return Conversation(
        id=model.id, knowledge_base_id=model.knowledge_base_id, created_at=model.created_at
    )


def _message_from_model(model: MessageModel) -> Message:
    return Message(
        id=model.id,
        conversation_id=model.conversation_id,
        role=model.role,
        content=model.content,
        citations=model.citations,
        created_at=model.created_at,
    )
