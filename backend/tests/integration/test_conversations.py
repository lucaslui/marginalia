"""Seam 2 (see `docs/spec/testing.md`, `worker-testing` skill): the HTTP API against
real Postgres, with the question-path graph replaced by a scripted fake executor
(`tests/queue/fakes.py`) — no model API key anywhere in this file.

Covers user stories 7-9 and 16 (`docs/spec/user-stories.md`): sending a message enqueues
a Job (202 + id), the Researcher watches step/message events stream in over SSE in the
order they were produced, the stream terminates cleanly once the Job finishes, and a
Researcher whose connection drops mid-Conversation reconnects and catches up rather than
losing or double-seeing events. Also covers idempotency (a retried send doesn't
double-enqueue) and safe concurrent claiming (two workers racing never both process the
same Job).
"""

from __future__ import annotations

import asyncio
import json
from uuid import UUID, uuid4

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from marginalia.api.app import create_app
from marginalia.core.db import create_engine, create_session_factory
from marginalia.core.settings import Settings
from marginalia.queue import events as events_repository
from marginalia.queue import jobs as jobs_repository
from marginalia.queue import worker
from marginalia.queue.models import Job as JobModel
from tests.queue.fakes import FailingExecutor, ScriptedExecutor, default_script

pytestmark = pytest.mark.integration


async def _create_knowledge_base(client: AsyncClient, name: str = "Transformers") -> str:
    response = await client.post("/knowledge-bases", json={"name": name})
    assert response.status_code == 201
    return str(response.json()["id"])


async def _create_conversation(client: AsyncClient, knowledge_base_id: str) -> str:
    response = await client.post(f"/knowledge-bases/{knowledge_base_id}/conversations")
    assert response.status_code == 201
    return str(response.json()["id"])


def _parse_sse(raw: str) -> list[tuple[int, str, dict]]:
    """Parses a raw `text/event-stream` body into `(id, event_type, payload)` triples,
    in the order they appear."""
    events = []
    event_id: int | None = None
    event_type: str | None = None
    for line in raw.splitlines():
        if line.startswith("id: "):
            event_id = int(line.removeprefix("id: "))
        elif line.startswith("event: "):
            event_type = line.removeprefix("event: ")
        elif line.startswith("data: "):
            assert event_id is not None and event_type is not None
            events.append((event_id, event_type, json.loads(line.removeprefix("data: "))))
            event_id = event_type = None
    return events


async def test_send_message_returns_202_and_a_job_id() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)

        response = await client.post(
            f"/conversations/{conversation_id}/messages",
            json={"message_id": str(uuid4()), "content": "What does the paper conclude?"},
        )

        assert response.status_code == 202
        body = response.json()
        assert body["status"] == "pending"
        assert UUID(body["id"])
        assert UUID(body["message_id"])


async def test_list_messages_includes_researcher_then_assistant_reply() -> None:
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        send_response = await client.post(
            f"/conversations/{conversation_id}/messages",
            json={"message_id": str(uuid4()), "content": "What does the paper conclude?"},
        )

        before = await client.get(f"/conversations/{conversation_id}/messages")
        assert before.status_code == 200
        before_messages = before.json()
        assert len(before_messages) == 1
        assert before_messages[0]["role"] == "researcher"
        assert before_messages[0]["content"] == "What does the paper conclude?"

        processed = await worker.process_next(
            session_factory,
            executor=ScriptedExecutor(default_script()),
            worker_id="worker-1",
        )
        assert processed
        assert send_response.status_code == 202

        after = await client.get(f"/conversations/{conversation_id}/messages")
        after_messages = after.json()
        assert [message["role"] for message in after_messages] == ["researcher", "assistant"]
        assert after_messages[1]["content"] == "A fake grounded answer [1]."

    await engine.dispose()


async def test_list_messages_for_a_missing_conversation_is_404() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get(f"/conversations/{uuid4()}/messages")
        assert response.status_code == 404


async def test_send_message_to_a_missing_conversation_is_404() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post(
            f"/conversations/{uuid4()}/messages",
            json={"message_id": str(uuid4()), "content": "hello"},
        )
        assert response.status_code == 404


async def test_resending_the_same_message_id_does_not_double_enqueue() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        message_id = str(uuid4())
        body = {"message_id": message_id, "content": "What does the paper conclude?"}

        first = await client.post(f"/conversations/{conversation_id}/messages", json=body)
        second = await client.post(f"/conversations/{conversation_id}/messages", json=body)

        assert first.status_code == 202
        assert second.status_code == 202
        assert first.json()["id"] == second.json()["id"]

    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    async with session_factory() as session:
        job = await jobs_repository.get_by_message_id(session, UUID(message_id))
        assert job is not None
    await engine.dispose()


async def test_concurrent_sends_of_the_same_message_id_resolve_to_one_job() -> None:
    """The sequential re-send above is handled by the upfront lookup in
    `queue.jobs.send_message`; this drives the race the `IntegrityError` fallback
    exists for — two requests hitting the database for the same message id at
    effectively the same time.
    """
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        message_id = str(uuid4())
        body = {"message_id": message_id, "content": "What does the paper conclude?"}

        responses = await asyncio.gather(
            *(
                client.post(f"/conversations/{conversation_id}/messages", json=body)
                for _ in range(5)
            )
        )

        assert all(response.status_code == 202 for response in responses)
        assert len({response.json()["id"] for response in responses}) == 1

    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)
    async with session_factory() as session:
        result = await session.execute(
            select(JobModel).where(JobModel.message_id == UUID(message_id))
        )
        assert len(result.scalars().all()) == 1
    await engine.dispose()


async def test_two_workers_racing_each_claim_a_distinct_job() -> None:
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    app = create_app(settings)
    transport = ASGITransport(app=app)
    job_ids: set[str] = set()
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        for _ in range(6):
            response = await client.post(
                f"/conversations/{conversation_id}/messages",
                json={"message_id": str(uuid4()), "content": "question"},
            )
            job_ids.add(response.json()["id"])

    async def claim_one(worker_id: str) -> jobs_repository.Job | None:
        async with session_factory() as session:
            claimed = await jobs_repository.claim_next(session, worker_id=worker_id)
            await session.commit()
            return claimed

    # More claimants than Jobs, all racing at once — `FOR UPDATE SKIP LOCKED` is what
    # keeps any two of them from claiming the same row.
    results = await asyncio.gather(*(claim_one(f"worker-{i}") for i in range(10)))
    claimed = [job for job in results if job is not None]

    assert {job.id for job in claimed} == {UUID(job_id) for job_id in job_ids}
    assert len(claimed) == len(job_ids)  # every Job claimed exactly once, none missed

    await engine.dispose()


async def test_job_events_stream_in_order_and_terminate_on_completion() -> None:
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        send_response = await client.post(
            f"/conversations/{conversation_id}/messages",
            json={"message_id": str(uuid4()), "content": "question"},
        )
        job_id = send_response.json()["id"]

        # No artificial delay/readiness-signal between these two: `httpx`'s in-process
        # ASGI transport doesn't hand back a response (even just its headers) until the
        # SSE generator produces its first real chunk, so `read_stream` below can't
        # signal "subscribed" any sooner than that chunk existing in the first place —
        # there's nothing for a readiness wait to usefully wait on. Running both
        # concurrently with no ordering assumption between them proves ordering and
        # clean termination hold regardless of how the two interleave — it does *not*
        # prove delivery came via `NOTIFY` specifically rather than the poll-timeout
        # fallback; this harness (the response only resolves once the first chunk
        # exists) can't distinguish the two from the test side either way.
        async def run_job() -> None:
            executor = ScriptedExecutor(default_script())
            processed = await worker.process_next(
                session_factory, executor=executor, worker_id="worker-1"
            )
            assert processed

        async def read_stream() -> str:
            async with client.stream(
                "GET", f"/conversations/{conversation_id}/jobs/{job_id}/events"
            ) as response:
                assert response.status_code == 200
                chunks = []
                async for chunk in response.aiter_text():
                    chunks.append(chunk)
                return "".join(chunks)

        _, raw = await asyncio.wait_for(asyncio.gather(run_job(), read_stream()), timeout=15)

    events = _parse_sse(raw)
    event_types = [event_type for _, event_type, _ in events]
    assert event_types == ["step", "step", "step", "message", "done"]
    # Strictly increasing ids is what "ordered" means for a client replaying them.
    ids = [event_id for event_id, _, _ in events]
    assert ids == sorted(ids)
    assert ids == sorted(set(ids))  # no id repeated

    await engine.dispose()


async def test_reconnecting_with_last_event_id_catches_up_missed_events() -> None:
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        send_response = await client.post(
            f"/conversations/{conversation_id}/messages",
            json={"message_id": str(uuid4()), "content": "question"},
        )
        job_id = send_response.json()["id"]

        executor = ScriptedExecutor(default_script())
        processed = await worker.process_next(
            session_factory, executor=executor, worker_id="worker-1"
        )
        assert processed

        first_response = await client.get(f"/conversations/{conversation_id}/jobs/{job_id}/events")
        all_events = _parse_sse(first_response.text)
        assert len(all_events) == 5  # 3 steps + message + done

        # Simulate a client that only ever received the first two events before its
        # connection dropped, then reconnects giving the standard SSE reconnect header.
        last_seen_id = all_events[1][0]
        reconnect_response = await client.get(
            f"/conversations/{conversation_id}/jobs/{job_id}/events",
            headers={"Last-Event-ID": str(last_seen_id)},
        )
        missed_events = _parse_sse(reconnect_response.text)

    assert [event_id for event_id, _, _ in missed_events] == [
        event_id for event_id, _, _ in all_events[2:]
    ]
    # Neither lost (all 3 remaining events present) nor double-received (the first two
    # don't reappear).
    assert len(missed_events) == 3

    await engine.dispose()


async def test_reconnecting_at_the_last_event_closes_the_stream_immediately() -> None:
    """A client that already saw every event (including the terminal `done`) before
    reconnecting must get an immediately-closing stream, not one that polls forever for
    an event that can never arrive — regression test for a bug where `events.stream`
    only checked for a terminal event inside a non-empty `pending` batch, which
    `fetch_since` never returns once `Last-Event-ID` is already at or past the last
    event.
    """
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        send_response = await client.post(
            f"/conversations/{conversation_id}/messages",
            json={"message_id": str(uuid4()), "content": "question"},
        )
        job_id = send_response.json()["id"]

        executor = ScriptedExecutor(default_script())
        processed = await worker.process_next(
            session_factory, executor=executor, worker_id="worker-1"
        )
        assert processed

        first_response = await client.get(f"/conversations/{conversation_id}/jobs/{job_id}/events")
        all_events = _parse_sse(first_response.text)
        last_event_id = all_events[-1][0]
        assert all_events[-1][1] == "done"

        # Without the fix this hangs until the poll loop's own timeout budget is
        # exhausted (or forever, since it re-arms every tick) — the generous overall
        # `wait_for` just turns that hang into a clear test failure instead of CI
        # stalling indefinitely.
        reconnect_response = await asyncio.wait_for(
            client.get(
                f"/conversations/{conversation_id}/jobs/{job_id}/events",
                headers={"Last-Event-ID": str(last_event_id)},
            ),
            timeout=5,
        )

    assert reconnect_response.text == ""

    await engine.dispose()


async def test_stream_never_drops_the_terminal_event_to_a_fetch_status_race(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Regression test for a race the previous fix for the hang above introduced:
    `events.stream()` does two separate reads when a poll tick finds nothing pending —
    `fetch_since` (sees nothing), then a status check. If a Job's finalize commit
    (`queue.worker.process_next` appending its terminal event and marking it
    `completed`/`failed`, one commit) lands in the gap between those two reads, a naive
    fix would see the Job as already terminal and close *without* ever re-fetching the
    event that just became durable — a client silently loses the Job's last event
    instead of the original (at least detectable) hang.

    Reproduced deterministically by making the status check itself the trigger for that
    commit, landing it squarely inside the race window instead of hoping timing lines up.
    """
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        send_response = await client.post(
            f"/conversations/{conversation_id}/messages",
            json={"message_id": str(uuid4()), "content": "question"},
        )
        job_id = UUID(send_response.json()["id"])

    real_get = jobs_repository.get
    finalized = False

    async def get_and_finalize_once(
        session: object, job_id_arg: UUID
    ) -> jobs_repository.Job | None:
        # Runs the Job's finalize commit *during* `events.stream`'s own status check —
        # i.e. strictly after its preceding `fetch_since` already (legitimately) saw
        # nothing, which is exactly the window the fix has to close.
        nonlocal finalized
        if not finalized:
            finalized = True
            async with session_factory() as finalize_session:
                await events_repository.append(
                    finalize_session, job_id=job_id_arg, event_type="done", payload={}
                )
                await jobs_repository.mark_completed(finalize_session, job_id_arg)
                await finalize_session.commit()
        return await real_get(session, job_id_arg)  # type: ignore[arg-type]

    monkeypatch.setattr(jobs_repository, "get", get_and_finalize_once)

    async def drain() -> list[events_repository.JobEventRecord]:
        return [
            event
            async for event in events_repository.stream(
                session_factory, settings.database_url, job_id=job_id
            )
        ]

    events = await asyncio.wait_for(drain(), timeout=5)

    assert [event.event_type for event in events] == ["done"]
    await engine.dispose()


async def test_stream_events_for_a_missing_job_is_404() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)

        response = await client.get(f"/conversations/{conversation_id}/jobs/{uuid4()}/events")
        assert response.status_code == 404


async def test_a_failing_executor_marks_the_job_failed_and_streams_an_error_event() -> None:
    settings = Settings()
    engine = create_engine(settings.database_url)
    session_factory = create_session_factory(engine)

    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client)
        conversation_id = await _create_conversation(client, knowledge_base_id)
        send_response = await client.post(
            f"/conversations/{conversation_id}/messages",
            json={"message_id": str(uuid4()), "content": "question"},
        )
        job_id = send_response.json()["id"]

        processed = await worker.process_next(
            session_factory, executor=FailingExecutor(), worker_id="worker-1"
        )
        assert processed

        response = await client.get(f"/conversations/{conversation_id}/jobs/{job_id}/events")
        events = _parse_sse(response.text)

    assert [event_type for _, event_type, _ in events] == ["step", "error"]

    async with session_factory() as session:
        job = await jobs_repository.get(session, UUID(job_id))
        assert job is not None
        assert job.status.value == "failed"
    await engine.dispose()
