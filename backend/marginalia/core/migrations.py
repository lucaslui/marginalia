"""Schema migrations: the `.sql` files in `backend/migrations/`, applied in filename
order, each one exactly once (see ADR 0005 — a hand-rolled runner instead of Alembic,
since there is no ORM here to autogenerate a diff from).
"""

from pathlib import Path

from marginalia.core.db import connect

MIGRATIONS_DIR = Path(__file__).resolve().parent.parent.parent / "migrations"


def migrate(database_url: str) -> list[str]:
    """Applies migrations not yet recorded in the `migrations` table. Returns the
    filenames applied by this call (empty if the schema was already up to date)."""
    applied: list[str] = []
    with connect(database_url) as conn:
        conn.execute(
            "CREATE TABLE IF NOT EXISTS migrations "
            "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())"
        )
        conn.commit()
        already_applied = {
            row["name"] for row in conn.execute("SELECT name FROM migrations").fetchall()
        }
        for path in sorted(MIGRATIONS_DIR.glob("*.sql")):
            if path.name in already_applied:
                continue
            with conn.transaction():
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO migrations (name) VALUES (%s)", (path.name,))
            applied.append(path.name)
    return applied
