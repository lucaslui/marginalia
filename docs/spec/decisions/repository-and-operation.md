# Implementation Decisions — Repository and operation

Part of [the spec](../../SPEC.md).

Monorepo for this project (backend Python/uv/FastAPI, frontend React/Vite/TypeScript),
organized by domain concept (graph, rag, ingestion, memory, guardrails, router, actions,
queue, api, observability, evals) — the same breakdown this spec's own
[decisions/](.) directory mirrors. Domain identifiers in English throughout, for
international reach, since this is a public portfolio project. Docker Compose for local
Postgres + Qdrant.
