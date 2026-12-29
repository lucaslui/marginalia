"""Unit tests for `marginalia.rag.embedders` — shapes and dims, not retrieval quality
(see `docs/spec/testing.md`'s unit-test carve-out). Both models run locally via
fastembed, no API key or Qdrant needed; the first run in a fresh environment downloads
the model files once.
"""

from marginalia.rag.embedders import DenseEmbedder, SparseEmbedder


class TestDenseEmbedder:
    def test_embeds_each_text_to_a_vector_of_the_declared_dims(self) -> None:
        embedder = DenseEmbedder()
        vectors = embedder.embed(["hello world", "a second, different sentence"])
        assert len(vectors) == 2
        assert all(len(vector) == DenseEmbedder.dims for vector in vectors)
        assert all(isinstance(value, float) for vector in vectors for value in vector)

    def test_empty_input_returns_empty_output(self) -> None:
        assert DenseEmbedder().embed([]) == []


class TestSparseEmbedder:
    def test_embeds_each_text_to_index_value_pairs(self) -> None:
        embedder = SparseEmbedder()
        vectors = embedder.embed(["hello world", "a second, different sentence"])
        assert len(vectors) == 2
        for vector in vectors:
            assert len(vector.indices) == len(vector.values)
            assert len(vector.indices) > 0
            assert all(isinstance(i, int) for i in vector.indices)
            assert all(isinstance(v, float) for v in vector.values)

    def test_empty_input_returns_empty_output(self) -> None:
        assert SparseEmbedder().embed([]) == []
