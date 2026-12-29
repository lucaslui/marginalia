# Implementation Decisions — Human-in-the-loop

Part of [the spec](../../SPEC.md). See
[ADR 0004](../../adr/0004-human-in-the-loop-without-an-operator-role.md).

The Confirmation Gate pauses the graph via LangGraph's interrupt/resume before a
Literature Review generation or a Knowledge-Base deletion, and resumes once the
Researcher confirms via the API — there is no separate approver; the Researcher
confirms their own critical actions. This keeps a real interrupt/resume checkpoint
without inventing an operator role the product doesn't have.
