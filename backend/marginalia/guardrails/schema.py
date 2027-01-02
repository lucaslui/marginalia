"""Shared Decision Engine schemas for both guardrails (`docs/GLOSSARY.md`'s Input/Output
Guardrail, `docs/spec/decisions/graph.md`)."""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel


class GuardrailVerdict(StrEnum):
    ALLOW = "allow"
    BLOCK = "block"


class InputGuardrailCategory(StrEnum):
    NONE = "none"
    MANIPULATION = "manipulation"
    OUT_OF_SCOPE = "out_of_scope"
    SENSITIVE_DATA = "sensitive_data"


class InputGuardrailDecision(BaseModel):
    verdict: GuardrailVerdict
    category: InputGuardrailCategory = InputGuardrailCategory.NONE
    reasoning: str = ""


class OutputGuardrailCategory(StrEnum):
    NONE = "none"
    CLAIMS_OUTSIDE_CONTEXT = "claims_outside_context"
    FABRICATED_CITATION = "fabricated_citation"


class OutputGuardrailDecision(BaseModel):
    verdict: GuardrailVerdict
    category: OutputGuardrailCategory = OutputGuardrailCategory.NONE
    reasoning: str = ""
