# Quickstart: 004 Ticket assistant

```powershell
cd backend
uv run alembic upgrade head
uv run pytest -q
# backend/.env: GEMINI_API_KEY, GEMINI_MODEL, TICKET_MCP_USER=<a seeded user's email>
uv run python scripts/day15/01_tool_loop.py
uv run python scripts/day15/02_two_tools_check.py
uv run python scripts/day15/03_mcp_client.py
uv run python scripts/day15/04_agent_over_mcp.py "What's the status of my laptop ticket?"
npx @modelcontextprotocol/inspector uv run python -m app.agent.mcp_server
uv run python eval/agent_scenarios.py --pause 5
```

Claude Desktop (`claude_desktop_config.json`):

```json
{ "mcpServers": { "ticket-desk": {
    "command": "uv",
    "args": ["--directory", "C:\\Users\\vamsi\\ticket-desk\\backend", "run", "python", "-m", "app.agent.mcp_server"]
} } }
```
