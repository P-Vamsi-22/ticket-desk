from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clock import get_now
from app.database import get_db
from app.deps import get_current_user, is_agent
from app.models import Ticket, TicketPriority, User
from app.routers.tickets import OPEN_STATUSES, overdue_clause
from app.schemas import PriorityCounts, SlaSummary
from app.sla import end_of_ist_day

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/sla", response_model=SlaSummary)
def sla_summary(
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    now: datetime = Depends(get_now),
):
    """Open / overdue / due today / overdue by priority (spec 001 FR-008).

    Same access rule as the ticket list (FR-009): employees count only their own tickets.
    """
    scope = Ticket.status.in_(OPEN_STATUSES)
    if not is_agent(user):
        scope = scope & (Ticket.created_by == user.id)

    def count(*conditions) -> int:
        return db.scalar(select(func.count()).select_from(Ticket).where(scope, *conditions)) or 0

    by_priority = dict(
        db.execute(
            select(Ticket.priority, func.count())
            .where(scope, overdue_clause(now))
            .group_by(Ticket.priority)
        ).all()
    )
    return SlaSummary(
        open=count(),
        overdue=count(overdue_clause(now)),
        # Not overdue yet (due now or later) and due before the IST day ends.
        due_today=count(Ticket.due_at >= now, Ticket.due_at < end_of_ist_day(now)),
        overdue_by_priority=PriorityCounts(
            **{p.value: by_priority.get(p, 0) for p in TicketPriority}
        ),
    )
