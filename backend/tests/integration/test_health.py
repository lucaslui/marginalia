"""Seam 2 (see docs/spec/testing.md): the HTTP API against real Postgres and Qdrant.

Needs `docker compose up -d postgres qdrant` (or the equivalent CI services) with
`DATABASE_URL`/`QDRANT_URL` pointing at them — that's what proves Phase 0's stack is
actually wired together, not just that the process starts.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from marginalia.api.app import create_app
from marginalia.core.settings import Settings

pytestmark = pytest.mark.integration


async def test_health_reports_postgres_and_qdrant_ok() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "postgres": True, "qdrant": True}
