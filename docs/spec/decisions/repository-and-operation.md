# Implementation Decisions — Repository and operation

Part of [the spec](../../SPEC.md).

Monorepo for this project (backend Python/uv/FastAPI, frontend React/Vite/TypeScript),
organized by domain concept (graph, rag, ingestion, memory, guardrails, router, actions,
queue, api, observability, evals) — the same breakdown this spec's own
[decisions/](.) directory mirrors. Domain identifiers in English throughout, for
international reach, since this is a public portfolio project. Docker Compose for local
Postgres + Qdrant. Persistence and schema migrations: a proposal
([ADR 0005](../../adr/0005-sqlalchemy-and-alembic-for-persistence-and-migrations.md),
pending Lucas's acceptance) uses SQLAlchemy 2.0's async ORM (declarative models under
each domain concept) backed by Alembic for migrations, still on the `psycopg` (3.x)
driver via SQLAlchemy's async-capable `postgresql+psycopg` dialect. The `/health`
endpoint's Postgres check is the one exception, staying on raw psycopg as a lightweight
liveness probe orthogonal to the ORM/migration layer.
