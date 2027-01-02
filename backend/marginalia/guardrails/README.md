# guardrails

`schema.py` holds the shared `GuardrailVerdict` (`allow`/`block`) plus one category enum
and decision model per guardrail. `input_guardrail.py`'s `check_input` (manipulation,
out-of-scope, sensitive data) and `output_guardrail.py`'s `check_output` (claims outside
context, fabricated citation) are each one Decision Engine call
(`marginalia.core.models`) — see `docs/GLOSSARY.md`'s Input/Output Guardrail and
`docs/spec/decisions/graph.md`.

Plain domain logic, no LangGraph dependency: `graph.nodes` wraps both functions into
nodes and reads the verdict to decide the conditional edge. A `block` verdict short-
circuits to a fixed response rather than retrying — the single-retry-then-Clarification-
Request behavior on an output-guardrail rejection is Phase 4 scope (`docs/ROADMAP.md`);
see the PR description.

This module never imports from `graph` (root `CLAUDE.md`'s module-dependency rule).
