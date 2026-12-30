"""Local embedders (see ADR 0006 and `docs/spec/decisions/rag.md`): a dense embedder for
semantic similarity and a sparse embedder for lexical (BM25-style) matching, fused by RRF
at retrieval time (Phase 2). Both run locally via fastembed (ONNX, CPU) — no OpenAI
embedder, no paid API key needed for ingestion.

No port/Protocol here (see the `clean-architecture` skill): there is exactly one
implementation of each per ADR 0006, nothing plausibly needs swapping or faking — the
models are already local, free and fast enough to use directly in tests.
"""

from __future__ import annotations

from dataclasses import dataclass
from functools import cache
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from fastembed import SparseTextEmbedding, TextEmbedding

DENSE_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
DENSE_DIMS = 384
SPARSE_MODEL = "Qdrant/bm25"


@cache
def _dense_model() -> TextEmbedding:
    """One fastembed model load per process — every `DenseEmbedder` instance shares it."""
    from fastembed import TextEmbedding

    return TextEmbedding(DENSE_MODEL)


@cache
def _sparse_model() -> SparseTextEmbedding:
    from fastembed import SparseTextEmbedding

    return SparseTextEmbedding(SPARSE_MODEL)


@dataclass(frozen=True)
class SparseVector:
    """A sparse embedding as plain (index, value) pairs — not Qdrant's own
    `models.SparseVector`. `rag/index.py` is the only place that knows about Qdrant's
    point/vector shapes; this module only knows about embeddings."""

    indices: list[int]
    values: list[float]


class DenseEmbedder:
    """Multilingual MiniLM via fastembed, loaded lazily on first use."""

    dims = DENSE_DIMS

    def embed(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        return [vector.tolist() for vector in _dense_model().embed(texts)]


class SparseEmbedder:
    """BM25 via fastembed, loaded lazily on first use."""

    def embed(self, texts: list[str]) -> list[SparseVector]:
        if not texts:
            return []
        return [_to_sparse_vector(embedding) for embedding in _sparse_model().embed(texts)]


def _to_sparse_vector(embedding: Any) -> SparseVector:
    as_object = embedding.as_object()
    return SparseVector(
        indices=[int(i) for i in as_object["indices"]],
        values=[float(v) for v in as_object["values"]],
    )
