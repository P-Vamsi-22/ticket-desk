"""AI triage endpoints (spec 003, contracts/api.md)."""
import logging
import time
from collections.abc import Iterator
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clock import get_now
from app.database import get_db
from app.deps import get_current_user, require_agent
from app.llm import LLMClient, LLMError, StreamUsage, get_llm
from app.models import TriageKind, TriageOutcome, TriageSource, TriageSuggestion, User
from app.observability import end_llm_span, start_llm_span
from app.routers.tickets import get_ticket_or_404
from app.schemas import TriageLogItem, TriageRequest, TriageSuggestionOut
from app.triage.pii import prepare_text
from app.triage.prompt import PROMPT_VERSION, REPLY_SYSTEM, ticket_message
from app.triage.service import FALLBACK_MESSAGE, TriageRun, run_triage

logger = logging.getLogger("app.triage")
router = APIRouter(tags=["triage"])


def _out(run: TriageRun) -> TriageSuggestionOut:
    s, r = run.suggestion, run.result
    return TriageSuggestionOut(
        suggestion_id=s.id,
        source="ai" if r else "fallback",
        category=r.category if r else None,
        priority=r.priority if r else None,
        reason=r.reason if r else None,
        reply=r.reply if r else None,
        message=run.message,
        model=s.model,
        latency_ms=s.latency_ms,
    )


@router.post("/triage/suggest", response_model=TriageSuggestionOut)
def suggest(
    payload: TriageRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    llm: LLMClient | None = Depends(get_llm),
    now: datetime = Depends(get_now),
):
    """Category + priority for a ticket that is being written (US1). Any logged-in user."""
    run = run_triage(db, llm, user, payload.title, payload.description, kind=TriageKind.SUGGEST, now=now)
    return _out(run)


@router.post("/tickets/{ticket_id}/triage", response_model=TriageSuggestionOut)
def triage_ticket(
    ticket_id: int,
    db: Session = Depends(get_db),
    agent: User = Depends(require_agent),
    llm: LLMClient | None = Depends(get_llm),
    now: datetime = Depends(get_now),
):
    """Category, priority and a draft reply for an existing ticket (US2). Agents only."""
    ticket = get_ticket_or_404(ticket_id, db)
    run = run_triage(
        db, llm, agent, ticket.title, ticket.description, kind=TriageKind.TRIAGE, now=now, ticket=ticket
    )
    return _out(run)


@router.post("/tickets/{ticket_id}/triage/reply/stream")
def stream_reply(
    ticket_id: int,
    db: Session = Depends(get_db),
    agent: User = Depends(require_agent),
    llm: LLMClient | None = Depends(get_llm),
    now: datetime = Depends(get_now),
):
    """Draft reply streamed as plain text (US6, FR-012). 503 if it cannot start."""
    ticket = get_ticket_or_404(ticket_id, db)
    if llm is None:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=FALLBACK_MESSAGE)
    title, description = prepare_text(ticket.title, ticket.description)  # FR-008
    usage = StreamUsage()
    started = time.perf_counter()
    span = start_llm_span("chat", llm.model, "reply_stream")  # Day 18: ends after the last chunk
    pieces = llm.stream_text(REPLY_SYSTEM, ticket_message(title, description, want_reply=True), usage)
    try:
        first = next(pieces, "")  # fail before sending headers → proper 503
    except LLMError as exc:
        end_llm_span(span, int((time.perf_counter() - started) * 1000), None, None, exc.code)
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=FALLBACK_MESSAGE) from None

    # The request's DB session may be closed while the body streams, so the log row uses its own.
    bind, agent_id, ticket_pk = db.get_bind(), agent.id, ticket.id

    def body() -> Iterator[str]:
        error = None
        try:
            yield first
            for piece in pieces:
                yield piece
        except LLMError as exc:
            error = exc.code
            yield "\n\n[Stopped: AI unavailable. Finish the reply yourself.]"
        finally:
            end_llm_span(span, int((time.perf_counter() - started) * 1000),
                         usage.input_tokens, usage.output_tokens, error)
            with Session(bind=bind) as log_db:
                log_db.add(
                    TriageSuggestion(
                        kind=TriageKind.REPLY, requested_by=agent_id, ticket_id=ticket_pk,
                        source=TriageSource.AI, outcome=TriageOutcome.PENDING,
                        prompt_version=PROMPT_VERSION, model=usage.model or llm.model,
                        input_tokens=usage.input_tokens, output_tokens=usage.output_tokens,
                        latency_ms=int((time.perf_counter() - started) * 1000), attempts=1,
                        error=error, created_at=now,
                    )
                )
                log_db.commit()

    return StreamingResponse(
        body(), media_type="text/plain; charset=utf-8", headers={"Cache-Control": "no-store"}
    )


@router.get("/triage/suggestions", response_model=list[TriageLogItem])
def suggestion_log(
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
    _agent: User = Depends(require_agent),
):
    """The suggestion log: suggested vs final, outcome, tokens, latency (FR-005). Agents only."""
    stmt = select(TriageSuggestion).order_by(TriageSuggestion.id.desc()).limit(limit)
    return db.scalars(stmt).all()
