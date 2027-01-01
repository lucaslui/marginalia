"""Qdrant mechanics: collection creation (2 named vectors, dense + sparse, no
multivector — see ADR 0006) and batch upsert. The only module that imports
`qdrant_client` outside of `marginalia.api.app`'s health check.
"""

from __future__ import annotations

import uuid
from uuid import UUID

from qdrant_client import QdrantClient, models

from marginalia.rag.chunkers import Chunk
from marginalia.rag.embedders import DenseEmbedder, SparseEmbedder, SparseVector

DENSE_VECTOR_NAME = "dense"
SPARSE_VECTOR_NAME = "sparse"

BATCH_SIZE = 64

# Fixed namespace for deterministic point ids (`uuid5(paper_id:chunk_index)`), so
# re-ingesting the same Paper upserts the same points in place instead of duplicating.
_POINT_NAMESPACE = uuid.UUID("5f9b1f3a-6b3e-4e9a-9f1a-6c2e9b3a7d1c")


def ensure_collection(client: QdrantClient, name: str) -> None:
    """Creates the collection if it doesn't exist yet; a no-op otherwise, so re-ingesting
    into an existing Knowledge Base never resets it."""
    if client.collection_exists(name):
        return
    client.create_collection(
        collection_name=name,
        vectors_config={
            DENSE_VECTOR_NAME: models.VectorParams(
                size=DenseEmbedder.dims, distance=models.Distance.COSINE
            ),
        },
        sparse_vectors_config={
            SPARSE_VECTOR_NAME: models.SparseVectorParams(modifier=models.Modifier.IDF),
        },
    )


def point_id(paper_id: UUID, index: int) -> str:
    return str(uuid.uuid5(_POINT_NAMESPACE, f"{paper_id}:{index}"))


def upsert_chunks(
    client: QdrantClient,
    collection: str,
    chunks: list[Chunk],
    *,
    dense_embedder: DenseEmbedder,
    sparse_embedder: SparseEmbedder,
) -> int:
    """Embeds and upserts `chunks` in batches, returning the number of points written."""
    total = 0
    for start in range(0, len(chunks), BATCH_SIZE):
        batch = chunks[start : start + BATCH_SIZE]
        texts = [chunk.text for chunk in batch]
        dense_vectors = dense_embedder.embed(texts)
        sparse_vectors = sparse_embedder.embed(texts)
        points = [
            models.PointStruct(
                id=point_id(chunk.paper_id, chunk.index),
                vector={
                    DENSE_VECTOR_NAME: dense_vector,
                    SPARSE_VECTOR_NAME: _to_qdrant_sparse_vector(sparse_vector),
                },
                payload={
                    "paper_id": str(chunk.paper_id),
                    "heading": chunk.heading,
                    "index": chunk.index,
                    "text": chunk.text,
                },
            )
            for chunk, dense_vector, sparse_vector in zip(
                batch, dense_vectors, sparse_vectors, strict=True
            )
        ]
        client.upsert(collection, points, wait=True)
        total += len(points)
    return total


def _to_qdrant_sparse_vector(vector: SparseVector) -> models.SparseVector:
    return models.SparseVector(indices=vector.indices, values=vector.values)


def delete_paper_chunks(client: QdrantClient, collection: str, paper_id: UUID) -> None:
    """Deletes just one Paper's points from the Knowledge Base's shared collection via a
    payload filter on `paper_id` — unlike deleting a whole Knowledge Base (a separate,
    already-flagged gap: it doesn't clean up Qdrant at all), deleting one Paper must not
    drop its sibling Papers' points. A no-op if the collection doesn't exist (e.g. a
    Paper whose ingestion failed before any chunk was ever upserted)."""
    if not client.collection_exists(collection):
        return
    client.delete(
        collection,
        points_selector=models.FilterSelector(
            filter=models.Filter(
                must=[
                    models.FieldCondition(
                        key="paper_id", match=models.MatchValue(value=str(paper_id))
                    )
                ]
            )
        ),
        wait=True,
    )
