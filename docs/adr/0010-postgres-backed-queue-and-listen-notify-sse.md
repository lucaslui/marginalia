---
status: Accepted
date: 2027-01-02
---

# Postgres-backed queue over Redis/Celery, and LISTEN/NOTIFY for SSE

`docs/spec/decisions/queueing-and-streaming.md` already specifies a Postgres-backed
queue with no separate broker, a worker process, and SSE streaming — this ADR backs
that choice with the reasoning and records the mechanism. Marginalia's low-cost,
no-required-paid-infrastructure constraint (root `CLAUDE.md`, ADR 0001) argues against
Redis/Celery or a managed queue service: at this project's scale (one Researcher, one
deployment), a second durable store to run and back up buys nothing a single Postgres
instance (already required for Knowledge Bases/Papers, ADR 0005) doesn't already give
for free. The queue itself is one table (`Job`) claimed through `SELECT ... FOR UPDATE
SKIP LOCKED` — one atomic `UPDATE ... WHERE id = (subquery)` statement, so the claim and
the lock-skip are a single operation the database serializes, which is what lets several
`marginalia worker` processes run concurrently against the same queue without
double-processing a Job, with no broker-side visibility-timeout or ack/nack protocol to
get right. Enqueuing is idempotent on a client-generated `message_id` (a unique
constraint plus an `IntegrityError` fallback for the concurrent-double-send case), so a
Researcher's retried send is free. SSE delivery is backed by a durable, per-Job
`JobEvent` table, not by `NOTIFY` payloads alone — `NOTIFY` only wakes a listener sooner
than its poll-fallback tick; every event a client sees is always re-read from the table,
so a missed or duplicated notification can never cause a missed or duplicated event, and
a client that reconnects mid-stream (user story 16) just replays the table after its
last-seen id, the same code path a first-time connection takes. The Job's own graph
execution is backed by a durable, Postgres-backed LangGraph checkpointer
(`langgraph-checkpoint-postgres`) rather than the in-memory one seam-1 tests use, so a
worker restart doesn't lose execution state — this is deliberately chosen now so Phase
3's Confirmation Gate (ADR 0004, real `interrupt`/resume) doesn't force a checkpointer
swap later. The consequence is everything in this mechanism being hand-rolled SQL/Python
instead of a battle-tested broker's — acceptable for this project's traffic (a single
Researcher's Conversations) but a choice to revisit if Marginalia ever needed
multi-tenant throughput a broker would handle more gracefully.
