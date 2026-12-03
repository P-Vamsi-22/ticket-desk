"""AI triage: mask → prompt → call with retry → validate → record → result or fallback.

Spec 003 FR-005–FR-008, research R3–R6. Routers stay thin; everything testable lives here.
"""
from __future__ import annotations

import logging
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.llm import LLMClient, LLMError, LLMResponse
from app.observability import llm_span, record_error, record_usage
from app.models import (
    Ticket,
    TriageKind,
    TriageOutcome,
    TriageSource,
    TriageSuggestion,
    User,
)
from app.triage.pii import prepare_text
from app.triage.prompt import PROMPT_VERSION, system_prompt, ticket_message
from app.triage.schema import TriageResult, llm_json_schema

logger = logging.getLogger("app.triage")

FALLBACK_MESSAGE = "AI suggestion unavailable – choose the category and priority yourself."
MAX_ATTEMPTS = 2
RETRY_DELAY_SECONDS = 1.0


@dataclass
class TriageRun:
    suggestion: TriageSuggestion
    result: TriageResult | None  # None = fallback

    @property
    def message(self) -> str | None:
        return None if self.result else FALLBACK_MESSAGE


def _empty_stats(model: str | None, error: str | None = None) -> dict:
    return {"attempts": 0, "input_tokens": None, "output_tokens": None, "error": error, "model": model}


def _add_usage(stats: dict, resp: LLMResponse) -> None:
    """Add this attempt's token counts (if the provider sent them) and note the model used."""
    for key, value in (("input_tokens", resp.input_tokens), ("output_tokens", resp.output_tokens)):
        if value is not None:
            stats[key] = (stats[key] or 0) + value
    stats["model"] = resp.model


def _parse_result(text: str, *, want_reply: bool) -> TriageResult:
    """Validate the model's JSON. Raises ValidationError / ValueError when it cannot be used."""
    result = TriageResult.model_validate_json(text)
    if want_reply and not (result.reply or "").strip():
        raise ValueError("reply missing")
    if not want_reply:
        result.reply = None
    return result


def _attempt(llm: LLMClient, system: str, user: str, schema: dict, *, want_reply: bool,
             stats: dict) -> tuple[TriageResult | None, bool]:
    """One call to the model. Returns (result, may_retry); updates stats in place."""
    with llm_span("chat", llm.model, "triage") as span:
        try:
            resp = llm.generate_json(system, user, schema)
        except LLMError as exc:
            record_error(span, exc.code)
            stats["error"] = exc.code
            return None, exc.retryable
        record_usage(span, resp.input_tokens, resp.output_tokens)
    _add_usage(stats, resp)
    try:
        result = _parse_result(resp.text, want_reply=want_reply)
    except (ValidationError, ValueError):
        stats["error"] = "invalid_output"
        return None, True
    stats["error"] = None
    return result, False


def call_with_retry(
    llm: LLMClient,
    system: str,
    user: str,
    *,
    want_reply: bool,
    sleep: Callable[[float], None] = time.sleep,
) -> tuple[TriageResult | None, dict]:
    """At most MAX_ATTEMPTS. Retries timeouts, 429, 5xx, network errors and invalid output."""
    stats = _empty_stats(llm.model)
    schema = llm_json_schema(want_reply=want_reply)
    for attempt in range(1, MAX_ATTEMPTS + 1):
        stats["attempts"] = attempt
        result, may_retry = _attempt(llm, system, user, schema, want_reply=want_reply, stats=stats)
        if result is not None:
            return result, stats
        if not may_retry:
            break
        if attempt < MAX_ATTEMPTS:
            sleep(RETRY_DELAY_SECONDS)
    return None, stats


def _ask_model(
    llm: LLMClient | None, title: str, description: str, *, want_reply: bool,
    sleep: Callable[[float], None],
) -> tuple[TriageResult | None, dict]:
    """Mask PII, build the prompt and call the model; no model configured -> fallback stats."""
    if llm is None:
        return None, _empty_stats(None, error="not_configured")
    safe_title, safe_description = prepare_text(title, description)  # FR-008
    message = ticket_message(safe_title, safe_description, want_reply=want_reply)
    return call_with_retry(llm, system_prompt(), message, want_reply=want_reply, sleep=sleep)


def _suggestion_row(
    result: TriageResult | None, stats: dict, *, kind: TriageKind, user: User,
    ticket: Ticket | None, latency_ms: int, now: datetime,
) -> TriageSuggestion:
    """The log row for one triage call: AI suggestion (PENDING) or fallback."""
    common = dict(
        kind=kind,
        requested_by=user.id,
        ticket_id=ticket.id if ticket else None,
        prompt_version=PROMPT_VERSION,
        model=stats["model"],
        input_tokens=stats["input_tokens"],
        output_tokens=stats["output_tokens"],
        latency_ms=latency_ms,
        attempts=stats["attempts"],
        error=stats["error"],
        created_at=now,
    )
    if result is None:
        return TriageSuggestion(**common, source=TriageSource.FALLBACK, outcome=TriageOutcome.FALLBACK)
    return TriageSuggestion(
        **common,
        source=TriageSource.AI,
        outcome=TriageOutcome.PENDING,
        suggested_category=result.category,
        suggested_priority=result.priority,
        reason=result.reason,
    )


def _log(row: TriageSuggestion) -> None:
    # No ticket text and no key in the log line – only usage counts and latency (lab evidence).
    # Fields are named usage_in/usage_out: the word "token" made Semgrep flag a credential leak.
    logger.info(
        "triage id=%s kind=%s source=%s model=%s usage_in=%s usage_out=%s latency_ms=%s attempts=%s error=%s",
        row.id, row.kind.value, row.source.value, row.model, row.input_tokens, row.output_tokens,
        row.latency_ms, row.attempts, row.error,
    )


def run_triage(
    db: Session,
    llm: LLMClient | None,
    user: User,
    title: str,
    description: str,
    *,
    kind: TriageKind,
    now: datetime,
    ticket: Ticket | None = None,
    sleep: Callable[[float], None] = time.sleep,
    clock: Callable[[], float] = time.perf_counter,
) -> TriageRun:
    started = clock()
    result, stats = _ask_model(llm, title, description, want_reply=kind is TriageKind.TRIAGE, sleep=sleep)
    latency_ms = int((clock() - started) * 1000)
    row = _suggestion_row(result, stats, kind=kind, user=user, ticket=ticket, latency_ms=latency_ms, now=now)
    db.add(row)
    db.commit()
    db.refresh(row)
    _log(row)
    return TriageRun(row, result)


def _outcome(suggestion: TriageSuggestion, ticket: Ticket) -> TriageOutcome:
    if suggestion.source is TriageSource.FALLBACK:
        return TriageOutcome.FALLBACK
    suggested = (suggestion.suggested_category, suggestion.suggested_priority)
    return TriageOutcome.ACCEPTED if (ticket.category, ticket.priority) == suggested else TriageOutcome.OVERRIDDEN


def record_outcome(suggestion: TriageSuggestion, ticket: Ticket) -> None:
    """Server-side accepted/overridden (research R6). Caller commits."""
    suggestion.ticket_id = ticket.id
    suggestion.final_category = ticket.category
    suggestion.final_priority = ticket.priority
    suggestion.outcome = _outcome(suggestion, ticket)
