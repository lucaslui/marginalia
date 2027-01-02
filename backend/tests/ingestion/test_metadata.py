"""Unit tests for `marginalia.ingestion.metadata` (see `docs/spec/testing.md`'s unit-test
carve-out) — the graceful-degradation paths (user story 19: CI must pass with no paid API
key), exercised with an injected fake `ModelClient` instead of a live network/API call.
"""

import pytest

from marginalia.core.settings import get_settings
from marginalia.ingestion.metadata import PaperMetadata, extract_metadata


def test_no_configured_key_degrades_to_empty_metadata(monkeypatch: pytest.MonkeyPatch) -> None:
    # No `client` injected. Explicitly clears `GROQ_API_KEY` (set to "", which always
    # wins over a `.env` file value — an unset env var alone wouldn't, if a developer
    # happens to have a real key in `backend/.env` locally) and the process-wide
    # `@cache`d `Settings`, so this stays hermetic rather than relying on ambient state.
    monkeypatch.setenv("GROQ_API_KEY", "")
    get_settings.cache_clear()
    try:
        result = extract_metadata("Some Paper Title\nJane Doe, John Smith\n2024\n")
    finally:
        get_settings.cache_clear()

    assert result == PaperMetadata()


def test_empty_text_degrades_to_empty_metadata_without_calling_the_client() -> None:
    class _ExplodingClient:
        def generate_structured(self, **_: object) -> PaperMetadata:
            raise AssertionError("should never be called for empty text")

    result = extract_metadata("   \n\n  ", client=_ExplodingClient())  # type: ignore[arg-type]

    assert result == PaperMetadata()


def test_a_client_error_degrades_to_empty_metadata() -> None:
    class _FailingClient:
        def generate_structured(self, **_: object) -> PaperMetadata:
            raise RuntimeError("the API is down")

    result = extract_metadata("Some Paper Title\n", client=_FailingClient())  # type: ignore[arg-type]

    assert result == PaperMetadata()


def test_a_valid_structured_response_is_parsed() -> None:
    class _WorkingClient:
        def generate_structured(self, **_: object) -> PaperMetadata:
            return PaperMetadata(
                title="Attention Is All You Need",
                authors=["Ashish Vaswani"],
                year=2017,
                venue="NeurIPS",
            )

    result = extract_metadata("Attention Is All You Need\n", client=_WorkingClient())  # type: ignore[arg-type]

    assert result == PaperMetadata(
        title="Attention Is All You Need", authors=["Ashish Vaswani"], year=2017, venue="NeurIPS"
    )


def test_a_response_that_fails_to_validate_degrades_to_empty_metadata() -> None:
    class _InvalidResponseClient:
        def generate_structured(self, **_: object) -> PaperMetadata:
            # Mirrors what a real adapter's `schema.model_validate(...)` would raise for
            # a response that doesn't satisfy `PaperMetadata`'s schema.
            raise ValueError("'not-a-year' is not a valid year")

    result = extract_metadata("Some Paper Title\n", client=_InvalidResponseClient())  # type: ignore[arg-type]

    assert result == PaperMetadata()
