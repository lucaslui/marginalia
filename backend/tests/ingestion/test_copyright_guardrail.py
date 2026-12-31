"""Unit tests for `marginalia.ingestion.copyright_guardrail` (see `docs/spec/testing.md`'s
unit-test carve-out) — deterministic, model-free logic, no fake needed.
"""

from marginalia.ingestion.copyright_guardrail import check_copyright
from marginalia.ingestion.models import CopyrightGuardrailVerdict


def test_clean_open_access_text_is_clear() -> None:
    text = (
        "Attention Is All You Need\n"
        "This work is licensed under a Creative Commons Attribution 4.0 license.\n"
        "Available on arXiv.\n"
    )
    result = check_copyright(text=text, pdf_metadata={})

    assert result.verdict == CopyrightGuardrailVerdict.CLEAR
    assert result.reason is None


def test_text_with_no_signals_at_all_is_clear() -> None:
    text = "A Study of Transformer Architectures\nSome body text about attention.\n"
    result = check_copyright(text=text, pdf_metadata={})

    assert result.verdict == CopyrightGuardrailVerdict.CLEAR
    assert result.reason is None


def test_publisher_notice_with_no_open_access_signal_needs_reconfirmation() -> None:
    text = "Journal of Important Results\n(c) 2024 Elsevier B.V. All rights reserved.\n"
    result = check_copyright(text=text, pdf_metadata={})

    assert result.verdict == CopyrightGuardrailVerdict.NEEDS_RECONFIRMATION
    assert result.reason is not None
    assert "elsevier" in result.reason.lower()


def test_drm_phrase_with_no_open_access_signal_needs_reconfirmation() -> None:
    text = "Subscription required. Do not distribute without permission."
    result = check_copyright(text=text, pdf_metadata={})

    assert result.verdict == CopyrightGuardrailVerdict.NEEDS_RECONFIRMATION
    assert result.reason is not None


def test_publisher_signal_in_pdf_metadata_is_detected() -> None:
    result = check_copyright(
        text="A perfectly ordinary paper with no notice in the body text.",
        pdf_metadata={"Producer": "Springer PDF Generator 3.0"},
    )

    assert result.verdict == CopyrightGuardrailVerdict.NEEDS_RECONFIRMATION


def test_open_access_counter_signal_clears_a_publisher_match() -> None:
    # A publisher name alone is not damning if an open-access counter-signal is present
    # too (e.g. an open-access edition of an IEEE paper, posted by the author on arXiv).
    text = "Published in IEEE Transactions. This is an open access article."
    result = check_copyright(text=text, pdf_metadata={})

    assert result.verdict == CopyrightGuardrailVerdict.CLEAR
    assert result.reason is None
