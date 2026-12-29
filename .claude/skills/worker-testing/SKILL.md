---
name: worker-testing
description: Use when testing Marginalia's Postgres-backed queue, worker and SSE streaming (the HTTP API seam in docs/spec/testing.md) — idempotency, LISTEN/NOTIFY concurrency, and the Confirmation Gate's interrupt/resume contract.
---

# Worker and queue testing

Covers seam 2 from `docs/spec/testing.md`: the HTTP API against real Postgres and Qdrant
(via `docker-compose`), with the graph replaced by a fake executor emitting known events.
No Redis or dedicated broker exists in this architecture (see
`docs/spec/decisions/queueing-and-streaming.md`) — the queue, idempotency and the SSE
stream all live in Postgres, so this is where that design earns its test coverage. The
Confirmation Gate contract below also follows
`docs/spec/decisions/human-in-the-loop.md`.

## Specifically verify

- **Enqueue**: a new job returns `202` with a job id; the job row exists in Postgres in
  the expected initial state.
- **Idempotency**: enqueuing the same logical request twice with the same idempotency key
  does not create a second job — the second call returns the existing job's id/state.
- **Concurrency**: two worker instances racing on `FOR UPDATE SKIP LOCKED` (or whatever
  the actual claim query is) never both process the same job — run them concurrently
  against the same row and assert exactly one side effect happened.
- **SSE stream**: events arrive in the order they were produced, the stream terminates
  cleanly on completion or error (no hanging connection), and a client reconnecting
  mid-job catches up correctly rather than missing or repeating events.
- **Confirmation Gate**: interrupt pauses the job in a resumable state; approving resumes
  and completes the side effect; rejecting resumes into the rejected branch *without*
  executing the side effect; resuming the same approval twice does not replay the side
  effect a second time.

## How

Use a fake executor (per `docs/spec/testing.md`) that emits a scripted sequence of known events
instead of actually running the graph — this isolates queue/worker/streaming behavior
from graph correctness, which belongs to `backend-testing`. Prefer polling with a timeout
over a fixed `sleep` when asserting on async worker behavior, so tests stay fast when
things are fine and fail with a clear timeout instead of a flaky race when they aren't.

## CI constraint

Same as the rest of `docs/spec/testing.md`: this seam needs real Postgres and Qdrant (via
`docker-compose`), but still zero paid LLM API key — the executor is fake.
