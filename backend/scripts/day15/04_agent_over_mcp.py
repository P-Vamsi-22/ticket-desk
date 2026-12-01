"""Day 15 – the same assistant, but the agent gets its tools from the MCP server (not in-process).

OpenAI Agents SDK + Gemini (OpenAI-compatible endpoint) + MCPServerStdio, max 6 turns.
Needs TICKET_MCP_USER in backend/.env.

    uv run python scripts/day15/04_agent_over_mcp.py "What's the status of my laptop ticket?"
"""
import asyncio
import os
import sys
import time

from agents import Agent, Runner, set_tracing_disabled
from agents.mcp import MCPServerStdio

from _setup import BACKEND
from app.agent.runner import gemini_model

set_tracing_disabled(True)
QUESTION = " ".join(sys.argv[1:]) or "What's the status of my laptop ticket?"


async def main() -> None:
    model = gemini_model()
    if model is None:
        sys.exit("GEMINI_API_KEY missing or LLM_PROVIDER is not gemini.")
    params = {"command": sys.executable, "args": ["-m", "app.agent.mcp_server"],
              "cwd": str(BACKEND), "env": {**os.environ}}
    async with MCPServerStdio(params=params, name="ticket-desk", client_session_timeout_seconds=20) as server:
        print("MCP tools:", [t.name for t in await server.list_tools()])
        agent = Agent(
            name="Ticket assistant (MCP)",
            instructions=(BACKEND / "prompts" / "ticket_agent_v1.md").read_text(encoding="utf-8").format(
                user_name="the user", user_role="EMPLOYEE"),
            mcp_servers=[server],
            model=model,
        )
        started = time.monotonic()
        result = await Runner.run(agent, QUESTION, max_turns=6)
        for item in result.new_items:
            if item.type == "tool_call_item":
                print(f"  tool call -> {getattr(item.raw_item, 'name', '?')}({getattr(item.raw_item, 'arguments', '')})")
        print(f"\nQ: {QUESTION}\nA: {result.final_output}\n({int((time.monotonic() - started) * 1000)} ms)")


asyncio.run(main())
