# router

`router.py`'s `classify` is one Decision Engine call (`marginalia.core.models`) answering
`docs/spec/decisions/graph.md`'s three-way question: `question` / `task` /
`needs_more_context` (`RouterIntent`, `RouterDecision`). Plain domain logic with no
LangGraph dependency — `graph.nodes` wraps `classify` into a node and reads
`RouterDecision.intent` to choose the conditional edge.

Phase 2 wires the `question` branch for real; `task` routes to a fixed "not supported
yet" response since the `agent` node doesn't exist until Phase 3 (`docs/ROADMAP.md`) —
see the PR description for this temporary scoping. The schema itself is already the full
three-way shape so Phase 3 doesn't need to redesign it.

This module never imports from `graph` (root `CLAUDE.md`'s module-dependency rule).
