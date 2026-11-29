from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PlainSerializer

from app.models import TicketPriority, TicketStatus, UserRole


def _utc_iso(value: datetime) -> str:
    """The DB stores naive UTC; say so explicitly ("...Z") so browsers show local time correctly."""
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


# Datetime that is always returned as explicit UTC (research R2, FR-006).
UtcDatetime = Annotated[datetime, PlainSerializer(_utc_iso, return_type=str)]


class UserCreate(BaseModel):
    # Unknown fields (e.g. "role": "AGENT") are ignored: sign-up always creates an EMPLOYEE.
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: UserRole


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"  # OAuth2 token type name, not a password


class TicketCreate(BaseModel):
    # No created_by: the owner is always the logged-in user (taken from the token).
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)
    status: TicketStatus = TicketStatus.OPEN
    priority: TicketPriority = TicketPriority.MEDIUM


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1)
    status: TicketStatus | None = None
    priority: TicketPriority | None = None


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: TicketStatus
    priority: TicketPriority
    created_by: int
    created_at: UtcDatetime
    # SLA (spec 001, data-model.md Ticket.due_at / Ticket.is_overdue): set by the server only.
    due_at: UtcDatetime
    is_overdue: bool = False


class TicketList(BaseModel):
    items: list[TicketOut]
    total: int
    page: int
    size: int


class CommentCreate(BaseModel):
    # No author_id: the author is always the logged-in user.
    body: str = Field(min_length=1, max_length=5000)


class CommentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    author_id: int
    body: str
    created_at: UtcDatetime


class PriorityCounts(BaseModel):
    HIGH: int
    MEDIUM: int
    LOW: int


class SlaSummary(BaseModel):
    """Dashboard counts (spec 001 FR-008, data-model.md SlaSummary), scoped to the caller."""

    open: int
    overdue: int
    due_today: int
    overdue_by_priority: PriorityCounts
