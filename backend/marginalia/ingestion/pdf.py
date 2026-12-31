"""PDF text extraction and heading detection via pdfplumber (ADR 0006): a font-size
heuristic — lines whose average character size is meaningfully larger than the
document's body text size count as headings — feeds `rag.chunkers.StructureChunker`.
"""

from __future__ import annotations

import io
import itertools
from statistics import StatisticsError, mode

import pdfplumber

from marginalia.rag.chunkers import ExtractedLine

# A line counts as a heading when its average character size is at least this many
# times the document's body text size.
HEADING_SIZE_RATIO = 1.2


def extract_lines(pdf_bytes: bytes) -> list[ExtractedLine]:
    """Extracts lines of text across every page, in page order, each tagged as a
    heading or body text. A document with no discernible body size (e.g. no extractable
    text at all) tags nothing as a heading, so `StructureChunker` falls back to treating
    the whole document as a single, recursively-chunked section."""
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        pages = [_page_lines(page) for page in pdf.pages]

    body_size = _body_font_size([size for _, char_sizes in pages for size in char_sizes])

    lines: list[ExtractedLine] = []
    for page_lines, _ in pages:
        for text, size in page_lines:
            is_heading = body_size is not None and size >= body_size * HEADING_SIZE_RATIO
            lines.append(ExtractedLine(text=text, is_heading=is_heading))
    return lines


def _page_lines(page: pdfplumber.page.Page) -> tuple[list[tuple[str, float]], list[float]]:
    """One (text, average character size) pair per visual line on the page, grouped by
    each character's rounded vertical position, plus the raw per-character sizes (used
    to compute the document-wide body size)."""
    chars = sorted(page.chars, key=lambda char: (round(char["top"]), char["x0"]))
    lines: list[tuple[str, float]] = []
    char_sizes: list[float] = []
    for _, group in itertools.groupby(chars, key=lambda char: round(char["top"])):
        group_chars = list(group)
        sizes = [char["size"] for char in group_chars]
        char_sizes.extend(sizes)
        text = "".join(char["text"] for char in group_chars).strip()
        if not text:
            continue
        lines.append((text, sum(sizes) / len(sizes)))
    return lines, char_sizes


def _body_font_size(char_sizes: list[float]) -> float | None:
    if not char_sizes:
        return None
    try:
        return mode(round(size, 1) for size in char_sizes)
    except StatisticsError:
        return None


def extract_pdf_metadata(pdf_bytes: bytes) -> dict[str, str]:
    """Raw PDF metadata (Producer/Creator/Subject/Keywords/etc.) as pdfplumber exposes
    it — fed to `ingestion.copyright_guardrail`, since a publisher's PDF-generation
    tooling sometimes shows up there even when the extracted text doesn't mention it.
    A second, separate `pdfplumber.open()` call (cheap, metadata-only) so this stays
    independent of `extract_lines` above."""
    with pdfplumber.open(io.BytesIO(pdf_bytes)) as pdf:
        return {str(key): str(value) for key, value in (pdf.metadata or {}).items()}
