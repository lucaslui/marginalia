# Implementation Decisions — Queueing and streaming

Part of [the spec](../../SPEC.md). See
[ADR 0010](../../adr/0010-postgres-backed-queue-and-listen-notify-sse.md) (`Proposed`,
pending Lucas's acceptance).

Postgres-backed queue (no Redis), a worker process consuming jobs, SSE for streaming
tokens/tool-calls/step-events back to the Researcher, idempotent on a client-generated
message id.
