"""Mask personal data before any text leaves the server (spec 003 FR-008, research R5)."""
import re

MAX_DESCRIPTION_CHARS = 4000

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
# 10–15 digits, optionally with a leading "+" and single spaces/dashes between digits.
# Not preceded/followed by word characters or ID/date/time punctuation, so "#14", "INV-2026001234",
# "2026-12-01" and "10:30" stay as they are.
PHONE_RE = re.compile(r"(?<![\w#/:.\-+])\+?(?:\d[ \-]?){9,14}\d(?![\w/:\-]|\.\d)")


def _phone(match: re.Match) -> str:
    digits = sum(ch.isdigit() for ch in match.group())
    return "[PHONE]" if 10 <= digits <= 15 else match.group()


def mask_pii(text: str) -> str:
    text = EMAIL_RE.sub("[EMAIL]", text)
    return PHONE_RE.sub(_phone, text)


def prepare_text(title: str, description: str) -> tuple[str, str]:
    """Masked title + masked description cut to MAX_DESCRIPTION_CHARS."""
    return mask_pii(title.strip()), mask_pii(description.strip()[:MAX_DESCRIPTION_CHARS])


def contains_pii(text: str) -> bool:
    """Used by the evaluation to prove nothing slipped through (SC-005)."""
    return bool(EMAIL_RE.search(text)) or any(
        10 <= sum(ch.isdigit() for ch in m.group()) <= 15 for m in PHONE_RE.finditer(text)
    )
