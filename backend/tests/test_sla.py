"""T004 – unit tests for the SLA rules (spec US1 scenarios 1–8, FR-001/002/003/005, SC-001).

Calendar used: Mon 2026-11-23 … Sun 2026-11-29, Mon 2026-11-30. All example times are IST
(the desk time zone); the functions take and return naive UTC like the database.
"""
from datetime import datetime, timedelta, timezone

import pytest

from app.sla import compute_due_at, end_of_ist_day, is_overdue

IST = timezone(timedelta(hours=5, minutes=30))


def ist(day: int, hour: int = 0, minute: int = 0, month: int = 11) -> datetime:
    """IST wall-clock time in Nov/Dec 2026 → naive UTC (how the DB stores it)."""
    local = datetime(2026, month, day, hour, minute, tzinfo=IST)
    return local.astimezone(timezone.utc).replace(tzinfo=None)


@pytest.mark.parametrize(
    "created, priority, expected, case",
    [
        (ist(25, 10), "HIGH", ist(26, 10), "Wed 10:00 HIGH -> Thu 10:00 (US1-1)"),
        (ist(27, 10), "HIGH", ist(30, 10), "Fri 10:00 HIGH -> Mon 10:00, weekend skipped (US1-2)"),
        (ist(26, 15), "MEDIUM", ist(1, 15, month=12), "Thu 15:00 MEDIUM -> Tue 15:00 (US1-3)"),
        (ist(23, 9), "LOW", ist(30, 9), "Mon 09:00 LOW -> next Mon 09:00 (US1-4)"),
        (ist(28, 14), "HIGH", ist(1, 0, month=12), "Sat 14:00 HIGH -> clock starts Mon 00:00 -> Tue 00:00 (US1-5)"),
        (ist(29, 23, 30), "MEDIUM", ist(3, 0, month=12), "Sun 23:30 MEDIUM -> Mon 00:00 start -> Thu 00:00"),
        (ist(27, 23, 59), "LOW", ist(4, 23, 59, month=12), "Fri 23:59 LOW -> next Fri 23:59"),
    ],
)
def test_compute_due_at(created, priority, expected, case):
    assert compute_due_at(created, priority) == expected, case


def test_due_date_never_lands_on_a_weekend():
    for day in range(23, 30):  # every day of the week
        for priority in ("HIGH", "MEDIUM", "LOW"):
            due = compute_due_at(ist(day, 12), priority).replace(tzinfo=timezone.utc).astimezone(IST)
            assert due.weekday() < 5


def test_ist_not_utc_decides_the_weekday():
    # Fri 2026-11-27 23:00 UTC is already Sat 04:30 IST -> treated as a weekend creation.
    created_utc = datetime(2026, 11, 27, 23, 0)
    assert compute_due_at(created_utc, "HIGH") == ist(1, 0, month=12)


def test_priority_change_uses_the_creation_time():
    created = ist(25, 10)  # Wed
    assert compute_due_at(created, "LOW") == ist(2, 10, month=12)  # Wed + 5 business days


def test_accepts_enum_values():
    from app.models import TicketPriority

    assert compute_due_at(ist(25, 10), TicketPriority.HIGH) == ist(26, 10)


@pytest.mark.parametrize("status", ["OPEN", "IN_PROGRESS"])
def test_open_ticket_after_due_is_overdue(status):
    due = ist(26, 10)
    assert is_overdue(status, due, now=due + timedelta(seconds=1)) is True


@pytest.mark.parametrize("status", ["OPEN", "IN_PROGRESS"])
def test_due_exactly_now_is_not_overdue_yet(status):
    due = ist(26, 10)
    assert is_overdue(status, due, now=due) is False
    assert is_overdue(status, due, now=due - timedelta(minutes=1)) is False


@pytest.mark.parametrize("status", ["RESOLVED", "CLOSED"])
def test_resolved_and_closed_are_never_overdue(status):
    assert is_overdue(status, ist(1, 0), now=ist(30, 0, month=12)) is False


def test_end_of_ist_day():
    # 2026-11-30 22:00 IST -> end of day = 2026-12-01 00:00 IST = 2026-11-30 18:30 UTC
    assert end_of_ist_day(ist(30, 22)) == datetime(2026, 11, 30, 18, 30)
    # 2026-11-30 03:00 IST (= 2026-11-29 21:30 UTC) is still Monday in IST
    assert end_of_ist_day(ist(30, 3)) == datetime(2026, 11, 30, 18, 30)
