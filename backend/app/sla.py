"""SLA rules for tickets – the single place where due dates and overdue are decided.

Spec 001-sla-tracking: FR-001 (due by priority), FR-002 (business days, weekend start),
FR-003 (IST calendar), FR-005 (overdue). See specs/001-sla-tracking/data-model.md "SLA policy".

All datetimes in and out are naive UTC, the same as the database stores them.
"""
from datetime import datetime, time, timedelta, timezone

# India Standard Time has no daylight saving, so a fixed offset is exact (research R2).
IST = timezone(timedelta(hours=5, minutes=30), "IST")

# Priority -> business days to resolve (data-model.md "SLA policy").
SLA_BUSINESS_DAYS: dict[str, int] = {"HIGH": 1, "MEDIUM": 3, "LOW": 5}

# Statuses whose SLA clock is still running (FR-005).
OPEN_STATUSES: frozenset[str] = frozenset({"OPEN", "IN_PROGRESS"})

SATURDAY = 5  # datetime.weekday(): Monday=0 … Sunday=6


def _key(value) -> str:
    """Accept an Enum member or its plain string value."""
    return getattr(value, "value", value)


def _to_ist(utc_naive: datetime) -> datetime:
    return utc_naive.replace(tzinfo=timezone.utc).astimezone(IST)


def _to_utc_naive(aware: datetime) -> datetime:
    return aware.astimezone(timezone.utc).replace(tzinfo=None)


def _add_business_days(start: datetime, days: int) -> datetime:
    """Add `days` Mon–Fri days to an IST datetime, keeping the time of day (research R3)."""
    current = start
    if current.weekday() >= SATURDAY:
        # Created on a weekend: the clock starts at 00:00 on the next Monday (FR-002).
        days_to_monday = 7 - current.weekday()
        current = datetime.combine(current.date() + timedelta(days=days_to_monday), time(0), IST)
    added = 0
    while added < days:
        current += timedelta(days=1)
        if current.weekday() < SATURDAY:
            added += 1
    return current


def compute_due_at(created_at: datetime, priority) -> datetime:
    """Due date = creation time + the priority's business days, on the IST calendar."""
    days = SLA_BUSINESS_DAYS[_key(priority)]
    return _to_utc_naive(_add_business_days(_to_ist(created_at), days))


def is_overdue(status, due_at: datetime, now: datetime) -> bool:
    """Open (OPEN/IN_PROGRESS) and the due time has passed. Due exactly now is not overdue yet."""
    return _key(status) in OPEN_STATUSES and now > due_at


def end_of_ist_day(now: datetime) -> datetime:
    """Start of the next IST calendar day (as naive UTC): "due today" means due_at < this."""
    tomorrow = _to_ist(now).date() + timedelta(days=1)
    return _to_utc_naive(datetime.combine(tomorrow, time(0), IST))
