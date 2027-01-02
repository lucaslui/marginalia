"""Conversation creation, sending a message (enqueues a Job, returns 202) and streaming
a Job's events over SSE (`docs/spec/decisions/queueing-and-streaming.md`, user stories
under `docs/spec/user-stories.md`'s question-path phase). No domain logic here — each
route opens a session from the session factory and delegates to `marginalia.queue`.
"""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from datetime import datetime
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Header, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from starlette.responses import StreamingResponse

from marginalia.ingestion import knowledge_bases as knowledge_base_repository
from marginalia.queue import conversations as conversations_repository
from marginalia.queue import events as events_repository
from marginalia.queue import jobs as jobs_repository
from marginalia.queue.events import JobEventRecord
from marginalia.queue.models import JobStatus, MessageRole


class ConversationResponse(BaseModel):
    id: UUID
    knowledge_base_id: UUID
    created_at: datetime

    @classmethod
    def from_domain(
        cls, conversation: conversations_repository.Conversation
    ) -> ConversationResponse:
        return cls(
            id=conversation.id,
            knowledge_base_id=conversation.knowledge_base_id,
            created_at=conversation.created_at,
        )


class MessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    role: MessageRole
    content: str
    citations: list[dict[str, Any]]
    created_at: datetime

    @classmethod
    def from_domain(cls, message: conversations_repository.Message) -> MessageResponse:
        return cls(
            id=message.id,
            conversation_id=message.conversation_id,
            role=message.role,
            content=message.content,
            citations=message.citations,
            created_at=message.created_at,
        )


class SendMessageRequest(BaseModel):
    # Client-generated (`docs/spec/decisions/queueing-and-streaming.md`'s idempotency
    # key) — the Researcher's frontend mints this once per send and resends the same
    # value on retry, which is what `queue.jobs.send_message` de-duplicates on.
    message_id: UUID
    content: str = Field(min_length=1)


class JobResponse(BaseModel):
    id: UUID
    message_id: UUID
    status: JobStatus

    @classmethod
    def from_domain(cls, job: jobs_repository.Job) -> JobResponse:
        return cls(id=job.id, message_id=job.message_id, status=job.status)


def create_router(
    session_factory: async_sessionmaker[AsyncSession], database_url: str
) -> APIRouter:
    router = APIRouter(tags=["conversations"])

    @router.post("/knowledge-bases/{knowledge_base_id}/conversations", status_code=201)
    async def create_conversation(knowledge_base_id: UUID) -> ConversationResponse:
        async with session_factory() as session:
            knowledge_base = await knowledge_base_repository.get(session, knowledge_base_id)
            if knowledge_base is None:
                raise HTTPException(status_code=404, detail="Knowledge Base not found")
            conversation = await conversations_repository.create_conversation(
                session, knowledge_base_id=knowledge_base_id
            )
            await session.commit()
        return ConversationResponse.from_domain(conversation)

    @router.get("/conversations/{conversation_id}/messages")
    async def list_messages(conversation_id: UUID) -> list[MessageResponse]:
        async with session_factory() as session:
            conversation = await conversations_repository.get_conversation(session, conversation_id)
            if conversation is None:
                raise HTTPException(status_code=404, detail="Conversation not found")
            messages = await conversations_repository.list_messages(session, conversation_id)
        return [MessageResponse.from_domain(message) for message in messages]

    @router.post("/conversations/{conversation_id}/messages", status_code=202)
    async def send_message(conversation_id: UUID, body: SendMessageRequest) -> JobResponse:
        async with session_factory() as session:
            conversation = await conversations_repository.get_conversation(session, conversation_id)
            if conversation is None:
                raise HTTPException(status_code=404, detail="Conversation not found")
            job = await jobs_repository.send_message(
                session,
                conversation_id=conversation_id,
                message_id=body.message_id,
                content=body.content,
            )
            await session.commit()
        return JobResponse.from_domain(job)

    @router.get("/conversations/{conversation_id}/jobs/{job_id}/events")
    async def stream_job_events(
        conversation_id: UUID,
        job_id: UUID,
        last_event_id: int = Query(0),
        last_event_id_header: str | None = Header(None, alias="Last-Event-ID"),
    ) -> StreamingResponse:
        async with session_factory() as session:
            job = await jobs_repository.get(session, job_id)
            if job is None:
                raise HTTPException(status_code=404, detail="Job not found")
            message = await conversations_repository.get_message(session, job.message_id)
            if message is None or message.conversation_id != conversation_id:
                raise HTTPException(status_code=404, detail="Job not found")

        # The standard SSE reconnect header wins over the query param when both are
        # given — `Last-Event-ID` is what a browser's `EventSource` sends automatically
        # on reconnect; the query param only exists so a non-browser client (and tests)
        # can ask for catch-up without needing to set a custom header.
        after_id = int(last_event_id_header) if last_event_id_header is not None else last_event_id

        async def event_source() -> AsyncIterator[bytes]:
            async for event in events_repository.stream(
                session_factory, database_url, job_id=job_id, after_id=after_id
            ):
                yield _format_sse(event)

        return StreamingResponse(event_source(), media_type="text/event-stream")

    return router


def _format_sse(event: JobEventRecord) -> bytes:
    data = json.dumps(event.payload)
    return f"id: {event.id}\nevent: {event.event_type}\ndata: {data}\n\n".encode()
