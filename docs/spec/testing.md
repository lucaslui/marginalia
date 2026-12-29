# Testing Decisions

Part of [the spec](../SPEC.md).

Two seams: (1) the compiled graph invoked with fake models and a fake Decision Engine
returning fixed structured outputs, over an in-memory checkpointer/store — exercises
routing, guardrails, the confirmation gate and interrupt/resume without spending a
token; (2) the HTTP API against real Postgres and Qdrant (via docker-compose) with the
graph replaced by a fake executor emitting known events — exercises the queue,
idempotency, SSE and the confirmation-gate API contract. Unit tests below that only
where isolated logic deserves it (chunkers, the structured-output-to-filter translation,
guardrail/gate thresholds). CI runs without any paid API key.
