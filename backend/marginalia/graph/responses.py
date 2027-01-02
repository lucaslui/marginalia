"""Fixed, non-generated Researcher-facing text for the graph's non-LLM-drafted
branches. These are graph-orchestration policy (what to say when a branch doesn't call
the generator at all, or when the output guardrail rejects a draft), not Decision Engine
output, so they live here rather than in `guardrails`/`router`.
"""

from __future__ import annotations

from marginalia.guardrails.schema import InputGuardrailCategory

NEEDS_MORE_CONTEXT_TEXT = (
    "I don't have enough in this Knowledge Base to answer that confidently. Could you "
    "upload more Papers on this topic, or rephrase your question with more detail?"
)

TASK_NOT_SUPPORTED_TEXT = (
    "Literature Reviews, Suggestions, and other Actions aren't available yet — only "
    "question answering is supported so far. Support for these Actions is coming in a "
    "later phase."
)

CLARIFICATION_REQUEST_TEXT = (
    "I can't confirm that answer is fully grounded in this Knowledge Base, so I'd "
    "rather not risk a wrong citation. Could you rephrase the question, or upload more "
    "Papers covering this topic?"
)

_INPUT_GUARDRAIL_REASONS = {
    InputGuardrailCategory.MANIPULATION: (
        "it looks like an attempt to change my instructions rather than ask a research question"
    ),
    InputGuardrailCategory.OUT_OF_SCOPE: "it falls outside what this Knowledge Base can answer",
    InputGuardrailCategory.SENSITIVE_DATA: (
        "it appears to include sensitive data I shouldn't process"
    ),
}

_DEFAULT_REASON = "it doesn't look like a question I can answer here"


def input_guardrail_blocked_text(category: InputGuardrailCategory) -> str:
    reason = _INPUT_GUARDRAIL_REASONS.get(category, _DEFAULT_REASON)
    return f"I can't help with that request — {reason}."
