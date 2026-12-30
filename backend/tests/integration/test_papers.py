"""Seam 2 (see docs/spec/testing.md): the HTTP API against real Postgres and Qdrant.

Covers user stories 2, 3 and 5 (`docs/spec/user-stories.md`) — upload a PDF with the
copyright confirmation, end to end through parsing, chunking, embedding and upsert into
the Knowledge Base's own Qdrant collection, and being told about a failed upload.
"""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from qdrant_client import QdrantClient

from marginalia.api.app import create_app
from marginalia.core.settings import Settings
from marginalia.rag.collection import collection_name

pytestmark = pytest.mark.integration

FIXTURE_PDF = Path(__file__).resolve().parent.parent / "fixtures" / "sample_paper.pdf"


async def _create_knowledge_base(client: AsyncClient, name: str) -> str:
    response = await client.post("/knowledge-bases", json={"name": name})
    assert response.status_code == 201
    return str(response.json()["id"])


async def test_upload_pdf_is_parsed_chunked_embedded_and_upserted() -> None:
    settings = Settings()
    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client, "Transformers")

        with FIXTURE_PDF.open("rb") as file:
            response = await client.post(
                f"/knowledge-bases/{knowledge_base_id}/papers",
                files={"file": ("sample_paper.pdf", file, "application/pdf")},
                data={"copyright_confirmed": "true"},
            )

        assert response.status_code == 201
        body = response.json()
        assert body["filename"] == "sample_paper.pdf"
        assert body["status"] == "ready"
        assert body["error_message"] is None

        list_response = await client.get(f"/knowledge-bases/{knowledge_base_id}/papers")
        assert list_response.status_code == 200
        papers = list_response.json()
        assert len(papers) == 1
        assert papers[0]["id"] == body["id"]

    qdrant_client = QdrantClient(url=settings.qdrant_url)
    collection = collection_name(knowledge_base_id)  # type: ignore[arg-type]
    assert qdrant_client.collection_exists(collection)
    points, _ = qdrant_client.scroll(collection, limit=100, with_payload=True)
    assert len(points) > 0
    assert all(
        point.payload is not None and point.payload["paper_id"] == body["id"] for point in points
    )
    qdrant_client.close()


async def test_upload_without_copyright_confirmation_is_rejected() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client, "Transformers")

        with FIXTURE_PDF.open("rb") as file:
            response = await client.post(
                f"/knowledge-bases/{knowledge_base_id}/papers",
                files={"file": ("sample_paper.pdf", file, "application/pdf")},
                data={"copyright_confirmed": "false"},
            )

        assert response.status_code == 422

        list_response = await client.get(f"/knowledge-bases/{knowledge_base_id}/papers")
        assert list_response.json() == []


async def test_upload_to_a_missing_knowledge_base_is_404() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    missing_id = "00000000-0000-0000-0000-000000000000"
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        with FIXTURE_PDF.open("rb") as file:
            response = await client.post(
                f"/knowledge-bases/{missing_id}/papers",
                files={"file": ("sample_paper.pdf", file, "application/pdf")},
                data={"copyright_confirmed": "true"},
            )
        assert response.status_code == 404

        list_response = await client.get(f"/knowledge-bases/{missing_id}/papers")
        assert list_response.status_code == 404


async def test_upload_of_an_unparseable_pdf_is_recorded_as_failed() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client, "Transformers")

        response = await client.post(
            f"/knowledge-bases/{knowledge_base_id}/papers",
            files={"file": ("not_a_pdf.pdf", b"this is not a real PDF file", "application/pdf")},
            data={"copyright_confirmed": "true"},
        )

        assert response.status_code == 201
        body = response.json()
        assert body["status"] == "failed"
        assert body["error_message"]
