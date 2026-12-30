"""Chunking by document structure where available, falling back to recursive chunking
(see `docs/spec/decisions/rag.md`). Every `Chunk` carries enough payload for citation
later: Paper id, a section/heading label if one was detected, and a sequential index.

No vendor import here — this module only knows about plain text and the `ExtractedLine`s
`marginalia.ingestion.pdf` produces; `rag/index.py` is the only place that talks to
Qdrant.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from uuid import UUID


@dataclass(frozen=True)
class Chunk:
    text: str
    paper_id: UUID
    heading: str | None
    index: int


@dataclass(frozen=True)
class ExtractedLine:
    """One line of extracted PDF text, tagged by `ingestion/pdf.py`'s font-size
    heuristic. Defined here (not in `ingestion`) since it's the input shape this module's
    chunkers are written against — `ingestion` depends on `rag`, not the other way."""

    text: str
    is_heading: bool


@dataclass(frozen=True)
class _Section:
    heading: str | None
    text: str


def _group_into_sections(lines: Sequence[ExtractedLine]) -> list[_Section]:
    """A new section starts at every heading line, with the heading text folded into the
    section's own body. No heading anywhere in the document collapses to a single
    `heading=None` section covering the whole text — this is what makes the structure
    fallback below fall out of the data rather than needing its own branch."""
    sections: list[_Section] = []
    current_heading: str | None = None
    current_lines: list[str] = []
    for line in lines:
        if line.is_heading:
            if current_lines:
                sections.append(_Section(heading=current_heading, text="\n".join(current_lines)))
            current_heading = line.text
            current_lines = [line.text]
        else:
            current_lines.append(line.text)
    if current_lines:
        sections.append(_Section(heading=current_heading, text="\n".join(current_lines)))
    return sections or [_Section(heading=None, text="")]


class RecursiveChunker:
    """Splits on the coarsest separator present, recursing to finer ones for any piece
    still over `size`, then joins neighboring pieces back up to `size`, carrying `overlap`
    characters of trailing context into the next chunk."""

    SEPARATORS = ("\n\n", "\n", ". ", " ")

    def __init__(self, size: int = 800, overlap: int = 100) -> None:
        if overlap >= size:
            raise ValueError("overlap must be smaller than size")
        self.size = size
        self.overlap = overlap

    def split(self, text: str) -> list[str]:
        if len(text) <= self.size:
            return [text]
        pieces = self._break(text, list(self.SEPARATORS))
        return self._join(pieces)

    def _break(self, text: str, separators: list[str]) -> list[str]:
        """Pieces that preserve the separator and never exceed `size`."""
        for position, separator in enumerate(separators):
            if separator in text:
                parts = text.split(separator)
                pieces = [p + separator for p in parts[:-1]] + [parts[-1]]
                remaining = separators[position + 1 :]
                result: list[str] = []
                for piece in pieces:
                    if len(piece) <= self.size:
                        result.append(piece)
                    else:
                        result.extend(self._break(piece, remaining))
                return [p for p in result if p]
        return [text[i : i + self.size] for i in range(0, len(text), self.size)]

    def _join(self, pieces: list[str]) -> list[str]:
        chunks: list[str] = []
        current: list[str] = []
        for piece in pieces:
            if current and len("".join(current)) + len(piece) > self.size:
                chunks.append("".join(current))
                current = self._tail(current)
                if len("".join(current)) + len(piece) > self.size:
                    current = []
            current.append(piece)
        if current:
            chunks.append("".join(current))
        return chunks

    def _tail(self, pieces: list[str]) -> list[str]:
        """The last pieces that fit within `overlap`, carried into the next chunk."""
        tail: list[str] = []
        total = 0
        for piece in reversed(pieces):
            if total + len(piece) > self.overlap:
                break
            tail.insert(0, piece)
            total += len(piece)
        return tail


class StructureChunker:
    """One or more chunks per detected heading section, recursing into
    `RecursiveChunker` for any section still over size — including the single
    `heading=None` section a document with no detected headings collapses to, which is
    what makes this the "structure-based, falling back to recursive" chunker in one
    class rather than two chunkers picked between."""

    def __init__(self, recursive: RecursiveChunker | None = None) -> None:
        self._recursive = recursive or RecursiveChunker()

    def chunk(self, lines: Sequence[ExtractedLine], *, paper_id: UUID) -> list[Chunk]:
        chunks: list[Chunk] = []
        index = 0
        for section in _group_into_sections(lines):
            pieces = (
                [section.text]
                if len(section.text) <= self._recursive.size
                else self._recursive.split(section.text)
            )
            for piece in pieces:
                stripped = piece.strip()
                if not stripped:
                    continue
                chunks.append(
                    Chunk(text=stripped, paper_id=paper_id, heading=section.heading, index=index)
                )
                index += 1
        return chunks
