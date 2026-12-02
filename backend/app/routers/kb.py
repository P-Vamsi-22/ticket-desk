"""Spec 006: GET /tickets/{id}/similar – top 3 similar resolved tickets with a score."""
import time

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import get_current_user
from app.kb.service import KnowledgeBase, find_similar, get_kb
from app.models import User
from app.routers.tickets import get_accessible_ticket
from app.schemas import SimilarTicketsOut

router = APIRouter(prefix="/tickets", tags=["knowledge base"])


@router.get("/{ticket_id}/similar", response_model=SimilarTicketsOut)
def similar_resolved_tickets(
    ticket_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    kb: KnowledgeBase = Depends(get_kb),
):
    started = time.perf_counter()
    ticket = get_accessible_ticket(ticket_id, db, user)  # same 404/403 rules as GET /tickets/{id}
    result = find_similar(kb, db, user, ticket)
    return SimilarTicketsOut(
        source=result.source, items=result.items, latency_ms=int((time.perf_counter() - started) * 1000)
    )
