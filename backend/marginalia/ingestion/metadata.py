"""Paper metadata extraction (user story 4): a Worker-role model call (ADR 0002,
`docs/spec/decisions/models.md`) over the first page or so of a Paper's extracted text,
asking for title/authors/year/venue as structured output.

This calls the `groq` SDK directly rather than going through a model factory — the full
three-role swappable factory `models.md` describes is Phase 2 scope (it's needed once the
Decision Engine/router/guardrails need all three roles); building it now for this one
call would be scope creep. See the PR description for this narrowing.

Best-effort by design: no configured key, a failed call, or a response that doesn't
validate all return an empty `PaperMetadata()` rather than raising — this must never fail
ingestion (see `ingestion.papers.ingest_pdf`).
"""

from __future__ import annotations

import json
from typing import TYPE_CHECKING

from pydantic import BaseModel, Field

from marginalia.core.settings import get_settings

if TYPE_CHECKING:
    from groq import Groq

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


def extract_metadata(text: str, *, client: Groq | None = None) -> PaperMetadata:
    settings = get_settings()
    if client is None:
        if not settings.groq_api_key:
            return PaperMetadata()
        from groq import Groq as _Groq

        client = _Groq(api_key=settings.groq_api_key)

    excerpt = "\n".join(text.splitlines()[:MAX_LINES])
    if not excerpt.strip():
        return PaperMetadata()

    try:
        response = client.chat.completions.create(
            model=settings.groq_worker_model,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {"role": "user", "content": excerpt},
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "paper_metadata",
                    "schema": PaperMetadata.model_json_schema(),
                },
            },
        )
        content = response.choices[0].message.content
        if content is None:
            return PaperMetadata()
        return PaperMetadata.model_validate(json.loads(content))
    except Exception:  # noqa: BLE001 - best-effort: any failure degrades to an empty result
        return PaperMetadata()
