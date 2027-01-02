"""Paper metadata extraction (user story 4): a Worker-role model call (ADR 0002,
`docs/spec/decisions/models.md`) over the first page or so of a Paper's extracted text,
asking for title/authors/year/venue as structured output, through the swappable model
factory (`marginalia.core.models`) — Phase 1's version of this module called the `groq`
SDK directly, since the factory didn't exist yet; Phase 2 introduced it once the
Decision Engine/router/guardrails needed all three roles and a real swap point (see the
PR description for that narrowing).

Best-effort by design: no configured key, a failed call, or a response that doesn't
validate all return an empty `PaperMetadata()` rather than raising — this must never fail
ingestion (see `ingestion.papers.ingest_pdf`).
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from marginalia.core.models import ModelClient, worker
from marginalia.core.settings import get_settings

# Title/authors/year/venue are almost always on page 1 — no need to send the whole
# extracted document to the model.
MAX_LINES = 40

_SYSTEM_PROMPT = (
    "You extract bibliographic metadata from the first page of a research paper. "
    "Given the extracted text, return the paper's title, authors, publication year and "
    "venue (journal/conference name). Leave a field null/empty if you cannot determine "
    "it confidently — never guess."
)


class PaperMetadata(BaseModel):
    """All fields optional/defaulted so a partial or failed extraction degrades
    gracefully (user story 4) — this is never allowed to fail ingestion."""

    title: str | None = None
    authors: list[str] = Field(default_factory=list)
    year: int | None = None
    venue: str | None = None


def extract_metadata(text: str, *, client: ModelClient | None = None) -> PaperMetadata:
    settings = get_settings()
    if client is None:
        if not settings.groq_api_key:
            return PaperMetadata()
        client = worker()

    excerpt = "\n".join(text.splitlines()[:MAX_LINES])
    if not excerpt.strip():
        return PaperMetadata()

    try:
        return client.generate_structured(system=_SYSTEM_PROMPT, user=excerpt, schema=PaperMetadata)
    except Exception:  # noqa: BLE001 - best-effort: any failure degrades to an empty result
        return PaperMetadata()
