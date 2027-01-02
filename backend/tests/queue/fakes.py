"""Seam-2 fakes (`docs/spec/testing.md`, `worker-testing` skill): a fake `GraphExecutor`
emitting a scripted sequence of events, so queue/worker/SSE tests exercise real Postgres
without the real question-path graph (and therefore no model API key) anywhere in the
loop — graph correctness is seam 1's job (`tests/graph/`), not this one's.
"""

from __future__ import annotations

from collections.abc import Iterator

from marginalia.queue.executor import ExecutionRequest, JobEvent


class ScriptedExecutor:
    """Yields a fixed sequence of events for every Job it's given, regardless of the
    request's contents — deterministic by construction, which is the point."""

    def __init__(self, events: list[JobEvent]) -> None:
        self._events = events

    def run(self, request: ExecutionRequest) -> Iterator[JobEvent]:
        yield from self._events


def default_script() -> list[JobEvent]:
    return [
        JobEvent(type="step", data={"node": "load_memory"}),
        JobEvent(type="step", data={"node": "router"}),
        JobEvent(type="step", data={"node": "generate_answer"}),
        JobEvent(type="message", data={"content": "A fake grounded answer [1].", "citations": []}),
    ]


class FailingExecutor:
    """Raises partway through, so `queue.worker.process_next` is exercised on its
    failure path (an `"error"` event, the Job marked `failed`)."""

    def __init__(self, message: str = "the executor blew up") -> None:
        self._message = message

    def run(self, request: ExecutionRequest) -> Iterator[JobEvent]:
        yield JobEvent(type="step", data={"node": "load_memory"})
        raise RuntimeError(self._message)
