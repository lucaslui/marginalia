"""Seam 2 (see docs/spec/testing.md): the HTTP API against real Postgres.

Covers user stories 1 and 6 (`docs/spec/user-stories.md`) — create/list/get/delete a
Knowledge Base, with a 404 on an id that doesn't exist.
"""

import pytest
from httpx import ASGITransport, AsyncClient

from marginalia.api.app import create_app
from marginalia.core.settings import Settings

pytestmark = pytest.mark.integration


async def test_create_list_get_and_delete_knowledge_base() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_response = await client.post("/knowledge-bases", json={"name": "Transformers"})
        assert create_response.status_code == 201
        created = create_response.json()
        assert created["name"] == "Transformers"
        assert "id" in created
        assert "created_at" in created

        list_response = await client.get("/knowledge-bases")
        assert list_response.status_code == 200
        assert [kb["id"] for kb in list_response.json()] == [created["id"]]

        get_response = await client.get(f"/knowledge-bases/{created['id']}")
        assert get_response.status_code == 200
        assert get_response.json() == created

        delete_response = await client.delete(f"/knowledge-bases/{created['id']}")
        assert delete_response.status_code == 204

        missing_response = await client.get(f"/knowledge-bases/{created['id']}")
        assert missing_response.status_code == 404


async def test_get_and_delete_404_on_missing_knowledge_base() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    missing_id = "00000000-0000-0000-0000-000000000000"
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        get_response = await client.get(f"/knowledge-bases/{missing_id}")
        assert get_response.status_code == 404

        delete_response = await client.delete(f"/knowledge-bases/{missing_id}")
        assert delete_response.status_code == 404


async def test_create_rejects_blank_name() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.post("/knowledge-bases", json={"name": ""})
        assert response.status_code == 422
