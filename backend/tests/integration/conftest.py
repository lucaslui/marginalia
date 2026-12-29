"""Shared fixtures for seam 2 (see `docs/spec/testing.md`): the HTTP API against real
Postgres and Qdrant.
"""

import pytest

from marginalia.core.db import connect
from marginalia.core.migrations import migrate
from marginalia.core.settings import Settings


@pytest.fixture(scope="session", autouse=True)
def _migrated_schema() -> None:
    """Applies `backend/migrations/*.sql` once per test session, so these tests don't
    depend on a developer or CI step having run `marginalia migrate` beforehand."""
    migrate(Settings().database_url)


@pytest.fixture(autouse=True)
def _clean_knowledge_bases() -> None:
    """Keeps each test isolated without needing a shared transaction across the
    HTTP calls a test makes."""
    with connect(Settings().database_url) as conn:
        conn.execute("TRUNCATE TABLE knowledge_bases CASCADE")
