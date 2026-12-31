# Implementation Decisions — Models

Part of [the spec](../../SPEC.md). See [ADR 0001](../../adr/0001-cheap-llm-instead-of-paid-decision-service.md)
and [ADR 0002](../../adr/0002-three-model-roles-openai-and-groq.md).

Three named roles from a model factory, swappable per environment variable: generator
(OpenAI, cheap tier), worker (Groq, free/cheap open-weights model), judge (OpenAI, used
only by evals, never in production traffic). The Decision Engine is a fourth, narrower
use of the generator-tier provider: structured-output calls (Pydantic schema) answering
typed yes/no or multiple-choice questions for guardrails, routing and the confirmation
gate — not a separate service.

**Current implementation status (Phase 1):** only the worker role exists so far, and
only as a direct `groq` SDK call scoped to Paper metadata extraction
(`backend/marginalia/ingestion/metadata.py`), not yet the generic swappable factory
described above — that lands in Phase 2 once the Decision Engine/router/guardrails need
all three roles and a real swap point. `groq_api_key`/`groq_worker_model` in
`marginalia.core.settings` are today's model configuration; the generator and judge
roles, and the factory itself, don't exist in code yet.
