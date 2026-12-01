"""Spec 003 US4 / FR-008: personal data is masked before it is sent to the AI."""
import pytest

from app.triage.pii import MAX_DESCRIPTION_CHARS, contains_pii, mask_pii, prepare_text


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Mail me at ravi.k@example.com please", "Mail me at [EMAIL] please"),
        ("cc: a.b+tag@mail.co.in, x@y.org", "cc: [EMAIL], [EMAIL]"),
        ("Call +91 98765 43210 after 5", "Call [PHONE] after 5"),
        ("mobile 9876543210.", "mobile [PHONE]."),
        ("office 080-2345-6789", "office [PHONE]"),
        ("US +1 415 555 0123", "US [PHONE]"),
    ],
)
def test_emails_and_phones_are_masked(text, expected):
    assert mask_pii(text) == expected


@pytest.mark.parametrize(
    "text",
    [
        "See ticket #14 and #1234567890",          # ticket numbers
        "Since 2026-12-01 10:30 it fails",          # dates and times
        "Invoice INV-2026001234 was wrong",         # document ids
        "Charged 12,500 rupees twice",              # amounts
        "Error code 50012 on page 3",               # short numbers
    ],
)
def test_ids_dates_and_numbers_are_not_masked(text):
    assert mask_pii(text) == text


def test_prepare_text_masks_both_fields_and_cuts_long_text():
    title, description = prepare_text("  From ravi@example.com ", "x" * (MAX_DESCRIPTION_CHARS + 500))
    assert title == "From [EMAIL]"
    assert len(description) == MAX_DESCRIPTION_CHARS


def test_contains_pii_detects_what_mask_removes():
    raw = "ravi@example.com / +91 98765 43210"
    assert contains_pii(raw)
    assert not contains_pii(mask_pii(raw))
