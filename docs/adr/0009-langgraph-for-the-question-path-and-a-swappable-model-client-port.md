---
status: Accepted
date: 2027-01-01
---

# LangGraph for the question-path graph, and a swappable `ModelClient` port

`docs/spec/decisions/graph.md` specifies a fixed node sequence with conditional
branching on the router's and guardrails' verdicts (`load_memory` → `input_guardrail` →
`router` → branch → `output_guardrail` → `save_memory`), plus — from Phase 3 on — an
agent tool-calling loop and interrupt/resume for the Confirmation Gate. LangGraph's
`StateGraph` is the decision: explicit nodes and conditional edges over a typed state
object match the spec's own diagram directly, its checkpointer gives Phase 3/4 the
interrupt/resume and durable-conversation-state mechanics for free instead of hand-rolled
ones, and an in-memory checkpointer is enough for seam-1 tests
(`docs/spec/testing.md`) with zero extra infrastructure. The three model roles plus the
Decision Engine (`docs/spec/decisions/models.md`) are implemented as one `ModelClient`
Protocol (port) with a `DecisionEngine` wrapper around it, each role resolved by a small
factory reading environment variables — not a LangChain chat-model wrapper — so that
`router`/`guardrails`/`graph` domain logic depends only on that port (per the
`clean-architecture` skill), a test can substitute a fake implementation with zero
real API keys, and swapping a role's provider (ADR 0008) never touches a call site. The
consequence is an added dependency (`langgraph`) and a StateGraph-shaped mental model for
every future graph-adjacent phase, in exchange for not hand-rolling conditional
branching, checkpointing and (later) interrupt/resume ourselves.
