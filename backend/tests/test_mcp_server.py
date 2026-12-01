"""Spec 004: the MCP server lists the 3 tools with the right hints and is callable from a client."""
import json

import pytest
from mcp import Client

from app.agent import mcp_server
from app.models import AgentAction, Comment

pytestmark = pytest.mark.anyio


@pytest.fixture()
def anyio_backend():
    return "asyncio"


@pytest.fixture()
def mcp(session_factory, monkeypatch, client, ada):
    monkeypatch.setattr(mcp_server, "SessionLocal", session_factory)
    monkeypatch.setattr(mcp_server, "_run_id", None)
    monkeypatch.setenv("TICKET_MCP_USER", ada.email)
    r = client.post("/tickets", json={"title": "Laptop will not boot", "description": "black screen"},
                    headers=ada.headers)
    return r.json()["id"]


def text(result) -> dict:
    return json.loads(result.content[0].text)


async def test_tools_listed_with_read_only_hints(mcp):
    async with Client(mcp_server.server) as c:
        tools = {t.name: t for t in (await c.list_tools()).tools}
    assert set(tools) == {"search_tickets", "get_ticket", "add_comment"}
    assert tools["search_tickets"].annotations.read_only_hint is True
    assert tools["get_ticket"].annotations.read_only_hint is True
    assert tools["add_comment"].annotations.read_only_hint is False


async def test_search_and_get_are_callable(mcp):
    async with Client(mcp_server.server) as c:
        found = text(await c.call_tool("search_tickets", {"query": "laptop"}))
        one = text(await c.call_tool("get_ticket", {"ticket_id": mcp}))
    assert found["count"] == 1 and one["status"] == "OPEN"


async def test_add_comment_over_mcp_is_only_a_draft(mcp, session_factory):
    async with Client(mcp_server.server) as c:
        res = text(await c.call_tool("add_comment", {"ticket_id": mcp, "body": "hello"}))
    assert res["status"] == "PENDING_APPROVAL"
    with session_factory() as db:
        assert db.query(Comment).count() == 0 and db.query(AgentAction).count() == 1


async def test_schema_rejects_bad_ticket_id(mcp):
    async with Client(mcp_server.server) as c:
        res = await c.call_tool("get_ticket", {"ticket_id": 0})
    assert res.is_error


async def test_unconfigured_user_gets_clear_error(mcp, monkeypatch):
    monkeypatch.setenv("TICKET_MCP_USER", "")
    async with Client(mcp_server.server) as c:
        res = text(await c.call_tool("search_tickets", {}))
    assert "TICKET_MCP_USER" in res["error"]
