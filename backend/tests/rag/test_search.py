"""Tests for `marginalia.rag.search` against a real Qdrant (`pytest.mark.integration`,
see `docs/spec/testing.md`'s seam 2 and the `data-testing` skill's "Hybrid search"
section) — retrieval *quality*, not just "it returned something."
"""

from __future__ import annotations

from uuid import uuid4

import pytest
from qdrant_client import QdrantClient, models

from marginalia.rag.chunkers import Chunk
from marginalia.rag.collection import collection_name
from marginalia.rag.embedders import DenseEmbedder, SparseEmbedder
from marginalia.rag.index import (
    DENSE_VECTOR_NAME,
    SPARSE_VECTOR_NAME,
    ensure_collection,
    upsert_chunks,
)
from marginalia.rag.search import hybrid_search

pytestmark = pytest.mark.integration

# A query, and three chunks deliberately constructed so dense and sparse retrieval rank
# them differently *alone* (`data-testing` skill): `_SPARSE_FAVORED` shares the query's
# exact keywords ("gradient descent") but in an unrelated hiking context, so sparse
# (BM25-style) search ranks it first while dense (semantic) search ranks it below the
# paraphrase that shares no keywords at all; `_DENSE_FAVORED` paraphrases the same ML
# concept with no literal keyword overlap, so only dense search favors it; `_DISTRACTOR`
# is unrelated to the query either way and should rank last under every strategy.
_QUERY = "gradient descent optimization algorithm for training neural networks"

_SPARSE_FAVORED = (
    "We took a gradient descent down the mountain trail, carefully descending the "
    "steep gradient of the rocky path as snow began to fall on the hikers."
)
_DENSE_FAVORED = (
    "An iterative optimization method repeatedly adjusts a model's parameters by "
    "following the negative slope of the loss function until it settles near a minimum."
)
_DISTRACTOR = (
    "The chef prepared a delicious pasta dish with fresh basil, garlic and ripe "
    "tomatoes for the dinner party guests."
)


@pytest.fixture
def seeded_collection() -> str:
    """Seeds a throwaway Knowledge Base collection with the three chunks above, and
    drops it again afterward — this test doesn't live under `tests/integration/`, so it
    can't rely on that directory's autouse Qdrant-cleanup fixture."""
    client = QdrantClient(url="http://localhost:6333")
    name = collection_name(uuid4())
    paper_id = uuid4()
    ensure_collection(client, name)
    chunks = [
        Chunk(text=_SPARSE_FAVORED, paper_id=paper_id, heading="Hiking", index=0),
        Chunk(text=_DENSE_FAVORED, paper_id=paper_id, heading="Optimization", index=1),
        Chunk(text=_DISTRACTOR, paper_id=paper_id, heading="Cooking", index=2),
    ]
    upsert_chunks(
        client, name, chunks, dense_embedder=DenseEmbedder(), sparse_embedder=SparseEmbedder()
    )
    try:
        yield name
    finally:
        client.delete_collection(name)
        client.close()


def test_hybrid_search_fuses_rankings_that_differ_from_either_signal_alone(
    seeded_collection: str,
) -> None:
    client = QdrantClient(url="http://localhost:6333")
    dense_embedder = DenseEmbedder()
    sparse_embedder = SparseEmbedder()
    dense_vector = dense_embedder.embed([_QUERY])[0]
    sparse_vector = sparse_embedder.embed([_QUERY])[0]

    dense_only = client.query_points(
        collection_name=seeded_collection,
        query=dense_vector,
        using=DENSE_VECTOR_NAME,
        limit=5,
        with_payload=True,
    )
    dense_scores = _scores_by_heading(dense_only.points)

    sparse_only = client.query_points(
        collection_name=seeded_collection,
        query=models.SparseVector(indices=sparse_vector.indices, values=sparse_vector.values),
        using=SPARSE_VECTOR_NAME,
        limit=5,
        with_payload=True,
    )
    sparse_scores = _scores_by_heading(sparse_only.points)

    # The fixture's premise: dense and sparse really do disagree when run alone, each
    # with a clear, non-tied preference.
    assert dense_scores["Optimization"] > dense_scores["Hiking"]
    assert sparse_scores["Hiking"] > sparse_scores["Optimization"]
    # Sparse search doesn't even surface the distractor (zero keyword overlap).
    assert "Cooking" not in sparse_scores

    hybrid_results = hybrid_search(client, seeded_collection, _QUERY, limit=5)
    hybrid_scores = {chunk.heading: chunk.score for chunk in hybrid_results}

    # RRF fusion treats "best in one signal" and "best in the other" as peers: the
    # dense-favored and the sparse-favored chunk land in a statistical tie (each ranks
    # 1st in one signal and 2nd in the other), both clearly ahead of the distractor —
    # a ranking neither dense-only nor sparse-only alone would produce, since each of
    # those has a clear, non-tied winner instead.
    assert hybrid_scores["Hiking"] == pytest.approx(hybrid_scores["Optimization"])
    assert hybrid_scores["Hiking"] > hybrid_scores["Cooking"]
    assert hybrid_scores["Optimization"] > hybrid_scores["Cooking"]

    client.close()


def _scores_by_heading(points: list[models.ScoredPoint]) -> dict[str, float]:
    return {point.payload["heading"]: point.score for point in points}  # type: ignore[index]


def test_hybrid_search_returns_no_results_for_a_knowledge_base_with_no_papers() -> None:
    client = QdrantClient(url="http://localhost:6333")
    never_ingested = collection_name(uuid4())

    assert hybrid_search(client, never_ingested, "anything") == []

    client.close()
