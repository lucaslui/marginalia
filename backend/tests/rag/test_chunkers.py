"""Unit tests for `marginalia.rag.chunkers` (see `docs/spec/testing.md`'s unit-test
carve-out and the `data-testing` skill) — isolated logic, no Postgres/Qdrant needed.
"""

from uuid import uuid4

from marginalia.rag.chunkers import ExtractedLine, RecursiveChunker, StructureChunker


class TestRecursiveChunker:
    def test_returns_the_whole_text_as_one_chunk_when_under_size(self) -> None:
        chunker = RecursiveChunker(size=100, overlap=10)
        assert chunker.split("short text") == ["short text"]

    def test_splits_on_the_coarsest_separator_present(self) -> None:
        # Two paragraphs, each comfortably under `size` on their own, but their sum
        # over it — the paragraph separator ("\n\n") splits them apart rather than
        # falling through to word-level splitting.
        first = "a" * 40
        second = "b" * 40
        chunker = RecursiveChunker(size=50, overlap=5)
        chunks = chunker.split(f"{first}\n\n{second}")
        assert len(chunks) == 2
        assert chunks[0].startswith(first)
        assert chunks[1].startswith(second)

    def test_recurses_to_a_finer_separator_when_a_piece_is_still_too_big(self) -> None:
        # One paragraph with no "\n\n"/"\n" at all, longer than `size` — must fall
        # through to sentence, then word splitting to produce pieces that fit.
        text = ". ".join(f"sentence number {i}" for i in range(20))
        chunker = RecursiveChunker(size=60, overlap=10)
        chunks = chunker.split(text)
        assert len(chunks) > 1
        assert all(len(chunk) <= 60 + 10 for chunk in chunks)  # overlap can push slightly over
        assert "".join(chunks).replace(" ", "") != ""

    def test_consecutive_chunks_share_overlap(self) -> None:
        text = " ".join(f"word{i}" for i in range(50))
        chunker = RecursiveChunker(size=40, overlap=15)
        chunks = chunker.split(text)
        assert len(chunks) > 1
        # The tail of one chunk reappears at the head of the next.
        for first, second in zip(chunks, chunks[1:], strict=False):
            tail_word = first.strip().split(" ")[-1]
            assert tail_word in second

    def test_rejects_overlap_not_smaller_than_size(self) -> None:
        import pytest

        with pytest.raises(ValueError, match="overlap"):
            RecursiveChunker(size=100, overlap=100)


class TestStructureChunker:
    def test_splits_by_detected_heading(self) -> None:
        lines = [
            ExtractedLine(text="1. Introduction", is_heading=True),
            ExtractedLine(text="Body text for the introduction.", is_heading=False),
            ExtractedLine(text="2. Method", is_heading=True),
            ExtractedLine(text="Body text for the method.", is_heading=False),
        ]
        paper_id = uuid4()
        chunks = StructureChunker().chunk(lines, paper_id=paper_id)

        headings = [chunk.heading for chunk in chunks]
        assert headings == ["1. Introduction", "2. Method"]
        assert all(chunk.paper_id == paper_id for chunk in chunks)
        assert [chunk.index for chunk in chunks] == list(range(len(chunks)))
        assert "introduction" in chunks[0].text.lower()
        assert "method" in chunks[1].text.lower()

    def test_falls_back_to_recursive_chunking_when_no_heading_detected(self) -> None:
        # No line is tagged as a heading anywhere in the document.
        body = " ".join(f"word{i}" for i in range(200))
        lines = [ExtractedLine(text=line, is_heading=False) for line in body.split(". ")]
        paper_id = uuid4()
        chunks = StructureChunker(recursive=RecursiveChunker(size=80, overlap=10)).chunk(
            lines, paper_id=paper_id
        )

        assert len(chunks) > 1
        assert all(chunk.heading is None for chunk in chunks)
        assert [chunk.index for chunk in chunks] == list(range(len(chunks)))

    def test_a_section_longer_than_size_is_split_further_while_keeping_its_heading(self) -> None:
        long_body = " ".join(f"word{i}" for i in range(100))
        lines = [
            ExtractedLine(text="1. Introduction", is_heading=True),
            ExtractedLine(text=long_body, is_heading=False),
        ]
        chunker = StructureChunker(recursive=RecursiveChunker(size=50, overlap=5))
        chunks = chunker.chunk(lines, paper_id=uuid4())

        assert len(chunks) > 1
        assert all(chunk.heading == "1. Introduction" for chunk in chunks)

    def test_empty_document_yields_no_chunks(self) -> None:
        assert StructureChunker().chunk([], paper_id=uuid4()) == []
