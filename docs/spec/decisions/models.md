# Implementation Decisions — Models

Part of [the spec](../../SPEC.md). See [ADR 0001](../../adr/0001-cheap-llm-instead-of-paid-decision-service.md),
[ADR 0002](../../adr/0002-three-model-roles-openai-and-groq.md),
[ADR 0008](../../adr/0008-anthropic-replaces-openai-for-the-generator-role.md) (`status: Proposed`)
and [ADR 0009](../../adr/0009-langgraph-for-the-question-path-and-a-swappable-model-client-port.md)
(`status: Proposed`).

Three named roles from a model factory, swappable per environment variable: generator
(Anthropic, cheap tier — `claude-haiku-5-5`, ADR 0008, superseding ADR 0002 for this role
only), worker (Groq, free/cheap open-weights model), judge (OpenAI, used only by evals,
never in production traffic, per ADR 0002 — unaffected by ADR 0008 and not yet built).
The Decision Engine is a fourth, narrower use of the generator-tier provider:
structured-output calls (Pydantic schema) answering typed yes/no or multiple-choice
questions for guardrails, routing and the confirmation gate — not a separate service,
and always at low `effort` since these calls are latency-sensitive.

**Current implementation status (Phase 2, pending ADR 0008/0009 acceptance):** the
generic swappable factory now exists (`marginalia.core.models`) — one `ModelClient`
port, an `AnthropicModelClient` adapter (generator role) and a `GroqModelClient` adapter
(worker role, replacing Phase 1's direct `groq` SDK call in
`backend/marginalia/ingestion/metadata.py`), resolved via `generator()`/`worker()`
reading `marginalia.core.settings` (`anthropic_api_key`/`generator_model`,
`groq_api_key`/`groq_worker_model`). The judge role still doesn't exist in code — it's
Phase 5 scope (evals).
