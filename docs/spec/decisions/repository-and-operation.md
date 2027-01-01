# Implementation Decisions — Repository and operation

Part of [the spec](../../SPEC.md).

Monorepo for this project (backend Python/uv/FastAPI, frontend React/Vite/TypeScript),
organized by domain concept (graph, rag, ingestion, memory, guardrails, router, actions,
queue, api, observability, evals) — the same breakdown this spec's own
[decisions/](.) directory mirrors. Domain identifiers in English throughout, for
international reach, since this is a public portfolio project. Docker Compose for local
Postgres + Qdrant. Persistence and schema migrations
([ADR 0005](../../adr/0005-sqlalchemy-and-alembic-for-persistence-and-migrations.md))
use SQLAlchemy 2.0's async ORM (declarative models under each domain concept) backed by
Alembic for migrations, still on the `psycopg` (3.x) driver via SQLAlchemy's
async-capable `postgresql+psycopg` dialect. The `/health`
endpoint's Postgres check is the one exception, staying on raw psycopg as a lightweight
liveness probe orthogonal to the ORM/migration layer.

The frontend's styling foundation is Tailwind CSS v4 plus a small hand-rolled
`frontend/src/components/ui/` folder (`Button`, `Input`, `Checkbox`, `Card`, `Badge`,
`Dialog`, `EmptyState`, `Spinner`, `Brand`), not a component-library dependency
(shadcn/ui, Radix, Mantine, Chakra, etc.) — see
[ADR 0007](../../adr/0007-tailwind-and-hand-rolled-ui-components.md). Design tokens are
semantic CSS custom properties in `index.css` (a gray-neutral palette with one blue
accent, status colors for Paper state), redefined under
`@media (prefers-color-scheme: dark)` and exposed to Tailwind via `@theme inline`, so
components use `bg-canvas`/`text-ink`-style classes rather than a raw Tailwind color. A
manual light/dark toggle in the header overrides the OS preference via a `data-theme`
attribute, persisted in `localStorage`; with no stored override the OS preference is
followed as before.
