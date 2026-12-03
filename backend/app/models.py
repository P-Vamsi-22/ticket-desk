import enum
from datetime import datetime

from sqlalchemy import DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class TicketStatus(str, enum.Enum):
    OPEN = "OPEN"
    IN_PROGRESS = "IN_PROGRESS"
    RESOLVED = "RESOLVED"
    CLOSED = "CLOSED"


class TicketPriority(str, enum.Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class TicketCategory(str, enum.Enum):
    """Fixed category list (spec 003 FR-001). Labels live in the frontend."""

    ACCESS = "ACCESS"  # Access & login
    BUG = "BUG"
    FEATURE = "FEATURE"  # Feature request
    BILLING = "BILLING"
    HOWTO = "HOWTO"  # How-to question
    OTHER = "OTHER"


class TriageKind(str, enum.Enum):
    SUGGEST = "SUGGEST"  # before a ticket exists (New ticket form)
    TRIAGE = "TRIAGE"  # agent on an existing ticket (incl. draft reply)
    REPLY = "REPLY"  # streamed draft reply


class TriageSource(str, enum.Enum):
    AI = "AI"
    FALLBACK = "FALLBACK"


class TriageOutcome(str, enum.Enum):
    PENDING = "PENDING"  # suggested, not (yet) used to save a ticket
    ACCEPTED = "ACCEPTED"
    OVERRIDDEN = "OVERRIDDEN"
    FALLBACK = "FALLBACK"


class UserRole(str, enum.Enum):
    EMPLOYEE = "EMPLOYEE"  # sees and edits only their own tickets
    AGENT = "AGENT"  # support agent: sees and edits all tickets, can delete


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    # Argon2 hash only, never the password. NULL = account cannot log in (e.g. created before Day 12).
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, native_enum=False, length=20),
        default=UserRole.EMPLOYEE,
        server_default=UserRole.EMPLOYEE.value,
        nullable=False,
    )

    tickets: Mapped[list["Ticket"]] = relationship(back_populates="creator")


class Ticket(Base):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[TicketStatus] = mapped_column(
        Enum(TicketStatus, native_enum=False, length=20),
        default=TicketStatus.OPEN,
        nullable=False,
    )
    priority: Mapped[TicketPriority] = mapped_column(
        Enum(TicketPriority, native_enum=False, length=20),
        default=TicketPriority.MEDIUM,
        nullable=False,
    )
    # Spec 003: null = "Uncategorised" (tickets created before AI triage).
    category: Mapped[TicketCategory | None] = mapped_column(
        Enum(TicketCategory, native_enum=False, length=20), nullable=True
    )
    created_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )
    # SLA due date (naive UTC), set from created_at + priority by app.sla.compute_due_at.
    # Stored so the overdue filter and dashboard counts run in the database (research R1).
    due_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)

    creator: Mapped[User] = relationship(back_populates="tickets")
    comments: Mapped[list["Comment"]] = relationship(
        back_populates="ticket",
        cascade="all, delete-orphan",
        order_by="Comment.created_at",
    )


class Comment(Base):
    __tablename__ = "comments"

    id: Mapped[int] = mapped_column(primary_key=True)
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False
    )
    author_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), nullable=False
    )

    ticket: Mapped[Ticket] = relationship(back_populates="comments")
    author: Mapped[User] = relationship()


def _enum(cls):
    return Enum(cls, native_enum=False, length=20)


class TriageSuggestion(Base):
    """One AI suggestion and what happened to it (spec 003 FR-005, data-model.md)."""

    __tablename__ = "triage_suggestions"

    id: Mapped[int] = mapped_column(primary_key=True)
    kind: Mapped[TriageKind] = mapped_column(_enum(TriageKind), nullable=False)
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    ticket_id: Mapped[int | None] = mapped_column(
        ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True, index=True
    )
    source: Mapped[TriageSource] = mapped_column(_enum(TriageSource), nullable=False)
    suggested_category: Mapped[TicketCategory | None] = mapped_column(_enum(TicketCategory))
    suggested_priority: Mapped[TicketPriority | None] = mapped_column(_enum(TicketPriority))
    final_category: Mapped[TicketCategory | None] = mapped_column(_enum(TicketCategory))
    final_priority: Mapped[TicketPriority | None] = mapped_column(_enum(TicketPriority))
    outcome: Mapped[TriageOutcome] = mapped_column(
        _enum(TriageOutcome), default=TriageOutcome.PENDING, nullable=False
    )
    reason: Mapped[str | None] = mapped_column(String(300))
    prompt_version: Mapped[str] = mapped_column(String(40), nullable=False)
    model: Mapped[str | None] = mapped_column(String(80))
    input_tokens: Mapped[int | None] = mapped_column(Integer)
    output_tokens: Mapped[int | None] = mapped_column(Integer)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error: Mapped[str | None] = mapped_column(String(40))  # short code only, never text or keys
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)


# ---------- Spec 004: ticket assistant agent ----------


class AgentRunStatus(str, enum.Enum):
    OK = "OK"  # the agent answered
    MAX_STEPS = "MAX_STEPS"  # stopped at the step limit
    FALLBACK = "FALLBACK"  # AI unavailable / error -> fixed message


class AgentActionStatus(str, enum.Enum):
    PENDING = "PENDING"  # proposed by the agent, nothing written yet
    APPROVED = "APPROVED"  # a person approved it -> the comment was written
    REJECTED = "REJECTED"


class AgentRun(Base):
    """One question to the assistant (spec 004 FR-006). Never stores the question or answer text."""

    __tablename__ = "agent_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    channel: Mapped[str] = mapped_column(String(20), nullable=False)  # "api" | "mcp" | "eval"
    status: Mapped[AgentRunStatus] = mapped_column(
        _enum(AgentRunStatus), default=AgentRunStatus.OK, nullable=False
    )
    steps: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    model: Mapped[str | None] = mapped_column(String(80))
    prompt_version: Mapped[str] = mapped_column(String(40), nullable=False)
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    input_tokens: Mapped[int | None] = mapped_column(Integer)  # Day 18: for LLM cost per day
    output_tokens: Mapped[int | None] = mapped_column(Integer)

    tool_calls: Mapped[list["AgentToolCall"]] = relationship(
        back_populates="run", cascade="all, delete-orphan", order_by="AgentToolCall.step"
    )


class AgentToolCall(Base):
    """One tool call made during a run: which tool, with which arguments, and how it went."""

    __tablename__ = "agent_tool_calls"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="CASCADE"), nullable=False, index=True
    )
    step: Mapped[int] = mapped_column(Integer, nullable=False)
    tool: Mapped[str] = mapped_column(String(40), nullable=False)
    args: Mapped[str] = mapped_column(String(500), nullable=False)  # JSON, comment body cut short
    ok: Mapped[bool] = mapped_column(nullable=False, default=True)
    result: Mapped[str] = mapped_column(String(200), nullable=False)  # short summary
    latency_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    run: Mapped[AgentRun] = relationship(back_populates="tool_calls")


class AgentAction(Base):
    """A write the agent proposed (add_comment). Written only after a person approves (FR-004)."""

    __tablename__ = "agent_actions"

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int | None] = mapped_column(
        ForeignKey("agent_runs.id", ondelete="SET NULL"), nullable=True
    )
    requested_by: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False, index=True)
    ticket_id: Mapped[int] = mapped_column(
        ForeignKey("tickets.id", ondelete="CASCADE"), nullable=False
    )
    kind: Mapped[str] = mapped_column(String(20), nullable=False, default="add_comment")
    body: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[AgentActionStatus] = mapped_column(
        _enum(AgentActionStatus), default=AgentActionStatus.PENDING, nullable=False
    )
    comment_id: Mapped[int | None] = mapped_column(
        ForeignKey("comments.id", ondelete="SET NULL"), nullable=True
    )
    decided_by: Mapped[int | None] = mapped_column(ForeignKey("users.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime)


# ---------- Day 18: observability ----------


class RequestLog(Base):
    """One API request: route template, status and duration (feeds the ops dashboard)."""

    __tablename__ = "request_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, nullable=False, index=True)
    method: Mapped[str] = mapped_column(String(8), nullable=False)
    route: Mapped[str] = mapped_column(String(120), nullable=False)
    status: Mapped[int] = mapped_column(Integer, nullable=False)
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=False)
