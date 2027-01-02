# Backend

Python backend, organized by domain concept (see root `CLAUDE.md`): one top-level
package per concept under `marginalia/`, plus `marginalia/core/` for cross-cutting
infrastructure (settings) that doesn't belong to any one concept. Each concept package
gets its own short README once it has code.

## Running locally

From this directory:

```bash
uv sync
uv run alembic upgrade head     # applies pending migrations (needs Postgres up)
uv run marginalia api          # http://localhost:8000, needs Postgres + Qdrant (see root docker-compose.yml)
uv run marginalia worker       # claims/processes queued Jobs (see marginalia/queue/README.md); needs ANTHROPIC_API_KEY
uv run pytest                  # -m "not integration" skips the Postgres/Qdrant-backed tests
uv run ruff check .
uv run ruff format --check .
uv run mypy marginalia
```

`.env` is read from wherever `uv run marginalia ...`/`uv run alembic ...` is invoked
from — run them from the repository root (e.g.
`uv run --project backend alembic -c backend/alembic.ini upgrade head`) so they pick up
the root `.env` alongside `docker-compose.yml`.

## Schema migrations

SQLAlchemy 2.0 (async) + Alembic — see
[ADR 0005](../docs/adr/0005-sqlalchemy-and-alembic-for-persistence-and-migrations.md).
Models live next to the domain concept they belong to (e.g.
`marginalia/ingestion/models.py`); `alembic/env.py` points `target_metadata` at each
model module so `alembic revision --autogenerate` can diff the schema. Revisions live in
`alembic/versions/`.
