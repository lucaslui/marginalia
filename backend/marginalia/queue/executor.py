"""The `GraphExecutor` port (`clean-architecture` skill): what `queue.worker` asks to
run a Job, without knowing whether that's the real compiled question-path graph (Task 1,
`marginalia.graph`) or, in tests (`worker-testing` skill), a fake emitting a scripted
sequence of events. This is the one place `queue` imports from `graph` — allowed per
root `CLAUDE.md` ("the graph module may import from the others; the others never import
from the graph" — `queue` importing `graph` is the reverse direction, not a violation of
that rule).

Events are intentionally a free-form `type`/`data` pair rather than a closed set of
dataclasses: `docs/spec/decisions/queueing-and-streaming.md` names tokens, tool-calls
and step-events as the kinds a later phase's executor will emit (tool-calls arrive with
Phase 3's `agent` node), and this port shouldn't need to change shape when that lands.
`queue.worker` treats exactly one `type` specially (`"message"`, the final
Researcher-facing reply) to record the Assistant's `Message`; everything else is
persisted and streamed as-is.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Protocol
from uuid import UUID

from langchain_core.runnables import RunnableConfig
from langgraph.graph.state import CompiledStateGraph

from marginalia.graph.state import GraphState


@dataclass(frozen=True)
class ExecutionRequest:
    job_id: UUID
    thread_id: str
    knowledge_base_id: UUID
    question: str


@dataclass(frozen=True)
class JobEvent:
    type: str
    data: dict[str, Any]


class GraphExecutor(Protocol):
    """Runs one Job to completion, yielding events in the order they should be
    persisted/streamed. Raising from the generator marks the Job failed (`queue.worker`
    appends an `"error"` event instead of propagating); it's not this port's job to
    distinguish a graph-internal failure from anything else."""

    def run(self, request: ExecutionRequest) -> Iterator[JobEvent]: ...


class RealGraphExecutor:
    """Wraps Task 1's compiled question-path graph. Streams one `"step"` event per node
    the graph actually visits (`stream_mode="updates"`) — the coarsest-grained
    step-events `docs/spec/decisions/queueing-and-streaming.md` asks for, since no node
    in this graph streams its own output token-by-token yet — followed by a final
    `"message"` event carrying the Researcher-facing response and its citations, read
    back from the graph's own (checkpointed) state once the run completes.
    """

    def __init__(self, graph: CompiledStateGraph[GraphState, None, GraphState, GraphState]) -> None:
        self._graph = graph

    def run(self, request: ExecutionRequest) -> Iterator[JobEvent]:
        config: RunnableConfig = {"configurable": {"thread_id": request.thread_id}}
        inputs: GraphState = {
            "knowledge_base_id": request.knowledge_base_id,
            "question": request.question,
        }
        for update in self._graph.stream(inputs, config=config, stream_mode="updates"):
            for node_name in update:
                yield JobEvent(type="step", data={"node": node_name})

        final_state = self._graph.get_state(config).values
        yield JobEvent(
            type="message",
            data={
                "content": final_state.get("response", ""),
                "citations": [
                    {"paper_id": str(citation.paper_id), "heading": citation.heading}
                    for citation in final_state.get("citations", [])
                ],
            },
        )
