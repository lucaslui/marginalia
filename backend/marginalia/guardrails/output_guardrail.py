"""The Output Guardrail (`docs/GLOSSARY.md`): checks the Assistant's draft answer for a
claim outside the retrieved context, or a fabricated citation, before it reaches the
Researcher. One Decision Engine call, no LangGraph dependency here — `graph.nodes`
adapts `check_output` into a node."""

from __future__ import annotations

from marginalia.core.models import DecisionEngine
from marginalia.guardrails.schema import OutputGuardrailDecision

_SYSTEM_PROMPT = (
    "You are the output guardrail for a research-paper assistant. You are given the "
    "Researcher's question, the retrieved Knowledge Base context the draft answer was "
    "supposed to be grounded in, and the draft answer itself. Block the draft only if "
    "it makes a claim not supported by the retrieved context, or cites a source/Paper "
    "that isn't present in the retrieved context. Otherwise allow it."
)


def check_output(
    decision_engine: DecisionEngine, *, question: str, context: str, draft_answer: str
) -> OutputGuardrailDecision:
    user = (
        f"Question: {question}\n\n"
        f"Retrieved context:\n{context or '(no context retrieved)'}\n\n"
        f"Draft answer:\n{draft_answer}"
    )
    return decision_engine.decide(system=_SYSTEM_PROMPT, user=user, schema=OutputGuardrailDecision)
