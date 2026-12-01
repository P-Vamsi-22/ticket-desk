"""Spec 004: ask the ticket assistant; approve or reject the writes it proposed; see run traces."""
from datetime import datetime

from agents import Model
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agent import runner, tools
from app.clock import get_now
from app.database import get_db
from app.deps import get_current_user, is_agent
from app.models import AgentAction, AgentActionStatus, AgentRun, User
from app.schemas import AgentActionOut, AgentAnswer, AgentAsk, AgentRunOut

router = APIRouter(prefix="/agent", tags=["agent"])


def get_agent_model() -> Model | None:
    """Overridden in tests with a scripted fake model."""
    return runner.gemini_model()


@router.post("/ask", response_model=AgentAnswer)
async def ask(
    payload: AgentAsk,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    now: datetime = Depends(get_now),
    model: Model | None = Depends(get_agent_model),
):
    reply = await runner.run_agent(db, user, payload.question, now, model)
    pending = [db.get(AgentAction, i) for i in reply.pending_action_ids]
    return AgentAnswer(
        run_id=reply.run_id,
        status=reply.status.value,
        answer=reply.answer,
        steps=reply.steps,
        tools_called=reply.tools_called,
        pending_actions=[AgentActionOut.model_validate(a) for a in pending if a],
        latency_ms=reply.latency_ms,
    )


@router.get("/actions", response_model=list[AgentActionOut])
def my_pending_actions(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.scalars(
        select(AgentAction)
        .where(AgentAction.requested_by == user.id, AgentAction.status == AgentActionStatus.PENDING)
        .order_by(AgentAction.id)
    ).all()


@router.post("/actions/{action_id}/approve", response_model=AgentActionOut)
def approve(
    action_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    now: datetime = Depends(get_now),
):
    return tools.approve_action(db, action_id, user, now)


@router.post("/actions/{action_id}/reject", response_model=AgentActionOut)
def reject(
    action_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
    now: datetime = Depends(get_now),
):
    return tools.reject_action(db, action_id, user, now)


@router.get("/runs/{run_id}", response_model=AgentRunOut)
def get_run(run_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    """The trace of one run: every tool call with its arguments. Own runs; agents see all."""
    run = db.get(AgentRun, run_id)
    if run is None or (run.user_id != user.id and not is_agent(user)):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Run not found")
    return run
