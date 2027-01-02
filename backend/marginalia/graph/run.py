"""A thin entry point over the compiled graph, so a caller (the API/queue wiring in
Tasks 2-3) invokes it by Knowledge Base/question/thread rather than knowing
`GraphState`'s internal field names."""

from __future__ import annotations

from dataclasses import dataclass
from uuid import UUID

from langgraph.graph.state import CompiledStateGraph

from marginalia.graph.state import Citation, GraphState


@dataclass(frozen=True)
class AssistantReply:
    text: str
    citations: list[Citation]


def invoke(
    graph: CompiledStateGraph[GraphState, None, GraphState, GraphState],
    *,
    knowledge_base_id: UUID,
    question: str,
    thread_id: str,
) -> AssistantReply:
    result = graph.invoke(
        {"knowledge_base_id": knowledge_base_id, "question": question},
        config={"configurable": {"thread_id": thread_id}},
    )
    return AssistantReply(text=result["response"], citations=result.get("citations", []))
