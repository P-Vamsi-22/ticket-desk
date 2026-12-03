import os

# Test-only secret, set before the app is imported. The real one lives in .env (git-ignored).
os.environ["JWT_SECRET"] = "test-secret-for-pytest-only-0123456789abcdef"
# Spec 003: tests never call the real AI service (no network, no cost) even if .env has a key.
os.environ["LLM_PROVIDER"] = "fake"

import socket
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

import chromadb
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app import observability
from app.clock import get_now
from app.database import Base, get_db
from app.kb.embedder import HashingEmbedder
from app.kb.service import KnowledgeBase, get_kb
from app.kb.store import TicketVectorStore
from app.main import app
from app.models import RequestLog, User, UserRole
from app.routers import auth as auth_router

PASSWORD = "test-pass-123"
_real_connect = socket.socket.connect
_LOCAL_HOSTS = {"127.0.0.1", "::1", "localhost"}
_AF_UNIX = getattr(socket, "AF_UNIX", None)  # not available on Windows


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """Day 16: tests are deterministic – any connection off this machine fails at once.

    So no test can reach the real AI service (or anything else), even by mistake.
    """

    def guarded_connect(sock, address):
        host = address[0] if isinstance(address, tuple) else None
        if sock.family != _AF_UNIX and host not in _LOCAL_HOSTS:
            raise ConnectionRefusedError(f"Network access blocked in tests (tried {host!r})")
        return _real_connect(sock, address)

    monkeypatch.setattr(socket.socket, "connect", guarded_connect)


@dataclass
class Actor:
    id: int
    email: str
    headers: dict[str, str]


@pytest.fixture()
def session_factory():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine, autoflush=False, autocommit=False)


@pytest.fixture()
def test_kb():
    """A fresh in-memory knowledge base per test: hashing embedder (no network) + Chroma in RAM."""
    client = chromadb.EphemeralClient()
    name = f"test-{uuid.uuid4().hex}"
    kb = KnowledgeBase(HashingEmbedder(), TicketVectorStore(client, name))
    yield kb
    client.delete_collection(name)


@pytest.fixture()
def client(session_factory, test_kb):
    def override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def record_request(method: str, route: str, status: int, duration_ms: int) -> None:
        with session_factory() as db:  # Day 18: request metrics go to the test DB, not app.db
            db.add(RequestLog(created_at=datetime.now(UTC).replace(tzinfo=None), method=method,
                              route=route, status=status, duration_ms=duration_ms))
            db.commit()

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_kb] = lambda: test_kb  # spec 006: in-memory vectors, fake embedder
    observability.request_recorder = record_request
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
    observability.request_recorder = observability.save_request


class FrozenClock:
    """Settable "now" (naive UTC) for SLA tests; overrides app.clock.get_now."""

    def __init__(self, now: datetime):
        self.now = now

    def __call__(self) -> datetime:
        return self.now


@pytest.fixture()
def clock(client):
    frozen = FrozenClock(datetime(2026, 11, 25, 4, 30))  # Wed 2026-11-25 10:00 IST
    app.dependency_overrides[get_now] = frozen
    return frozen


@pytest.fixture(autouse=True)
def reset_login_lockout():
    auth_router._failed_logins.clear()
    yield
    auth_router._failed_logins.clear()


def login(client, email, password=PASSWORD) -> dict[str, str]:
    resp = client.post("/auth/token", data={"username": email, "password": password})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


@pytest.fixture()
def make_user(client, session_factory):
    """Sign up through the API (always EMPLOYEE); agents are promoted directly in the DB, like seed.py."""

    def _make(name: str, email: str, role: UserRole = UserRole.EMPLOYEE) -> Actor:
        resp = client.post("/users", json={"name": name, "email": email, "password": PASSWORD})
        assert resp.status_code == 201, resp.text
        user_id = resp.json()["id"]
        if role is UserRole.AGENT:
            with session_factory() as db:
                db.get(User, user_id).role = UserRole.AGENT
                db.commit()
        return Actor(user_id, email, login(client, email))

    return _make


@pytest.fixture()
def ada(make_user) -> Actor:
    return make_user("Ada", "ada@example.com")


@pytest.fixture()
def bob(make_user) -> Actor:
    return make_user("Bob", "bob@example.com")


@pytest.fixture()
def agent(make_user) -> Actor:
    return make_user("Agnes Agent", "agent@example.com", UserRole.AGENT)


def new_ticket(client, actor: Actor, **overrides) -> dict:
    payload = {"title": "Bug report", "description": "Something is broken"}
    payload.update(overrides)
    resp = client.post("/tickets", json=payload, headers=actor.headers)
    assert resp.status_code == 201, resp.text
    return resp.json()
