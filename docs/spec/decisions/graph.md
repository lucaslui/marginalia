# Implementation Decisions — Graph

Part of [the spec](../../SPEC.md).

Nodes, in order: `load_memory` (semantic/episodic/procedural recall for this
Researcher+Knowledge Base) → `input_guardrail` (Decision Engine: manipulation attempt,
out-of-scope, sensitive data) → `router` (Decision Engine: `question` / `task` /
`needs_more_context`) → on `question`: `retrieve_context` (hybrid search) +
`generate_answer`; on `task`: `agent` (tool-calling loop over the four Actions,
`generate_literature_review` and Knowledge-Base-deletion go through the
`confirmation_gate` first); on `needs_more_context`: fixed response asking for more
Papers/detail → `output_guardrail` (Decision Engine: claims outside retrieved context,
fabricated citation) → `save_memory`. A single retry to the generating node happens on
output-guardrail rejection; a second rejection returns a Clarification Request instead
of escalating to a human (there is no separate operator role in v1).
