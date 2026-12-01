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
