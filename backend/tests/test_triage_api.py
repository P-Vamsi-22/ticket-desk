"""Spec 003 API: suggest, accept/override, agent triage, streaming reply, log (contracts/api.md)."""
import pytest

from app.llm import LLMError, get_llm
from app.main import app
from app.triage import service
from app.triage.service import FALLBACK_MESSAGE
from tests.conftest import new_ticket
from tests.fake_llm import ScriptedLLM, answer

LOGIN_PROBLEM = {"title": "Can't log in", "description": "Password reset mail never arrives"}


@pytest.fixture(autouse=True)
def no_wait(monkeypatch):
    monkeypatch.setattr(service, "RETRY_DELAY_SECONDS", 0)


@pytest.fixture()
def use_llm(client):
    """Install a scripted LLM (or None = not configured) for the next requests."""

    def _use(llm):
        app.dependency_overrides[get_llm] = lambda: llm
        return llm

    return _use


def suggest(client, actor, body=LOGIN_PROBLEM):
    return client.post("/triage/suggest", json=body, headers=actor.headers)


# --- US1: suggest before creating ----------------------------------------------------------------


def test_suggest_needs_login(client, use_llm):
    use_llm(ScriptedLLM())
    assert client.post("/triage/suggest", json=LOGIN_PROBLEM).status_code == 401


@pytest.mark.parametrize("body", [{"title": "", "description": "x"}, {"title": "x", "description": ""}, {}])
def test_suggest_validates_input(client, ada, use_llm, body):
    use_llm(ScriptedLLM())
    assert suggest(client, ada, body).status_code == 422


def test_suggest_returns_category_priority_and_reason(client, ada, use_llm):
    use_llm(ScriptedLLM(answer("ACCESS", "HIGH", "User is locked out.")))
    body = suggest(client, ada).json()
    assert body["source"] == "ai"
    assert (body["category"], body["priority"], body["reason"]) == ("ACCESS", "HIGH", "User is locked out.")
    assert body["reply"] is None and body["message"] is None
    assert isinstance(body["suggestion_id"], int)


def test_suggest_falls_back_when_ai_is_down(client, ada, use_llm):
    use_llm(ScriptedLLM(LLMError("timeout"), LLMError("timeout")))
    body = suggest(client, ada).json()
    assert body["source"] == "fallback" and body["category"] is None
    assert body["message"] == FALLBACK_MESSAGE
    # US3: the ticket can still be created by hand
    assert new_ticket(client, ada, category="ACCESS", priority="HIGH")["category"] == "ACCESS"


def test_suggest_falls_back_when_not_configured(client, ada, use_llm):
    use_llm(None)
    assert suggest(client, ada).json()["source"] == "fallback"


def outcome_of(client, agent, suggestion_id):
    log = client.get("/triage/suggestions", headers=agent.headers).json()
    return next(row for row in log if row["id"] == suggestion_id)


def test_creating_with_the_suggestion_records_accepted(client, ada, agent, use_llm, clock):
    use_llm(ScriptedLLM(answer("ACCESS", "HIGH")))
    s = suggest(client, ada).json()
    ticket = new_ticket(client, ada, **LOGIN_PROBLEM, category="ACCESS", priority="HIGH",
                        triage_suggestion_id=s["suggestion_id"])
    row = outcome_of(client, agent, s["suggestion_id"])
    assert row["outcome"] == "ACCEPTED" and row["ticket_id"] == ticket["id"]
    assert (row["final_category"], row["final_priority"]) == ("ACCESS", "HIGH")


def test_changing_the_suggestion_records_overridden_and_sla_follows_saved_priority(
    client, ada, agent, use_llm, clock
):
    use_llm(ScriptedLLM(answer("ACCESS", "HIGH")))
    s = suggest(client, ada).json()
    ticket = new_ticket(client, ada, **LOGIN_PROBLEM, category="ACCESS", priority="LOW",
                        triage_suggestion_id=s["suggestion_id"])
    assert outcome_of(client, agent, s["suggestion_id"])["outcome"] == "OVERRIDDEN"
    # Wed 2026-11-25 10:00 IST + 5 business days (LOW) = Wed 2026-12-02 10:00 IST (FR-013)
    assert ticket["due_at"] == "2026-12-02T04:30:00Z"


def test_someone_elses_suggestion_cannot_be_used(client, ada, bob, use_llm):
    use_llm(ScriptedLLM(answer()))
    s = suggest(client, ada).json()
    resp = client.post("/tickets", json={**LOGIN_PROBLEM, "triage_suggestion_id": s["suggestion_id"]},
                       headers=bob.headers)
    assert resp.status_code == 403


def test_unknown_or_reused_suggestion_is_refused(client, ada, use_llm):
    use_llm(ScriptedLLM(answer()))
    assert client.post("/tickets", json={**LOGIN_PROBLEM, "triage_suggestion_id": 999},
                       headers=ada.headers).status_code == 404
    s = suggest(client, ada).json()
    new_ticket(client, ada, **LOGIN_PROBLEM, triage_suggestion_id=s["suggestion_id"])
    again = client.post("/tickets", json={**LOGIN_PROBLEM, "triage_suggestion_id": s["suggestion_id"]},
                        headers=ada.headers)
    assert again.status_code == 409


def test_category_is_returned_and_can_be_changed(client, ada):
    ticket = new_ticket(client, ada)
    assert ticket["category"] is None  # "Uncategorised"
    resp = client.patch(f"/tickets/{ticket['id']}", json={"category": "BUG"}, headers=ada.headers)
    assert resp.json()["category"] == "BUG"
    bad = client.patch(f"/tickets/{ticket['id']}", json={"category": "SPAM"}, headers=ada.headers)
    assert bad.status_code == 422


# --- US2: agent triage on an existing ticket ------------------------------------------------------


def test_agent_gets_category_priority_and_reply(client, ada, agent, use_llm):
    ticket = new_ticket(client, ada, **LOGIN_PROBLEM)
    use_llm(ScriptedLLM(answer("ACCESS", "HIGH", reply="Sorry about that. Support team")))
    body = client.post(f"/tickets/{ticket['id']}/triage", headers=agent.headers).json()
    assert (body["category"], body["priority"]) == ("ACCESS", "HIGH")
    assert body["reply"].startswith("Sorry")


def test_employee_cannot_triage(client, ada, use_llm):
    ticket = new_ticket(client, ada)
    use_llm(ScriptedLLM())
    assert client.post(f"/tickets/{ticket['id']}/triage", headers=ada.headers).status_code == 403


def test_triage_unknown_ticket_is_404(client, agent, use_llm):
    use_llm(ScriptedLLM())
    assert client.post("/tickets/999/triage", headers=agent.headers).status_code == 404


def test_agent_applies_triage_with_patch(client, ada, agent, use_llm):
    ticket = new_ticket(client, ada, **LOGIN_PROBLEM)
    use_llm(ScriptedLLM(answer("ACCESS", "HIGH", reply="On it. Support team")))
    s = client.post(f"/tickets/{ticket['id']}/triage", headers=agent.headers).json()
    resp = client.patch(
        f"/tickets/{ticket['id']}",
        json={"category": "ACCESS", "priority": "HIGH", "triage_suggestion_id": s["suggestion_id"]},
        headers=agent.headers,
    )
    assert resp.status_code == 200
    assert outcome_of(client, agent, s["suggestion_id"])["outcome"] == "ACCEPTED"


def test_triage_suggestion_cannot_be_applied_to_another_ticket(client, ada, agent, use_llm):
    t1, t2 = new_ticket(client, ada), new_ticket(client, ada)
    use_llm(ScriptedLLM(answer(reply="Hi. Support team")))
    s = client.post(f"/tickets/{t1['id']}/triage", headers=agent.headers).json()
    resp = client.patch(f"/tickets/{t2['id']}", json={"triage_suggestion_id": s["suggestion_id"]},
                        headers=agent.headers)
    assert resp.status_code == 409


# --- US6: streamed draft reply --------------------------------------------------------------------


def test_reply_streams_text_for_agents_and_is_logged(client, ada, agent, use_llm):
    ticket = new_ticket(client, ada, **LOGIN_PROBLEM)
    use_llm(ScriptedLLM(stream=["Thanks ", "for ", "waiting."]))
    resp = client.post(f"/tickets/{ticket['id']}/triage/reply/stream", headers=agent.headers)
    assert resp.status_code == 200
    assert resp.headers["content-type"].startswith("text/plain")
    assert resp.text == "Thanks for waiting."
    row = client.get("/triage/suggestions", headers=agent.headers).json()[0]
    assert (row["kind"], row["ticket_id"], row["output_tokens"]) == ("REPLY", ticket["id"], 3)


def test_reply_stream_is_503_when_ai_unavailable(client, ada, agent, use_llm):
    ticket = new_ticket(client, ada)
    use_llm(None)
    resp = client.post(f"/tickets/{ticket['id']}/triage/reply/stream", headers=agent.headers)
    assert resp.status_code == 503 and resp.json()["detail"] == FALLBACK_MESSAGE
    use_llm(ScriptedLLM(stream=[LLMError("timeout")]))
    assert client.post(f"/tickets/{ticket['id']}/triage/reply/stream", headers=agent.headers).status_code == 503


def test_reply_stream_says_when_it_stops_half_way(client, ada, agent, use_llm):
    ticket = new_ticket(client, ada)
    use_llm(ScriptedLLM(stream=["Thanks ", LLMError("server_error")]))
    resp = client.post(f"/tickets/{ticket['id']}/triage/reply/stream", headers=agent.headers)
    assert resp.text.startswith("Thanks ") and "Stopped" in resp.text


def test_employee_cannot_stream_reply(client, ada, use_llm):
    ticket = new_ticket(client, ada)
    use_llm(ScriptedLLM())
    assert client.post(f"/tickets/{ticket['id']}/triage/reply/stream", headers=ada.headers).status_code == 403


# --- Log -----------------------------------------------------------------------------------------


def test_log_is_agents_only_and_has_tokens_and_latency(client, ada, agent, use_llm):
    use_llm(ScriptedLLM(answer()))
    suggest(client, ada)
    assert client.get("/triage/suggestions", headers=ada.headers).status_code == 403
    row = client.get("/triage/suggestions", headers=agent.headers).json()[0]
    assert row["input_tokens"] == 100 and row["output_tokens"] == 20
    assert row["latency_ms"] >= 0 and row["prompt_version"] == "triage-v1"
    assert "description" not in row and "title" not in row
