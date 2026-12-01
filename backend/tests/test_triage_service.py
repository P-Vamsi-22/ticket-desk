"""Spec 003 FR-005–FR-010 / US3: retry, fallback, validation, masking, recording."""
from datetime import datetime

import pytest

from app.llm import LLMError
from app.models import TriageKind, TriageOutcome, TriageSource, TriageSuggestion, User
from app.triage import service
from app.triage.prompt import PROMPT_VERSION, system_prompt
from app.triage.service import FALLBACK_MESSAGE, run_triage
from tests.fake_llm import ScriptedLLM, answer

NOW = datetime(2026, 12, 1, 6, 0)


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(service, "RETRY_DELAY_SECONDS", 0)


@pytest.fixture()
def db(session_factory):
    with session_factory() as session:
        session.add(User(id=1, name="Ada", email="ada@example.com"))
        session.commit()
        yield session


def run(db, llm, title="Can't log in", description="Password reset mail never arrives", **kw):
    user = db.get(User, 1)
    return run_triage(db, llm, user, title, description, kind=kw.pop("kind", TriageKind.SUGGEST), now=NOW, **kw)


def test_valid_answer_is_returned_and_recorded(db):
    llm = ScriptedLLM(answer("ACCESS", "HIGH", "User is locked out."))
    result = run(db, llm)
    assert result.result.category.value == "ACCESS"
    assert result.result.priority.value == "HIGH"
    assert result.message is None
    row = result.suggestion
    assert (row.source, row.outcome, row.attempts, row.error) == (
        TriageSource.AI, TriageOutcome.PENDING, 1, None,
    )
    assert (row.input_tokens, row.output_tokens) == (100, 20)
    assert row.prompt_version == PROMPT_VERSION and row.model == llm.model
    assert row.latency_ms >= 0


def test_invalid_then_valid_is_retried_once(db):
    llm = ScriptedLLM("not json at all", answer())
    result = run(db, llm)
    assert result.result is not None
    assert result.suggestion.attempts == 2
    assert result.suggestion.input_tokens == 200  # both attempts counted


@pytest.mark.parametrize(
    "first, second, expected_error",
    [
        ("{}", "{}", "invalid_output"),
        (answer(category="SPAM"), answer(category="SPAM"), "invalid_output"),  # not in the list
        (LLMError("timeout"), LLMError("timeout"), "timeout"),
        (LLMError("rate_limited"), LLMError("rate_limited"), "rate_limited"),
        (LLMError("server_error"), "{", "invalid_output"),
    ],
)
def test_two_failures_give_the_fallback(db, first, second, expected_error):
    llm = ScriptedLLM(first, second)
    result = run(db, llm)
    assert result.result is None
    assert result.message == FALLBACK_MESSAGE
    row = result.suggestion
    assert (row.source, row.outcome, row.attempts, row.error) == (
        TriageSource.FALLBACK, TriageOutcome.FALLBACK, 2, expected_error,
    )
    assert row.suggested_category is None


def test_rate_limit_then_success_recovers(db):
    result = run(db, ScriptedLLM(LLMError("rate_limited"), answer()))
    assert result.result is not None and result.suggestion.attempts == 2


def test_bad_key_is_not_retried(db):
    llm = ScriptedLLM(LLMError("client_error"), answer())
    result = run(db, llm)
    assert result.result is None
    assert result.suggestion.attempts == 1 and result.suggestion.error == "client_error"
    assert len(llm.calls) == 1


def test_not_configured_falls_back_at_once(db):
    result = run(db, None)
    assert result.result is None
    assert (result.suggestion.attempts, result.suggestion.error) == (0, "not_configured")


def test_personal_data_is_masked_before_the_call(db):
    llm = ScriptedLLM(answer())
    run(db, llm, title="From ravi@example.com", description="Call me on +91 98765 43210")
    system, user = llm.calls[0]
    assert system == system_prompt()
    assert "ravi@example.com" not in user and "98765" not in user
    assert "[EMAIL]" in user and "[PHONE]" in user
    assert "<ticket>" in user  # ticket text is delimited data (research R7)


def test_agent_triage_requires_a_reply(db):
    llm = ScriptedLLM(answer(), answer(reply="Thanks, we are on it. Support team"))
    result = run(db, llm, kind=TriageKind.TRIAGE)
    assert result.suggestion.attempts == 2  # first answer had no reply → invalid
    assert result.result.reply.startswith("Thanks")


def test_suggest_never_returns_a_reply(db):
    result = run(db, ScriptedLLM(answer(reply="Should be dropped")))
    assert result.result.reply is None


def test_record_has_no_ticket_text_or_key(db, monkeypatch):
    monkeypatch.setattr("app.config.GEMINI_API_KEY", "secret-key-should-never-appear")
    result = run(db, ScriptedLLM(LLMError("client_error")), description="private text")
    values = [str(getattr(result.suggestion, c.name)) for c in TriageSuggestion.__table__.columns]
    assert not any("secret-key" in v or "private text" in v for v in values)
