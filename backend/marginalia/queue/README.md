# queue

The Postgres-backed queue, worker and SSE stream
(`docs/spec/decisions/queueing-and-streaming.md`) — no Redis/Celery, everything lives in
Postgres: `models.py` has the four tables (`Conversation`/`Message`, the chat-level
entities from `docs/GLOSSARY.md`, plus `Job`/`JobEvent`, the queue's own bookkeeping);
`conversations.py` is the Conversation/Message repository; `jobs.py` is the queue
itself — `send_message` (idempotent enqueue, keyed on a Researcher's client-generated
`message_id`) and `claim_next` (the `FOR UPDATE SKIP LOCKED` claim query that lets
several worker processes run against the same queue without double-processing a Job);
`events.py` is the durable, per-Job event log an SSE client replays, woken up by
Postgres `LISTEN`/`NOTIFY` rather than polled tightly (a missed/duplicate notification
never loses or double-sends an event — the table, not the notification, is the source
of truth, which is also what makes reconnect-catch-up possible); `executor.py` defines
the `GraphExecutor` port (`clean-architecture` skill) a Job is run through — a real
compiled LangGraph graph (`marginalia.graph`, Task 1) in production, a scripted fake in
tests (`worker-testing` skill, `tests/queue/fakes.py`); `worker.py`'s `process_next`
claims and fully processes one Job, and is what both `marginalia worker` (`cli.py`,
looping it forever) and tests (calling it directly, no CLI process needed) drive.

Conversation/Message persistence lives here rather than its own module because the two
are inseparable from how a message actually gets answered: sending one always enqueues
exactly one Job, and the Assistant's reply is recorded as a Message only once that Job's
`GraphExecutor` produces a final answer — there's no meaningful "Conversation" concept
independent of the queue that drives it.

Per root `CLAUDE.md`'s module-dependency rule, `queue` is allowed to import from `graph`
(`executor.py`'s `RealGraphExecutor`) — `graph` never imports back. A durable,
Postgres-backed LangGraph checkpointer (`langgraph-checkpoint-postgres`, wired in
`cli.py`'s `worker` command) backs the real graph, so execution state survives a worker
restart — the same durability Phase 3's Confirmation Gate will need for real
interrupt/resume, so this task's queue/checkpointer shape doesn't need rework when that
phase lands.

Tested via seam 2 (`docs/spec/testing.md`): the HTTP API (`marginalia.api.conversations`)
against real Postgres, with a scripted `GraphExecutor` standing in for the real graph
(`tests/integration/test_conversations.py`) — enqueue/idempotency/concurrent-claim/SSE
ordering/termination/reconnect-catch-up, zero model API key anywhere in this seam.
