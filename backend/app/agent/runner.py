"""The agent loop (spec 004 FR-006..FR-008): OpenAI Agents SDK + Gemini, max steps, logged run.

The model only decides which tool to call. The tools in app/agent/tools.py enforce who sees what
and that writes need approval, so a confused or manipulated model still cannot write anything.
"""
import logging
import time
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

from agents import (
    Agent,
    MaxTurnsExceeded,
    Model,
    ModelSettings,
    OpenAIChatCompletionsModel,
    RunContextWrapper,
    Runner,
    function_tool,
    set_tracing_disabled,
)
from openai import AsyncOpenAI
from sqlalchemy.orm import Session

from app import config
from app.agent import tools
from app.agent.tools import ToolContext
from app.models import AgentRun, AgentRunStatus, User
from app.observability import llm_span, record_error, record_usage

set_tracing_disabled(True)  # no traces are sent to OpenAI; our own log is in agent_runs/agent_tool_calls
log = logging.getLogger("app.agent")

PROMPT_VERSION = "ticket-agent-v1"
PROMPT_FILE = Path(__file__).resolve().parents[2] / "prompts" / "ticket_agent_v1.md"
MAX_TURNS = 6  # model turns per question; stops loops, runaway cost and latency
GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
FALLBACK_ANSWER = "The assistant is unavailable right now. Please check your tickets on the Tickets page."
MAX_STEPS_ANSWER = (
    "I couldn't finish within the step limit. Please ask a more specific question "
    "(for example the ticket number) or check the Tickets page."
)

StatusName = Literal["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"]


@function_tool
def search_tickets(
    ctx: RunContextWrapper[ToolContext], query: str = "", status: StatusName | None = None
) -> dict:
    """Search the user's tickets (read-only).

    Args:
        query: Key words to look for in the title or description, e.g. "laptop". Empty = all.
        status: Only tickets with this status.
    """
    return tools.search_tickets(ctx.context, query, status)


@function_tool
def get_ticket(ctx: RunContextWrapper[ToolContext], ticket_id: int) -> dict:
    """Get one ticket with its description and latest comments (read-only).

    Args:
        ticket_id: The ticket number, e.g. 12.
    """
    return tools.get_ticket(ctx.context, ticket_id)


@function_tool
def add_comment(ctx: RunContextWrapper[ToolContext], ticket_id: int, body: str) -> dict:
    """Draft a comment on a ticket. Nothing is posted until the user approves it.

    Args:
        ticket_id: The ticket number.
        body: The comment text, written for the support team.
    """
    return tools.add_comment(ctx.context, ticket_id, body)


def instructions_for(user: User) -> str:
    return PROMPT_FILE.read_text(encoding="utf-8").format(
        user_name=user.name, user_role=user.role.value
    )


def gemini_model() -> Model | None:
    """The real model, or None when AI is off (no key, or LLM_PROVIDER=fake in tests)."""
    if config.LLM_PROVIDER != "gemini" or not config.GEMINI_API_KEY:
        return None
    client = AsyncOpenAI(
        api_key=config.GEMINI_API_KEY,
        base_url=GEMINI_OPENAI_BASE_URL,
        timeout=config.LLM_TIMEOUT_SECONDS,
        max_retries=1,  # one retry on 429 / 5xx / timeout, done by the OpenAI client
    )
    return OpenAIChatCompletionsModel(model=config.GEMINI_MODEL, openai_client=client)


def build_agent(user: User, model: Model) -> Agent[ToolContext]:
    return Agent[ToolContext](
        name="Ticket assistant",
        instructions=instructions_for(user),
        tools=[search_tickets, get_ticket, add_comment],
        model=model,
        model_settings=ModelSettings(temperature=0),
    )


@dataclass
class AgentReply:
    run_id: int
    status: AgentRunStatus
    answer: str
    steps: int
    tools_called: list[str]
    pending_action_ids: list[int]
    latency_ms: int


async def run_agent(
    db: Session, user: User, question: str, now: datetime, model: Model | None, channel: str = "api"
) -> AgentReply:
    """Answer one question. Never raises for AI problems: returns a FALLBACK reply instead."""
    run = AgentRun(
        user_id=user.id,
        channel=channel,
        status=AgentRunStatus.OK,
        steps=0,
        model=getattr(model, "model", None) or (type(model).__name__ if model else None),
        prompt_version=PROMPT_VERSION,
        latency_ms=0,
        created_at=now,
    )
    db.add(run)
    db.commit()
    ctx = ToolContext(db=db, user=user, now=now, run=run)
    started = time.monotonic()

    if model is None:
        run.status, run.error, answer = AgentRunStatus.FALLBACK, "no_model", FALLBACK_ANSWER
    else:
        # Day 18: one span for the whole agent run (all model turns + tool calls), with token totals.
        with llm_span("invoke_agent", run.model, f"agent_{channel}") as span:
            try:
                result = await Runner.run(
                    build_agent(user, model), question, context=ctx, max_turns=MAX_TURNS
                )
                answer = str(result.final_output or "").strip() or FALLBACK_ANSWER
                usage = result.context_wrapper.usage
                run.input_tokens, run.output_tokens = usage.input_tokens or None, usage.output_tokens or None
                record_usage(span, run.input_tokens, run.output_tokens)
            except MaxTurnsExceeded:
                run.status, run.error, answer = AgentRunStatus.MAX_STEPS, "max_turns", MAX_STEPS_ANSWER
                record_error(span, "max_turns")
            except Exception as exc:  # AI service down, timeout, bad response: never crash the app
                run.status, run.error, answer = (
                    AgentRunStatus.FALLBACK, type(exc).__name__[:40], FALLBACK_ANSWER
                )
                record_error(span, run.error)
            span.set_attribute("app.agent.steps", ctx.step)

    run.steps = ctx.step
    run.latency_ms = int((time.monotonic() - started) * 1000)
    db.commit()
    log.info(
        "agent_run id=%s user=%s channel=%s status=%s steps=%s tools=%s pending=%s ms=%s error=%s",
        run.id, user.id, channel, run.status.value, run.steps, ",".join(ctx.tools_called) or "-",
        len(ctx.pending_action_ids), run.latency_ms, run.error,
    )
    return AgentReply(
        run_id=run.id,
        status=run.status,
        answer=answer,
        steps=ctx.step,
        tools_called=list(ctx.tools_called),
        pending_action_ids=list(ctx.pending_action_ids),
        latency_ms=run.latency_ms,
    )
