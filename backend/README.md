# Backend

Python backend, organized by domain concept (see root `CLAUDE.md`): one top-level
package per concept under `marginalia/`, plus `marginalia/core/` for cross-cutting
infrastructure (settings) that doesn't belong to any one concept. Each concept package
gets its own short README once it has code.

## Running locally

From this directory:

```bash
uv sync
uv run marginalia api          # http://localhost:8000, needs Postgres + Qdrant (see root docker-compose.yml)
uv run pytest                  # -m "not integration" skips the Postgres/Qdrant-backed tests
uv run ruff check .
uv run ruff format --check .
uv run mypy marginalia
```

`.env` is read from wherever `uv run marginalia ...` is invoked from — run it from the
repository root (`uv run --project backend marginalia api`) so it picks up the root
`.env` alongside `docker-compose.yml`.
