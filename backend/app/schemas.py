from datetime import datetime, timezone
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, PlainSerializer

from typing import Literal

from app.models import (
    TicketCategory,
    TicketPriority,
    TicketStatus,
    TriageKind,
    TriageOutcome,
    TriageSource,
    UserRole,
)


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
    category: TicketCategory | None = None
    # Spec 003: the AI suggestion this ticket was saved from; the server records accepted/overridden.
    triage_suggestion_id: int | None = None


class TicketUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1)
    status: TicketStatus | None = None
    priority: TicketPriority | None = None
    category: TicketCategory | None = None
    triage_suggestion_id: int | None = None


class TicketOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    status: TicketStatus
    priority: TicketPriority
    category: TicketCategory | None = None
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


# --- AI triage (spec 003, contracts/api.md) ---------------------------------------------------


class TriageRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1, max_length=5000)


class TriageSuggestionOut(BaseModel):
    suggestion_id: int
    source: Literal["ai", "fallback"]
    category: TicketCategory | None = None
    priority: TicketPriority | None = None
    reason: str | None = None
    reply: str | None = None  # agent triage only
    message: str | None = None  # set on fallback
    model: str | None = None
    latency_ms: int


class TriageLogItem(BaseModel):
    """One row of the suggestion log (no ticket text, no key)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: TriageKind
    requested_by: int
    ticket_id: int | None
    source: TriageSource
    suggested_category: TicketCategory | None
    suggested_priority: TicketPriority | None
    final_category: TicketCategory | None
    final_priority: TicketPriority | None
    outcome: TriageOutcome
    prompt_version: str
    model: str | None
    input_tokens: int | None
    output_tokens: int | None
    latency_ms: int
    attempts: int
    error: str | None
    created_at: UtcDatetime


# ---------- Spec 004: ticket assistant agent ----------


class AgentAsk(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


class AgentActionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ticket_id: int
    kind: str
    body: str
    status: Literal["PENDING", "APPROVED", "REJECTED"]
    comment_id: int | None
    created_at: UtcDatetime
    decided_at: UtcDatetime | None


class AgentAnswer(BaseModel):
    run_id: int
    status: Literal["OK", "MAX_STEPS", "FALLBACK"]
    answer: str
    steps: int
    tools_called: list[str]
    pending_actions: list[AgentActionOut]
    latency_ms: int


class AgentToolCallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    step: int
    tool: str
    args: str
    ok: bool
    result: str
    latency_ms: int


class AgentRunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    channel: str
    status: Literal["OK", "MAX_STEPS", "FALLBACK"]
    steps: int
    model: str | None
    prompt_version: str
    latency_ms: int
    error: str | None
    created_at: UtcDatetime
    tool_calls: list[AgentToolCallOut]


# ---------- Spec 006: knowledge-base search ----------


class SimilarTicket(BaseModel):
    id: int
    title: str
    status: Literal["RESOLVED", "CLOSED"]
    priority: str
    category: str | None
    score: float  # cosine similarity 0..1
    resolution: str | None  # latest comment = how it was fixed


class SimilarTicketsOut(BaseModel):
    source: Literal["ai", "unavailable"]
    items: list[SimilarTicket]
    latency_ms: int


# ---------- Day 18: ops dashboard ----------


class OpsDay(BaseModel):
    day: str  # YYYY-MM-DD (UTC)
    requests: int
    errors_5xx: int
    errors_4xx: int
    error_rate: float  # 5xx / requests
    p50_ms: int | None
    p95_ms: int | None
    llm_calls: int
    llm_input_tokens: int
    llm_output_tokens: int
    llm_cost_usd: float


class OpsRoute(BaseModel):
    route: str
    requests: int
    errors_5xx: int
    p95_ms: int | None


class OpsSummary(BaseModel):
    days: list[OpsDay]
    slowest_routes: list[OpsRoute]
    price_input_per_m: float
    price_output_per_m: float
