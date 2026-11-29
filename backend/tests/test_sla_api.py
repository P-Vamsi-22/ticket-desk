"""SLA API tests (spec 001). T009 = US1, T017 = US2, T025 = US3. Clock frozen via `clock`."""
from datetime import datetime, timedelta, timezone

import pytest

from tests.conftest import new_ticket

IST = timezone(timedelta(hours=5, minutes=30))


def ist(day, hour=0, minute=0, month=11):
    return datetime(2026, month, day, hour, minute, tzinfo=IST).astimezone(timezone.utc).replace(tzinfo=None)


def z(dt: datetime) -> str:
    return dt.isoformat() + "Z"


# ---------- T009 · US1: due date + overdue flag ----------

@pytest.mark.parametrize(
    "priority, due",
    [("HIGH", ist(26, 10)), ("MEDIUM", ist(30, 10)), ("LOW", ist(2, 10, month=12))],
)
def test_due_at_set_on_create_by_priority(client, ada, clock, priority, due):
    clock.now = ist(25, 10)  # Wed 10:00 IST
    t = new_ticket(client, ada, priority=priority)
    assert t["created_at"] == z(ist(25, 10))
    assert t["due_at"] == z(due)
    assert t["is_overdue"] is False


def test_friday_ticket_is_due_monday(client, ada, clock):
    clock.now = ist(27, 10)  # Fri 10:00 IST
    assert new_ticket(client, ada, priority="HIGH")["due_at"] == z(ist(30, 10))


def test_client_cannot_set_due_at(client, ada, clock):
    clock.now = ist(25, 10)
    t = new_ticket(client, ada, priority="HIGH", due_at="2030-01-01T00:00:00Z")
    assert t["due_at"] == z(ist(26, 10))


def test_priority_change_recalculates_from_created_at(client, ada, clock):
    clock.now = ist(25, 10)
    t = new_ticket(client, ada, priority="HIGH")
    clock.now = ist(26, 9)  # a day later; recalculation still starts at creation
    r = client.patch(f"/tickets/{t['id']}", json={"priority": "LOW"}, headers=ada.headers)
    assert r.status_code == 200
    assert r.json()["due_at"] == z(ist(2, 10, month=12))


def test_title_change_keeps_due_at(client, ada, clock):
    clock.now = ist(25, 10)
    t = new_ticket(client, ada, priority="HIGH")
    r = client.patch(f"/tickets/{t['id']}", json={"title": "renamed"}, headers=ada.headers)
    assert r.json()["due_at"] == t["due_at"]


def test_overdue_after_due_time_in_list_and_detail(client, ada, clock):
    clock.now = ist(25, 10)
    t = new_ticket(client, ada, priority="HIGH")  # due Thu 10:00
    clock.now = ist(26, 10)  # exactly due -> not overdue yet
    assert client.get(f"/tickets/{t['id']}", headers=ada.headers).json()["is_overdue"] is False
    clock.now = ist(26, 10, 1)
    assert client.get(f"/tickets/{t['id']}", headers=ada.headers).json()["is_overdue"] is True
    items = client.get("/tickets", headers=ada.headers).json()["items"]
    assert items[0]["is_overdue"] is True


def test_resolved_is_not_overdue_and_reopen_keeps_due_date(client, ada, agent, clock):
    clock.now = ist(25, 10)
    t = new_ticket(client, ada, priority="HIGH")
    for status in ("IN_PROGRESS", "RESOLVED"):
        client.patch(f"/tickets/{t['id']}", json={"status": status}, headers=agent.headers)
    clock.now = ist(30, 10)
    resolved = client.get(f"/tickets/{t['id']}", headers=ada.headers).json()
    assert resolved["is_overdue"] is False
    reopened = client.patch(f"/tickets/{t['id']}", json={"status": "IN_PROGRESS"}, headers=agent.headers).json()
    assert reopened["due_at"] == t["due_at"]
    assert reopened["is_overdue"] is True


# ---------- shared data for US2 / US3: spec US2 scenario 1 ----------

@pytest.fixture()
def sla_board(client, ada, bob, agent, clock):
    """4 open (2 overdue: HIGH + LOW; 1 due later today; 1 due next week) + 3 resolved/closed.
    Ada owns the overdue HIGH and the due-today ticket. 'Now' = Mon 2026-11-30 15:00 IST."""
    made = {}

    def make(key, owner, priority, created):
        clock.now = created
        made[key] = new_ticket(client, owner, priority=priority, title=key)

    make("overdue_high", ada, "HIGH", ist(25, 10))      # due Thu 26 10:00
    make("overdue_low", bob, "LOW", ist(23, 9))         # due Mon 30 09:00
    make("due_today", ada, "MEDIUM", ist(25, 18))       # due Mon 30 18:00
    make("next_week", bob, "LOW", ist(30, 14))          # due Mon Dec 7 14:00
    for i, final in enumerate(["RESOLVED", "CLOSED", "RESOLVED"]):
        make(f"done_{i}", bob, "HIGH", ist(23, 9))      # long past due, but finished
        path = ["IN_PROGRESS", "RESOLVED"] + (["CLOSED"] if final == "CLOSED" else [])
        for status in path:
            client.patch(f"/tickets/{made[f'done_{i}']['id']}", json={"status": status}, headers=agent.headers)
    clock.now = ist(30, 15)
    return made


# ---------- T017 · US2: dashboard counts ----------

def test_dashboard_counts_for_agent(client, agent, sla_board):
    r = client.get("/dashboard/sla", headers=agent.headers)
    assert r.status_code == 200
    assert r.json() == {
        "open": 4,
        "overdue": 2,
        "due_today": 1,
        "overdue_by_priority": {"HIGH": 1, "MEDIUM": 0, "LOW": 1},
    }


def test_dashboard_counts_only_own_tickets_for_employee(client, ada, sla_board):
    assert client.get("/dashboard/sla", headers=ada.headers).json() == {
        "open": 2,
        "overdue": 1,
        "due_today": 1,
        "overdue_by_priority": {"HIGH": 1, "MEDIUM": 0, "LOW": 0},
    }


def test_dashboard_all_zero(client, make_user):
    newbie = make_user("New", "new@example.com")
    assert client.get("/dashboard/sla", headers=newbie.headers).json() == {
        "open": 0,
        "overdue": 0,
        "due_today": 0,
        "overdue_by_priority": {"HIGH": 0, "MEDIUM": 0, "LOW": 0},
    }


def test_due_today_ends_at_midnight_ist(client, ada, clock):
    clock.now = ist(28, 14)  # Sat -> HIGH due Tue 00:00 IST
    new_ticket(client, ada, priority="HIGH")
    clock.now = ist(30, 23, 59)  # Mon 23:59 IST: due tomorrow, not today
    assert client.get("/dashboard/sla", headers=ada.headers).json()["due_today"] == 0
    clock.now = ist(1, 0, month=12)  # Tue 00:00 = due exactly now: due today, not overdue
    data = client.get("/dashboard/sla", headers=ada.headers).json()
    assert (data["due_today"], data["overdue"]) == (1, 0)


def test_dashboard_counts_match_the_list(client, agent, sla_board):
    counts = client.get("/dashboard/sla", headers=agent.headers).json()
    overdue_list = client.get("/tickets?overdue=true", headers=agent.headers).json()
    assert overdue_list["total"] == counts["overdue"]  # SC-003


# ---------- T025 · US3: overdue filter ----------

def test_overdue_filter_returns_exactly_the_overdue_tickets(client, agent, sla_board):
    data = client.get("/tickets?overdue=true", headers=agent.headers).json()
    assert {t["title"] for t in data["items"]} == {"overdue_high", "overdue_low"}
    assert all(t["is_overdue"] for t in data["items"])


def test_overdue_filter_combines_with_other_filters_and_paging(client, agent, sla_board):
    high = client.get("/tickets?overdue=true&priority=HIGH", headers=agent.headers).json()
    assert [t["title"] for t in high["items"]] == ["overdue_high"]
    page = client.get("/tickets?overdue=true&size=1&page=2", headers=agent.headers).json()
    assert page["total"] == 2 and len(page["items"]) == 1
    none = client.get("/tickets?overdue=true&status=RESOLVED", headers=agent.headers).json()
    assert none["total"] == 0


def test_overdue_false_returns_the_rest(client, agent, sla_board):
    data = client.get("/tickets?overdue=false", headers=agent.headers).json()
    assert data["total"] == 5 and not any(t["is_overdue"] for t in data["items"])


def test_overdue_filter_invalid_value_422(client, agent):
    assert client.get("/tickets?overdue=maybe", headers=agent.headers).status_code == 422


def test_overdue_filter_employee_sees_only_own(client, ada, sla_board):
    data = client.get("/tickets?overdue=true", headers=ada.headers).json()
    assert [t["title"] for t in data["items"]] == ["overdue_high"]


def test_sla_endpoints_need_a_token(client):
    assert client.get("/dashboard/sla").status_code == 401
    assert client.get("/tickets?overdue=true").status_code == 401
