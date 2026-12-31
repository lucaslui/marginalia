"""Unit tests for `marginalia.ingestion.metadata` (see `docs/spec/testing.md`'s unit-test
carve-out) — the graceful-degradation paths (user story 19: CI must pass with no paid API
key), exercised with an injected fake client instead of a live network/API call.
"""

from marginalia.ingestion.metadata import PaperMetadata, extract_metadata


def test_no_configured_key_degrades_to_empty_metadata() -> None:
    # No `client` injected and no `GROQ_API_KEY` set in this process's environment.
    result = extract_metadata("Some Paper Title\nJane Doe, John Smith\n2024\n")

    assert result == PaperMetadata()


def test_empty_text_degrades_to_empty_metadata_without_calling_the_client() -> None:
    class _ExplodingClient:
        class chat:  # noqa: N801 - mirrors the groq SDK's attribute access shape
            class completions:
                @staticmethod
                def create(**_: object) -> object:
                    raise AssertionError("should never be called for empty text")

    result = extract_metadata("   \n\n  ", client=_ExplodingClient())  # type: ignore[arg-type]

    assert result == PaperMetadata()


def test_a_client_error_degrades_to_empty_metadata() -> None:
    class _FailingClient:
        class chat:  # noqa: N801
            class completions:
                @staticmethod
                def create(**_: object) -> object:
                    raise RuntimeError("the API is down")

    result = extract_metadata("Some Paper Title\n", client=_FailingClient())  # type: ignore[arg-type]

    assert result == PaperMetadata()


def test_a_valid_structured_response_is_parsed() -> None:
    class _Message:
        content = (
            '{"title": "Attention Is All You Need", "authors": ["Ashish Vaswani"], '
            '"year": 2017, "venue": "NeurIPS"}'
        )

    class _Choice:
        message = _Message()

    class _Response:
        choices = [_Choice()]

    class _WorkingClient:
        class chat:  # noqa: N801
            class completions:
                @staticmethod
                def create(**_: object) -> _Response:
                    return _Response()

    result = extract_metadata("Attention Is All You Need\n", client=_WorkingClient())  # type: ignore[arg-type]

    assert result == PaperMetadata(
        title="Attention Is All You Need", authors=["Ashish Vaswani"], year=2017, venue="NeurIPS"
    )


def test_a_response_that_fails_to_validate_degrades_to_empty_metadata() -> None:
    class _Message:
        content = '{"year": "not-a-year"}'

    class _Choice:
        message = _Message()

    class _Response:
        choices = [_Choice()]

    class _InvalidResponseClient:
        class chat:  # noqa: N801
            class completions:
                @staticmethod
                def create(**_: object) -> _Response:
                    return _Response()

    result = extract_metadata("Some Paper Title\n", client=_InvalidResponseClient())  # type: ignore[arg-type]

    assert result == PaperMetadata()
