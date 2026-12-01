"""Day 15 – a tiny MCP server with ONE schema mistake, to find and fix in MCP Inspector.

    npx @modelcontextprotocol/inspector uv run python scripts/day15/05_inspector_demo_server.py

Mistake: get_ticket's ticket_id has no type, so the schema says nothing about it (any value is
accepted) and "abc" crashes the tool. Fix (FIXED = True): ticket_id: int with minimum 1 – the schema
now says integer >= 1 and the bad call is rejected with a clear validation error.
"""
from typing import Annotated

from mcp.server.mcpserver import MCPServer
from pydantic import Field

FIXED = True  # set to True after you have seen the error in Inspector
TICKETS = {12: "Laptop will not boot – IN_PROGRESS", 14: "VPN drops every hour – OPEN"}
server = MCPServer("inspector-demo")

if FIXED:
    @server.tool()
    def get_ticket(ticket_id: Annotated[int, Field(ge=1, description="Ticket number, e.g. 12")]) -> str:
        """Get one ticket by number (read-only)."""
        return TICKETS.get(ticket_id, "not found")
else:
    @server.tool()
    def get_ticket(ticket_id) -> str:  # schema error: no type for ticket_id
        """Get one ticket by number (read-only)."""
        return TICKETS.get(int(ticket_id), "not found")

if __name__ == "__main__":
    server.run()
