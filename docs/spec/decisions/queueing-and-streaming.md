# Implementation Decisions — Queueing and streaming

Part of [the spec](../../SPEC.md).

Postgres-backed queue (no Redis), a worker process consuming jobs, SSE for streaming
tokens/tool-calls/step-events back to the Researcher, idempotent on a client-generated
message id.
