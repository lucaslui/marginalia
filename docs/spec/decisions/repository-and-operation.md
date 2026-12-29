# Implementation Decisions — Repository and operation

Part of [the spec](../../SPEC.md).

Monorepo for this project (backend Python/uv/FastAPI, frontend React/Vite/TypeScript),
organized by domain concept (graph, rag, ingestion, memory, guardrails, router, actions,
queue, api, observability, evals) — the same breakdown this spec's own
[decisions/](.) directory mirrors. Domain identifiers in English throughout, for
international reach, since this is a public portfolio project. Docker Compose for local
Postgres + Qdrant. No ORM: plain psycopg (pooled via `psycopg_pool` for the API and,
later, the worker) against raw SQL. Schema migrations: a proposal
([ADR 0005](../../adr/0005-hand-rolled-sql-migrations-instead-of-alembic.md), pending
Lucas's acceptance) applies `backend/migrations/*.sql` files in order with a hand-rolled
runner tracking applied filenames in a `migrations` table, instead of Alembic.
