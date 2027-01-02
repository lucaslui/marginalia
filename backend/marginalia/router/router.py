"""The router (`docs/GLOSSARY.md`, `docs/spec/decisions/graph.md`): a Decision Engine
call classifying the Researcher's message as `question` (answerable by retrieval),
`task` (an Action the Assistant performs), or `needs_more_context` (too vague/
underspecified to answer or act on as written).

Built against the real three-way shape from the start, even though Phase 2 only wires
up the `question` branch for real — `task` routes to a fixed "not supported yet"
response until Phase 3 adds the `agent` node, so this schema doesn't need to change
then. No LangGraph dependency here: `graph.nodes` adapts `classify` to a graph node.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, Field

from marginalia.core.models import DecisionEngine


class RouterIntent(StrEnum):
    QUESTION = "question"
    TASK = "task"
    NEEDS_MORE_CONTEXT = "needs_more_context"


class RouterDecision(BaseModel):
    intent: RouterIntent
    reasoning: str = Field(
        default="", description="One short sentence explaining the classification."
    )


_SYSTEM_PROMPT = (
    "You are the router for a research-paper assistant scoped to one Knowledge Base (a "
    "private collection of the Researcher's own Papers). Classify the Researcher's "
    "message into exactly one of:\n"
    "- 'question': answerable by retrieving passages from the Knowledge Base.\n"
    "- 'task': asks for an Action the Assistant performs (a Literature Review, "
    "next-step Suggestions, looking up a specific Paper's metadata), not a direct "
    "question.\n"
    "- 'needs_more_context': too vague or underspecified to answer or act on as "
    "written.\n"
    "Never guess; when unsure between 'question' and 'needs_more_context', prefer "
    "'needs_more_context'."
)


def classify(decision_engine: DecisionEngine, *, question: str) -> RouterDecision:
    return decision_engine.decide(system=_SYSTEM_PROMPT, user=question, schema=RouterDecision)
