"""Hybrid retrieval (`docs/spec/decisions/rag.md`): dense (semantic) + sparse (BM25)
search over one Knowledge Base's Qdrant collection, fused by Reciprocal Rank Fusion.
Qdrant's Query API computes the fusion server-side (`models.FusionQuery`) — no ranking
code lives on this side.

`graph`'s `retrieve_context` node depends on the `Retriever` port below, not on
`QdrantClient` directly (`clean-architecture` skill), so seam-1 graph tests
(`docs/spec/testing.md`) can fake retrieval without a live Qdrant. `make_retriever` is
the adapter: it closes over a real `QdrantClient` for production wiring.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from qdrant_client import QdrantClient, models

from marginalia.rag.collection import collection_name
from marginalia.rag.embedders import DenseEmbedder, SparseEmbedder
from marginalia.rag.index import DENSE_VECTOR_NAME, SPARSE_VECTOR_NAME

DEFAULT_LIMIT = 8

# Each prefetch branch over-fetches relative to the final `limit` so RRF has enough
# candidates from both the dense and sparse side to fuse meaningfully.
_PREFETCH_MULTIPLIER = 4


@dataclass(frozen=True)
class RetrievedChunk:
    """One retrieved chunk, carrying enough to both ground an answer and cite it back
    (`rag.chunkers.Chunk`'s payload, read back out of Qdrant)."""

    paper_id: UUID
    heading: str | None
    text: str
    score: float


class Retriever(Protocol):
    def __call__(
        self, query: str, *, knowledge_base_id: UUID, limit: int = DEFAULT_LIMIT
    ) -> list[RetrievedChunk]: ...


def hybrid_search(
    client: QdrantClient,
    collection: str,
    query: str,
    *,
    limit: int = DEFAULT_LIMIT,
    dense_embedder: DenseEmbedder | None = None,
    sparse_embedder: SparseEmbedder | None = None,
) -> list[RetrievedChunk]:
    """A no-op (empty result) for a Knowledge Base with no ingested Papers yet — its
    collection doesn't exist until the first successful ingestion, the same convention
    `rag.index.delete_paper_chunks` already uses."""
    if not client.collection_exists(collection):
        return []

    dense_embedder = dense_embedder or DenseEmbedder()
    sparse_embedder = sparse_embedder or SparseEmbedder()
    dense_vector = dense_embedder.embed([query])[0]
    sparse_vector = sparse_embedder.embed([query])[0]

    response = client.query_points(
        collection_name=collection,
        prefetch=[
            models.Prefetch(
                query=dense_vector, using=DENSE_VECTOR_NAME, limit=limit * _PREFETCH_MULTIPLIER
            ),
            models.Prefetch(
                query=models.SparseVector(
                    indices=sparse_vector.indices, values=sparse_vector.values
                ),
                using=SPARSE_VECTOR_NAME,
                limit=limit * _PREFETCH_MULTIPLIER,
            ),
        ],
        query=models.FusionQuery(fusion=models.Fusion.RRF),
        limit=limit,
        with_payload=True,
    )
    return [_to_retrieved_chunk(point) for point in response.points]


def _to_retrieved_chunk(point: models.ScoredPoint) -> RetrievedChunk:
    # `with_payload=True` above guarantees a payload on every point `query_points`
    # returns — every point `rag.index.upsert_chunks` writes carries one too.
    assert point.payload is not None
    return RetrievedChunk(
        paper_id=UUID(point.payload["paper_id"]),
        heading=point.payload.get("heading"),
        text=point.payload["text"],
        score=point.score,
    )


def make_retriever(client: QdrantClient) -> Retriever:
    """Adapter wiring: resolves `knowledge_base_id` to its collection name
    (`rag.collection`) so callers (the `graph` module) never import `qdrant_client` or
    know about collection-naming themselves."""

    def retrieve(
        query: str, *, knowledge_base_id: UUID, limit: int = DEFAULT_LIMIT
    ) -> list[RetrievedChunk]:
        return hybrid_search(client, collection_name(knowledge_base_id), query, limit=limit)

    return retrieve
