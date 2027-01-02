"""SQLAlchemy async engine and session factory — the one place `DATABASE_URL` turns
into a connection (see ADR 0005 and `docs/spec/decisions/repository-and-operation.md`).
Alembic's `env.py` reuses `async_database_url` so migrations connect the same way the
app does. The driver stays `psycopg` (3.x), which SQLAlchemy's `postgresql+psycopg`
dialect can run in async mode directly — no separate async driver dependency needed.

`Base` is the one declarative base every domain concept's `models.py` maps its ORM
classes onto (`ingestion/models.py`, `queue/models.py`, ...). A single shared `MetaData`
is a SQLAlchemy/Alembic necessity, not a layering choice: a `ForeignKey("other_table.id")`
only resolves against tables registered in the *same* `MetaData`, and Alembic's
autogenerate needs one `MetaData` to diff the whole schema against. Domain concepts still
each own their own model classes in their own file — this is just the one piece of ORM
plumbing (alongside `core.settings`) that has to be cross-cutting per root `CLAUDE.md`.
"""

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass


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
