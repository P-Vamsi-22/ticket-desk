"""Day 16: tests never depend on the real AI service – fixtures, mocks and parametrize.

- The `no_network` fixture (conftest.py) makes every off-machine connection fail at once.
- The LLM is replaced by a `unittest.mock` stand-in that returns fixed JSON, so every run
  gives the same result in milliseconds, at no cost.
"""
import json
import socket
from unittest.mock import Mock

import pytest

from app.llm import GeminiClient, LLMClient, LLMResponse
from app.main import app
from app.routers.triage import get_llm


def test_network_is_blocked_in_tests():
    with socket.socket() as sock, pytest.raises(ConnectionRefusedError, match="Network access blocked"):
        sock.connect(("142.250.183.10", 443))  # any address outside this machine


def test_real_client_cannot_reach_the_api(client, ada):
    """Even a real Gemini client with a key cannot call out: the app falls back instead."""
    real = GeminiClient(api_key="not-a-real-key", model="gemini-test", timeout_seconds=1)
    app.dependency_overrides[get_llm] = lambda: real
    r = client.post("/triage/suggest", json={"title": "VPN drops", "description": "every hour"},
                    headers=ada.headers)
    assert r.status_code == 200
    assert r.json()["source"] == "fallback"


def mocked_llm(category: str, priority: str) -> Mock:
    llm = Mock(spec=LLMClient)
    llm.model = "mock-model"
    llm.generate_json.return_value = LLMResponse(
        json.dumps({"category": category, "priority": priority, "reason": "fixed test answer"}),
        "mock-model", input_tokens=50, output_tokens=10,
    )
    return llm


@pytest.mark.parametrize(
    ("title", "category", "priority"),
    [
        ("Can't log in after password reset", "ACCESS", "HIGH"),
        ("Error 500 when saving a comment", "BUG", "HIGH"),
        ("Please add CSV export", "FEATURE", "LOW"),
        ("Charged twice this month", "BILLING", "MEDIUM"),
        ("How do priorities work?", "HOWTO", "LOW"),
    ],
)
def test_suggest_returns_what_the_mocked_llm_says(client, ada, title, category, priority):
    llm = mocked_llm(category, priority)
    app.dependency_overrides[get_llm] = lambda: llm
    r = client.post("/triage/suggest", json={"title": title, "description": "details"}, headers=ada.headers)
    body = r.json()
    assert r.status_code == 200
    assert (body["source"], body["category"], body["priority"]) == ("ai", category, priority)
    llm.generate_json.assert_called_once()
    system, user_message, schema = llm.generate_json.call_args.args
    assert title in user_message and "<ticket>" in user_message  # ticket text sent as data
    assert set(schema["properties"]) >= {"category", "priority", "reason"}


def test_mocked_llm_invalid_twice_gives_fallback(client, ada):
    llm = Mock(spec=LLMClient)
    llm.model = "mock-model"
    llm.generate_json.return_value = LLMResponse("not json", "mock-model")
    app.dependency_overrides[get_llm] = lambda: llm
    r = client.post("/triage/suggest", json={"title": "x", "description": "y"}, headers=ada.headers)
    assert r.json()["source"] == "fallback"
    assert llm.generate_json.call_count == 2  # one retry, then the manual path
