from datetime import datetime

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clock import get_now
from app.database import get_db
from app.deps import ensure_ticket_access, get_current_user, is_agent, require_agent
from app.kb.service import RESOLVED, IndexJob, KnowledgeBase, get_kb, job_for, run_index_job
from app.models import Ticket, TicketPriority, TicketStatus, TriageSuggestion, User
from app.schemas import TicketCreate, TicketList, TicketOut, TicketUpdate
from app.sla import compute_due_at, is_overdue
from app.triage.service import record_outcome

OPEN_STATUSES = (TicketStatus.OPEN, TicketStatus.IN_PROGRESS)


def overdue_clause(now: datetime):
    """SQL version of app.sla.is_overdue: open and past due (FR-005, FR-010)."""
    return Ticket.status.in_(OPEN_STATUSES) & (Ticket.due_at < now)

router = APIRouter(prefix="/tickets", tags=["tickets"])

ALLOWED_TRANSITIONS = {
    TicketStatus.OPEN: {TicketStatus.IN_PROGRESS},
    TicketStatus.IN_PROGRESS: {TicketStatus.RESOLVED},
    TicketStatus.RESOLVED: {TicketStatus.CLOSED, TicketStatus.IN_PROGRESS},
    TicketStatus.CLOSED: set(),
}


def get_ticket_or_404(ticket_id: int, db: Session) -> Ticket:
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Ticket {ticket_id} not found",
        )
    return ticket


def ticket_out(ticket: Ticket, now: datetime) -> TicketOut:
    """TicketOut + the computed overdue flag (FR-005, FR-006)."""
    out = TicketOut.model_validate(ticket)
    out.is_overdue = is_overdue(ticket.status, ticket.due_at, now)
    return out


def get_own_suggestion(suggestion_id: int, db: Session, user: User) -> TriageSuggestion:
    """Spec 003: only the person who asked for a suggestion can save a ticket from it."""
    suggestion = db.get(TriageSuggestion, suggestion_id)
    if suggestion is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Suggestion not found")
    if suggestion.requested_by != user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your suggestion")
    return suggestion


def get_accessible_ticket(ticket_id: int, db: Session, user: User) -> Ticket:
    """404 if it doesn't exist, 403 if it isn't yours (and you're not an agent)."""
    ticket = get_ticket_or_404(ticket_id, db)
    ensure_ticket_access(ticket, user)
    return ticket


@router.post("", response_model=TicketOut, status_code=status.HTTP_201_CREATED)
def create_ticket(
    payload: TicketCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    now: datetime = Depends(get_now),
):
    suggestion = (
        get_own_suggestion(payload.triage_suggestion_id, db, user)
        if payload.triage_suggestion_id is not None
        else None
    )
    if suggestion is not None and suggestion.ticket_id is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Suggestion already used")
    ticket = Ticket(
        **payload.model_dump(exclude={"triage_suggestion_id"}),
        created_by=user.id,  # owner comes from the token
        created_at=now,
        due_at=compute_due_at(now, payload.priority),  # SLA from the SAVED priority (spec 001; 003 FR-013)
    )
    db.add(ticket)
    if suggestion is not None:
        db.flush()  # assigns ticket.id
        record_outcome(suggestion, ticket)  # spec 003 FR-005
    db.commit()
    db.refresh(ticket)
    return ticket_out(ticket, now)


@router.get("", response_model=TicketList)
def list_tickets(
    page: int = Query(default=1, ge=1),
    size: int = Query(default=20, ge=1, le=100),
    status_filter: TicketStatus | None = Query(default=None, alias="status"),
    priority: TicketPriority | None = None,
    overdue: bool | None = Query(default=None, description="true = only overdue tickets"),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    now: datetime = Depends(get_now),
):
    stmt = select(Ticket)
    count_stmt = select(func.count()).select_from(Ticket)
    if not is_agent(user):  # employees only ever see their own tickets
        stmt = stmt.where(Ticket.created_by == user.id)
        count_stmt = count_stmt.where(Ticket.created_by == user.id)
    if status_filter is not None:
        stmt = stmt.where(Ticket.status == status_filter)
        count_stmt = count_stmt.where(Ticket.status == status_filter)
    if priority is not None:
        stmt = stmt.where(Ticket.priority == priority)
        count_stmt = count_stmt.where(Ticket.priority == priority)
    if overdue is not None:  # FR-010
        clause = overdue_clause(now) if overdue else ~overdue_clause(now)
        stmt = stmt.where(clause)
        count_stmt = count_stmt.where(clause)

    total = db.scalar(count_stmt)
    items = (
        db.scalars(
            stmt.order_by(Ticket.id).offset((page - 1) * size).limit(size)
        ).all()
    )
    return TicketList(
        items=[ticket_out(t, now) for t in items], total=total, page=page, size=size
    )


@router.get("/{ticket_id}", response_model=TicketOut)
def get_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    now: datetime = Depends(get_now),
):
    return ticket_out(get_accessible_ticket(ticket_id, db, user), now)


@router.patch("/{ticket_id}", response_model=TicketOut)
def update_ticket(
    ticket_id: int,
    payload: TicketUpdate,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    now: datetime = Depends(get_now),
    kb: KnowledgeBase = Depends(get_kb),
):
    ticket = get_accessible_ticket(ticket_id, db, user)
    was_resolved = ticket.status in RESOLVED
    updates = payload.model_dump(exclude_unset=True)
    suggestion_id = updates.pop("triage_suggestion_id", None)
    suggestion = get_own_suggestion(suggestion_id, db, user) if suggestion_id is not None else None
    if suggestion is not None and suggestion.ticket_id not in (None, ticket.id):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Suggestion is for another ticket")
    if "status" in updates:
        new_status = updates["status"]
        if (
            new_status == ticket.status
            or new_status not in ALLOWED_TRANSITIONS[ticket.status]
        ):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Invalid Status Transition",
            )
    for field, value in updates.items():
        setattr(ticket, field, value)
    if "priority" in updates:
        # Recalculate from the creation time with the new priority (FR-004).
        ticket.due_at = compute_due_at(ticket.created_at, ticket.priority)
    if suggestion is not None:
        record_outcome(suggestion, ticket)  # spec 003 FR-005
    db.commit()
    db.refresh(ticket)
    is_resolved = ticket.status in RESOLVED
    text_changed = is_resolved and ({"title", "description"} & updates.keys())
    if was_resolved != is_resolved or text_changed:
        # spec 006: (re)index on Resolved/Closed, remove on reopen – after the response is sent.
        background.add_task(run_index_job, kb, job_for(ticket))
    return ticket_out(ticket, now)


@router.delete("/{ticket_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ticket(
    ticket_id: int,
    background: BackgroundTasks,
    db: Session = Depends(get_db),
    _agent: User = Depends(require_agent),  # role check: only agents may delete
    kb: KnowledgeBase = Depends(get_kb),
):
    ticket = get_ticket_or_404(ticket_id, db)
    job = IndexJob(ticket.id, ticket.created_by, None)
    db.delete(ticket)
    db.commit()
    background.add_task(run_index_job, kb, job)  # spec 006: drop it from the knowledge base
