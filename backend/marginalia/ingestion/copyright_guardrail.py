"""The Copyright Guardrail (`docs/GLOSSARY.md`, ADR 0003,
`docs/spec/decisions/ingestion-and-copyright.md`): a deterministic, best-effort heuristic
run at ingestion time, never a model call and never a legal determination. It looks for
closed-source signals (a publisher name, a DRM/copyright notice) in the extracted text
and the PDF's own metadata, and for open-access counter-signals that would explain them
away. A closed-source signal with no counter-signal asks the Researcher to re-confirm;
it never blocks ingestion silently.
"""

from __future__ import annotations

from dataclasses import dataclass

from marginalia.ingestion.models import CopyrightGuardrailVerdict

# Keyword lists are intentionally small — a best-effort heuristic, not a legal
# determination (ADR 0003). Matching is case-insensitive.
_CLOSED_SOURCE_PUBLISHERS = (
    "elsevier",
    "springer",
    "wiley",
    "ieee",
    "acm",
    "taylor & francis",
    "sage publications",
)
_CLOSED_SOURCE_PHRASES = (
    "all rights reserved",
    "subscription required",
    "do not distribute",
    "unauthorized reproduction",
    "unauthorized distribution",
)
_OPEN_ACCESS_SIGNALS = (
    "creative commons",
    "cc by",
    "open access",
    "arxiv",
)


@dataclass(frozen=True)
class CopyrightGuardrailResult:
    verdict: CopyrightGuardrailVerdict
    reason: str | None


def check_copyright(*, text: str, pdf_metadata: dict[str, str]) -> CopyrightGuardrailResult:
    """`text` is the Paper's extracted text (or a representative slice of it, e.g. the
    first page); `pdf_metadata` is `ingestion.pdf.extract_pdf_metadata`'s raw dict."""
    haystack = "\n".join([text, *pdf_metadata.values()]).lower()

    if any(signal in haystack for signal in _OPEN_ACCESS_SIGNALS):
        return CopyrightGuardrailResult(verdict=CopyrightGuardrailVerdict.CLEAR, reason=None)

    for publisher in _CLOSED_SOURCE_PUBLISHERS:
        if publisher in haystack:
            return CopyrightGuardrailResult(
                verdict=CopyrightGuardrailVerdict.NEEDS_RECONFIRMATION,
                reason=(
                    f"Found publisher copyright notice ({publisher.title()!r}) with no "
                    "open-access indicator"
                ),
            )

    for phrase in _CLOSED_SOURCE_PHRASES:
        if phrase in haystack:
            return CopyrightGuardrailResult(
                verdict=CopyrightGuardrailVerdict.NEEDS_RECONFIRMATION,
                reason=(f"Found copyright notice ({phrase!r}) with no open-access indicator"),
            )

    return CopyrightGuardrailResult(verdict=CopyrightGuardrailVerdict.CLEAR, reason=None)
