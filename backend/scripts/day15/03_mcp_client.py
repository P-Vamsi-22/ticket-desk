"""Day 15 – connect to the ticket-desk MCP server like any MCP client: list tools, then call them.

Needs TICKET_MCP_USER=<email of a ticket-desk user> in backend/.env.

    uv run python scripts/day15/03_mcp_client.py
"""
import asyncio
import json
import os
import sys

from mcp import Client, StdioServerParameters

from _setup import BACKEND

SERVER = StdioServerParameters(
    command=sys.executable,
    args=["-m", "app.agent.mcp_server"],
    cwd=str(BACKEND),
    env={**os.environ},
)


async def main() -> None:
    async with Client(SERVER) as client:
        tools = (await client.list_tools()).tools
        print("Tools listed by the server:")
        for t in tools:
            ro = t.annotations.read_only_hint if t.annotations else None
            print(f"  - {t.name:<15} read_only={ro!s:<5} args={list(t.input_schema['properties'])}")

        found = json.loads((await client.call_tool("search_tickets", {"query": "laptop"})).content[0].text)
        print("\nsearch_tickets(query='laptop') ->", json.dumps(found, indent=2)[:900])
        if found.get("tickets"):
            tid = found["tickets"][0]["id"]
            one = json.loads((await client.call_tool("get_ticket", {"ticket_id": tid})).content[0].text)
            print(f"\nget_ticket({tid}) -> status {one.get('status')}, priority {one.get('priority')}, "
                  f"due {one.get('due_at')}")


asyncio.run(main())
