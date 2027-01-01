"""Seam 2 (see docs/spec/testing.md): the HTTP API against real Postgres and Qdrant.

Covers user stories 2, 3, 4, 5 and 6 (`docs/spec/user-stories.md`) — upload a PDF with
the copyright confirmation, end to end through parsing, chunking, embedding and upsert
into the Knowledge Base's own Qdrant collection, being told about a failed upload, the
extracted metadata/Copyright Guardrail fields on the response, and deleting a Paper
(its row and its own Qdrant points) or re-confirming its copyright status.
"""

from datetime import datetime
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from qdrant_client import QdrantClient, models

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
        # Metadata extraction (user story 4) and the Copyright Guardrail (user story 6)
        # both ran — degraded-but-present values are expected here, since no
        # GROQ_API_KEY is configured in this test run (user story 19) and the fixture
        # PDF carries no closed-source signal.
        assert body["title"] is None
        assert body["authors"] == []
        assert body["year"] is None
        assert body["venue"] is None
        assert body["copyright_guardrail_verdict"] == "clear"
        assert body["copyright_guardrail_reason"] is None
        assert body["copyright_confirmed_at"] is not None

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


async def test_delete_paper_removes_it_and_its_qdrant_points() -> None:
    settings = Settings()
    app = create_app(settings)
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client, "Transformers")
        with FIXTURE_PDF.open("rb") as file:
            upload_response = await client.post(
                f"/knowledge-bases/{knowledge_base_id}/papers",
                files={"file": ("sample_paper.pdf", file, "application/pdf")},
                data={"copyright_confirmed": "true"},
            )
        paper_id = upload_response.json()["id"]

        delete_response = await client.delete(
            f"/knowledge-bases/{knowledge_base_id}/papers/{paper_id}"
        )
        assert delete_response.status_code == 204

        list_response = await client.get(f"/knowledge-bases/{knowledge_base_id}/papers")
        assert list_response.json() == []

    qdrant_client = QdrantClient(url=settings.qdrant_url)
    collection = collection_name(knowledge_base_id)  # type: ignore[arg-type]
    points, _ = qdrant_client.scroll(
        collection,
        limit=100,
        with_payload=True,
        scroll_filter=models.Filter(
            must=[models.FieldCondition(key="paper_id", match=models.MatchValue(value=paper_id))]
        ),
    )
    # Not just the DB row: this Paper's own points are gone from the shared collection.
    assert points == []
    qdrant_client.close()


async def test_delete_paper_404_for_a_missing_paper() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    missing_id = "00000000-0000-0000-0000-000000000000"
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client, "Transformers")

        response = await client.delete(f"/knowledge-bases/{knowledge_base_id}/papers/{missing_id}")
        assert response.status_code == 404


async def test_delete_paper_404_when_it_belongs_to_a_different_knowledge_base() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client, "Transformers")
        other_knowledge_base_id = await _create_knowledge_base(client, "Reinforcement Learning")
        with FIXTURE_PDF.open("rb") as file:
            upload_response = await client.post(
                f"/knowledge-bases/{knowledge_base_id}/papers",
                files={"file": ("sample_paper.pdf", file, "application/pdf")},
                data={"copyright_confirmed": "true"},
            )
        paper_id = upload_response.json()["id"]

        response = await client.delete(
            f"/knowledge-bases/{other_knowledge_base_id}/papers/{paper_id}"
        )
        assert response.status_code == 404

        # Untouched, still there under its real Knowledge Base.
        list_response = await client.get(f"/knowledge-bases/{knowledge_base_id}/papers")
        assert len(list_response.json()) == 1


async def test_reconfirm_copyright_records_a_renewed_confirmation() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client, "Transformers")
        with FIXTURE_PDF.open("rb") as file:
            upload_response = await client.post(
                f"/knowledge-bases/{knowledge_base_id}/papers",
                files={"file": ("sample_paper.pdf", file, "application/pdf")},
                data={"copyright_confirmed": "true"},
            )
        body = upload_response.json()
        paper_id = body["id"]
        original_confirmed_at = datetime.fromisoformat(body["copyright_confirmed_at"])

        response = await client.post(
            f"/knowledge-bases/{knowledge_base_id}/papers/{paper_id}/reconfirm-copyright"
        )

        assert response.status_code == 200
        updated = response.json()
        assert updated["id"] == paper_id
        assert datetime.fromisoformat(updated["copyright_confirmed_at"]) > original_confirmed_at


async def test_reconfirm_copyright_404_for_a_missing_paper() -> None:
    app = create_app(Settings())
    transport = ASGITransport(app=app)
    missing_id = "00000000-0000-0000-0000-000000000000"
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        knowledge_base_id = await _create_knowledge_base(client, "Transformers")

        response = await client.post(
            f"/knowledge-bases/{knowledge_base_id}/papers/{missing_id}/reconfirm-copyright"
        )
        assert response.status_code == 404
