"""SQLAlchemy async engine and session factory — the one place `DATABASE_URL` turns
into a connection (see ADR 0005 and `docs/spec/decisions/repository-and-operation.md`).
Alembic's `env.py` reuses `async_database_url` so migrations connect the same way the
app does. The driver stays `psycopg` (3.x), which SQLAlchemy's `postgresql+psycopg`
dialect can run in async mode directly — no separate async driver dependency needed.
"""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)


def async_database_url(database_url: str) -> str:
    """`DATABASE_URL` is a plain `postgresql://` URL, also used by the sync `/health`
    check (plain psycopg) and, unmodified, by `.env.example` — this is the only place
    it gets the `+psycopg` suffix SQLAlchemy's async engine needs to pick the
    async-capable driver."""
    if database_url.startswith("postgresql://"):
        return "postgresql+psycopg://" + database_url.removeprefix("postgresql://")
    return database_url


def create_engine(database_url: str) -> AsyncEngine:
    return create_async_engine(async_database_url(database_url))


def create_session_factory(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(engine, expire_on_commit=False)
