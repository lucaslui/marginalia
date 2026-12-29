# Human-in-the-loop without a separate operator role

The reference architecture's Confirmation Gate pauses the graph for a staff member (an
"Atendente") to approve a customer-facing action on someone else's behalf. Marginalia is
a single-Researcher tool in v1 (see Out of Scope in `docs/SPEC.md`): there is no second
human role to put in that seat. The interrupt/resume mechanism is still worth keeping —
pausing before a costly or destructive action and waiting for explicit confirmation is
good practice regardless of who gives it — so the Confirmation Gate pauses the graph via
LangGraph's interrupt/resume and waits for the Researcher's own confirmation, for exactly
two actions: starting a `generate_literature_review` (slow and token-costly) and deleting
a Knowledge Base (destructive, irreversible). This is "are you sure?" implemented as a
real graph checkpoint instead of a client-side dialog, which means it is tested the same
way the rest of the graph is (fake models, no tokens spent) and cannot be bypassed by a
frontend bug. Introducing a second account/role purely to have someone to approve
actions was rejected as scope the product doesn't need — if a shared/team Knowledge Base
is ever built (see Out of Scope), this ADR should be revisited.
