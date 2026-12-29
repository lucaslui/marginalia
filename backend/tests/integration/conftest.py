"""Shared fixtures for seam 2 (see `docs/spec/testing.md`): the HTTP API against real
Postgres and Qdrant.
"""

from pathlib import Path

import pytest
from alembic.config import Config
from qdrant_client import QdrantClient
from sqlalchemy import text

from alembic import command
from marginalia.core.db import create_engine
from marginalia.core.settings import Settings

ALEMBIC_INI = Path(__file__).resolve().parent.parent.parent / "alembic.ini"


@pytest.fixture(scope="session", autouse=True)
def _migrated_schema() -> None:
    """Applies Alembic migrations once per test session, so these tests don't depend on
    a developer or CI step having run `alembic upgrade head` beforehand."""
    command.upgrade(Config(str(ALEMBIC_INI)), "head")


@pytest.fixture(autouse=True)
async def _clean_knowledge_bases() -> None:
    """Keeps each test isolated without needing a shared transaction across the HTTP
    calls a test makes. `CASCADE` also truncates `papers`, which references
    `knowledge_bases`."""
    engine = create_engine(Settings().database_url)
    async with engine.begin() as conn:
        await conn.execute(text("TRUNCATE TABLE knowledge_bases CASCADE"))
    await engine.dispose()


@pytest.fixture(autouse=True)
def _clean_qdrant_collections() -> None:
    """Drops every Qdrant collection a test created — Paper ingestion creates one named
    `kb_{knowledge_base_id}` per Knowledge Base (see `marginalia.rag.collection`)."""
    client = QdrantClient(url=Settings().qdrant_url)
    for collection in client.get_collections().collections:
        client.delete_collection(collection.name)
    client.close()
