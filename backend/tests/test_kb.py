"""Spec 006: similar resolved tickets – indexing, search, scope, fallback, PII (no network)."""
import pytest

from app.kb import reindex
from app.kb.embedder import EmbeddingError, HashingEmbedder
from app.kb.service import KnowledgeBase, get_kb
from app.main import app


class SpyEmbedder(HashingEmbedder):
    """Hashing embedder that records what it was sent and can be switched to 'down'."""

    def __init__(self):
        super().__init__()
        self.calls: list[tuple[str, list[str]]] = []
        self.down = False

    def embed(self, texts, kind):
        self.calls.append((kind, list(texts)))
        if self.down:
            raise EmbeddingError("ServerError")
        return super().embed(texts, kind)


@pytest.fixture()
def spy(test_kb):
    test_kb.embedder = SpyEmbedder()
    return test_kb.embedder


def new_ticket(client, actor, title, description="details", priority="MEDIUM"):
    r = client.post("/tickets", json={"title": title, "description": description, "priority": priority},
                    headers=actor.headers)
    assert r.status_code == 201, r.text
    return r.json()["id"]


def resolve(client, agent, tid, fix=None):
    if fix:
        client.post(f"/tickets/{tid}/comments", json={"body": fix}, headers=agent.headers)
    for status in ("IN_PROGRESS", "RESOLVED"):
        r = client.patch(f"/tickets/{tid}", json={"status": status}, headers=agent.headers)
        assert r.status_code == 200, r.text


def similar(client, actor, tid):
    r = client.get(f"/tickets/{tid}/similar", headers=actor.headers)
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture()
def resolved_library(client, ada, bob, agent):
    """Ada's 3 resolved tickets + Bob's 1, all about different problems."""
    ids = {
        "vpn": new_ticket(client, ada, "VPN disconnects every hour", "VPN client drops the connection"),
        "printer": new_ticket(client, ada, "Printer paper jam", "Printer on floor 2 jams"),
        "outlook": new_ticket(client, ada, "Outlook password prompt loop", "Outlook keeps asking for password"),
        "bob_vpn": new_ticket(client, bob, "VPN connection drops", "VPN drops on home wifi"),
    }
    resolve(client, agent, ids["vpn"], "Updated the VPN client to 5.2 and the drops stopped.")
    resolve(client, agent, ids["printer"], "Removed torn paper from tray 2.")
    resolve(client, agent, ids["outlook"])
    resolve(client, agent, ids["bob_vpn"], "Changed VPN protocol to TCP.")
    return ids


def test_resolving_indexes_and_reopening_removes(client, ada, agent, test_kb):
    tid = new_ticket(client, ada, "VPN disconnects")
    assert test_kb.store.count() == 0
    resolve(client, agent, tid)
    assert test_kb.store.count() == 1
    client.patch(f"/tickets/{tid}", json={"status": "IN_PROGRESS"}, headers=agent.headers)  # reopen
    assert test_kb.store.count() == 0


def test_closing_keeps_and_deleting_removes(client, ada, agent, test_kb):
    tid = new_ticket(client, ada, "VPN disconnects")
    resolve(client, agent, tid)
    client.patch(f"/tickets/{tid}", json={"status": "CLOSED"}, headers=agent.headers)
    assert test_kb.store.count() == 1
    assert client.delete(f"/tickets/{tid}", headers=agent.headers).status_code == 204
    assert test_kb.store.count() == 0


def test_top_match_first_with_score_and_resolution(client, ada, agent, resolved_library):
    tid = new_ticket(client, ada, "My VPN keeps disconnecting", "VPN connection drops several times a day")
    body = similar(client, agent, tid)
    assert body["source"] == "ai" and 1 <= len(body["items"]) <= 3
    top = body["items"][0]
    assert top["id"] in (resolved_library["vpn"], resolved_library["bob_vpn"])
    assert 0 < top["score"] <= 1 and top["status"] == "RESOLVED"
    scores = [i["score"] for i in body["items"]]
    assert scores == sorted(scores, reverse=True)
    assert body["latency_ms"] >= 0


def test_resolution_is_the_latest_comment(client, ada, agent, resolved_library):
    tid = new_ticket(client, ada, "VPN disconnects every hour again", "VPN client drops")
    items = {i["id"]: i for i in similar(client, agent, tid)["items"]}
    assert items[resolved_library["vpn"]]["resolution"] == "Updated the VPN client to 5.2 and the drops stopped."


def test_never_returns_itself_or_open_tickets(client, ada, agent, resolved_library):
    open_vpn = new_ticket(client, ada, "VPN disconnects every hour", "VPN client drops the connection")
    ids = [i["id"] for i in similar(client, agent, resolved_library["vpn"])["items"]]
    assert resolved_library["vpn"] not in ids and open_vpn not in ids


def test_employee_only_gets_own_resolved_tickets(client, ada, bob, agent, resolved_library):
    tid = new_ticket(client, bob, "VPN keeps disconnecting", "VPN drops every hour")
    ids = [i["id"] for i in similar(client, bob, tid)["items"]]
    assert ids == [resolved_library["bob_vpn"]]  # Ada's VPN ticket is not shown to Bob
    agent_ids = [i["id"] for i in similar(client, agent, tid)["items"]]
    assert resolved_library["vpn"] in agent_ids  # agents search all resolved tickets


def test_access_rules(client, ada, bob, resolved_library):
    tid = new_ticket(client, ada, "VPN keeps disconnecting")
    assert client.get(f"/tickets/{tid}/similar").status_code == 401
    assert client.get("/tickets/99999/similar", headers=ada.headers).status_code == 404
    assert client.get(f"/tickets/{tid}/similar", headers=bob.headers).status_code in (403, 404)


def test_embedding_service_down_gives_unavailable_not_error(client, ada, agent, spy, resolved_library):
    tid = new_ticket(client, ada, "VPN keeps disconnecting")
    spy.down = True
    assert similar(client, agent, tid) == {"source": "unavailable", "items": [], "latency_ms": pytest.approx(0, abs=1000)}
    # and resolving a ticket still works even though it cannot be indexed now
    resolve(client, agent, tid)


def test_no_embedder_configured_gives_unavailable(client, ada, agent):
    app.dependency_overrides[get_kb] = lambda: KnowledgeBase(None, None)
    tid = new_ticket(client, ada, "VPN keeps disconnecting")
    assert similar(client, agent, tid)["source"] == "unavailable"


def test_personal_data_is_masked_before_embedding(client, ada, agent, spy):
    tid = new_ticket(client, ada, "VPN drops", "Call me on +91 98765 43210 or ravi.k@example.com")
    resolve(client, agent, tid, "Emailed ravi.k@example.com the new config")
    similar(client, agent, tid)
    sent = " ".join(" ".join(texts) for _, texts in spy.calls)
    assert "ravi.k@example.com" not in sent and "98765" not in sent
    assert "[EMAIL]" in sent and "[PHONE]" in sent


def test_weak_matches_are_hidden(client, ada, agent, resolved_library, test_kb):
    test_kb.embedder.min_score = 0.99
    tid = new_ticket(client, ada, "Keyboard missing keys", "Some keys fell off")
    assert similar(client, agent, tid)["items"] == []


def test_same_ticket_query_is_cached(client, ada, agent, spy, resolved_library):
    tid = new_ticket(client, ada, "VPN keeps disconnecting")
    similar(client, agent, tid)
    queries_before = sum(1 for kind, _ in spy.calls if kind == "query")
    similar(client, agent, tid)
    assert sum(1 for kind, _ in spy.calls if kind == "query") == queries_before


def test_reindex_rebuilds_from_database(client, ada, agent, test_kb, session_factory, monkeypatch):
    tid = new_ticket(client, ada, "VPN disconnects")
    resolve(client, agent, tid)
    test_kb.store.remove(tid)
    monkeypatch.setattr(reindex, "SessionLocal", session_factory)
    monkeypatch.setattr(reindex, "get_kb", lambda: test_kb)
    assert reindex.main() == 0
    assert test_kb.store.count() == 1


def test_query_count_does_not_grow_with_suggestions(client, ada, agent, session_factory):
    """No N+1: suggestions' comments are loaded in one query, not one per suggestion."""
    from sqlalchemy import event

    for i in range(5):
        tid = new_ticket(client, ada, f"VPN drops case {i}", "VPN disconnects")
        for k in range(3):
            client.post(f"/tickets/{tid}/comments", json={"body": f"step {k}"}, headers=agent.headers)
        resolve(client, agent, tid)
    query_ticket = new_ticket(client, ada, "VPN keeps dropping", "VPN disconnects")
    engine = session_factory.kw["bind"]
    counter = {"n": 0}

    def count(*_):
        counter["n"] += 1

    event.listen(engine, "before_cursor_execute", count)
    try:
        assert len(similar(client, agent, query_ticket)["items"]) == 3
    finally:
        event.remove(engine, "before_cursor_execute", count)
    assert counter["n"] <= 5  # user + ticket + suggestions + their comments (was 7 with lazy loading)
