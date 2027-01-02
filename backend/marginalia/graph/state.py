"""The question-path graph's state (`docs/spec/decisions/graph.md`) — the one place
every node's input/output shape is defined. Fields are populated progressively as the
graph runs (`total=False`): a branch that skips a node (e.g. `needs_more_context` never
runs `retrieve_context`) simply never sets that field.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TypedDict
from uuid import UUID

from marginalia.guardrails.schema import InputGuardrailDecision, OutputGuardrailDecision
from marginalia.memory.memory import MemoryContext
from marginalia.rag.search import RetrievedChunk
from marginalia.router.router import RouterDecision


@dataclass(frozen=True)
class Citation:
    """One Paper cited in the final response — derived deterministically from the
    chunks actually given to the generator (`graph.nodes.build_generate_answer_node`),
    never from the generator's own free text, so a citation can't name a Paper the
    retrieval step didn't surface (user story 7)."""

    paper_id: UUID
    heading: str | None


class GraphState(TypedDict, total=False):
    # Input
    knowledge_base_id: UUID
    question: str

    # load_memory
    memory: MemoryContext

    # input_guardrail
    input_guardrail_verdict: InputGuardrailDecision

    # router
    router_verdict: RouterDecision

    # retrieve_context (question branch only)
    retrieved_chunks: list[RetrievedChunk]

    # generate_answer / the fixed-response branches
    draft_answer: str
    citations: list[Citation]

    # output_guardrail
    output_guardrail_verdict: OutputGuardrailDecision

    # Final, Researcher-facing output
    response: str
