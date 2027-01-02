"""Node factories: each `build_*_node` closes over the ports/adapters a node needs
(`ModelClient`, `DecisionEngine`, `rag.search.Retriever`) and returns a plain
`GraphState -> dict` callable LangGraph can run — the adapting-to-LangGraph's-shape glue
lives here, while the actual decisions (what the router classifies, what a guardrail
blocks) live in `router`/`guardrails`, which know nothing about LangGraph or
`GraphState`. Wiring (which adapter backs which port) happens in `graph.build`.
"""

from __future__ import annotations

from typing import Any, Protocol

from marginalia.core.models import DecisionEngine, ModelClient
from marginalia.graph import responses
from marginalia.graph.state import Citation, GraphState
from marginalia.guardrails import input_guardrail, output_guardrail
from marginalia.guardrails.schema import GuardrailVerdict
from marginalia.memory import memory
from marginalia.rag.search import RetrievedChunk, Retriever
from marginalia.router import router


class Node(Protocol):
    """A plain `GraphState -> partial state update` callable LangGraph can run. A
    `Protocol` class rather than a `Callable[[GraphState], dict[str, Any]]` type alias —
    the latter doesn't unify with LangGraph's `add_node` overloads (a known mypy/stub
    interaction with bounded-TypeVar overloads resolved against the `Callable[...]`
    special form, as opposed to a concrete function or `Protocol` type)."""

    def __call__(self, state: GraphState) -> dict[str, Any]: ...


_GENERATE_ANSWER_SYSTEM_PROMPT = (
    "You are a research assistant answering questions strictly from the Researcher's "
    "own Knowledge Base. Answer using only the numbered context blocks provided — never "
    "from general/training knowledge. Cite every claim inline with the matching [n] "
    "marker. If the context doesn't answer the question, say so plainly instead of "
    "guessing."
)


def build_load_memory_node() -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        return {"memory": memory.load_memory(knowledge_base_id=state["knowledge_base_id"])}

    return node


def build_input_guardrail_node(decision_engine: DecisionEngine) -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        verdict = input_guardrail.check_input(decision_engine, question=state["question"])
        update: dict[str, Any] = {"input_guardrail_verdict": verdict}
        if verdict.verdict == GuardrailVerdict.BLOCK:
            update["response"] = responses.input_guardrail_blocked_text(verdict.category)
            update["citations"] = []
        return update

    return node


def route_after_input_guardrail(state: GraphState) -> str:
    verdict = state["input_guardrail_verdict"]
    return "blocked" if verdict.verdict == GuardrailVerdict.BLOCK else "allowed"


def build_router_node(decision_engine: DecisionEngine) -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        decision = router.classify(decision_engine, question=state["question"])
        return {"router_verdict": decision}

    return node


def route_after_router(state: GraphState) -> str:
    return state["router_verdict"].intent.value


def build_retrieve_context_node(retriever: Retriever, *, limit: int = 8) -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        chunks = retriever(
            state["question"], knowledge_base_id=state["knowledge_base_id"], limit=limit
        )
        return {"retrieved_chunks": chunks}

    return node


def build_generate_answer_node(generator: ModelClient) -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        chunks = state.get("retrieved_chunks", [])
        user_prompt = (
            f"Knowledge Base context:\n{_format_context(chunks)}\n\nQuestion: {state['question']}"
        )
        answer = generator.generate_text(system=_GENERATE_ANSWER_SYSTEM_PROMPT, user=user_prompt)
        return {"draft_answer": answer, "citations": _citations_from_chunks(chunks)}

    return node


def build_needs_more_context_node() -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        return {"draft_answer": responses.NEEDS_MORE_CONTEXT_TEXT, "citations": []}

    return node


def build_task_not_supported_node() -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        return {"draft_answer": responses.TASK_NOT_SUPPORTED_TEXT, "citations": []}

    return node


def build_output_guardrail_node(decision_engine: DecisionEngine) -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        chunks = state.get("retrieved_chunks", [])
        verdict = output_guardrail.check_output(
            decision_engine,
            question=state["question"],
            context="\n\n".join(chunk.text for chunk in chunks),
            draft_answer=state.get("draft_answer", ""),
        )
        if verdict.verdict == GuardrailVerdict.BLOCK:
            return {
                "output_guardrail_verdict": verdict,
                "response": responses.CLARIFICATION_REQUEST_TEXT,
                "citations": [],
            }
        return {
            "output_guardrail_verdict": verdict,
            "response": state.get("draft_answer", ""),
            "citations": state.get("citations", []),
        }

    return node


def build_save_memory_node() -> Node:
    def node(state: GraphState) -> dict[str, Any]:
        memory.save_memory(knowledge_base_id=state["knowledge_base_id"])
        return {}

    return node


def _format_context(chunks: list[RetrievedChunk]) -> str:
    if not chunks:
        return "(no context retrieved)"
    blocks = []
    for index, chunk in enumerate(chunks, start=1):
        label = f"Paper {chunk.paper_id}" + (f", {chunk.heading}" if chunk.heading else "")
        blocks.append(f"[{index}] ({label})\n{chunk.text}")
    return "\n\n".join(blocks)


def _citations_from_chunks(chunks: list[RetrievedChunk]) -> list[Citation]:
    """Deduplicated, order-preserving — one citation per distinct (Paper, section), not
    one per chunk."""
    seen: set[tuple[str, str | None]] = set()
    citations: list[Citation] = []
    for chunk in chunks:
        key = (str(chunk.paper_id), chunk.heading)
        if key in seen:
            continue
        seen.add(key)
        citations.append(Citation(paper_id=chunk.paper_id, heading=chunk.heading))
    return citations
