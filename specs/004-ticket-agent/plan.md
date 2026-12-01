# Plan: 004 Ticket assistant agent

- **Agent SDK**: OpenAI Agents SDK 0.26.2 (`Agent`, `Runner.run(max_turns=6)`, `function_tool`) with
  Gemini via its OpenAI-compatible endpoint (`OpenAIChatCompletionsModel` + `AsyncOpenAI(base_url=...)`);
  tracing to OpenAI disabled. Same `GEMINI_API_KEY` / `GEMINI_MODEL` as spec 003.
- **MCP**: MCP Python SDK 2.3.0 (`MCPServer`, stdio); `ToolAnnotations(read_only_hint=...)`.
- **One tool layer** (`app/agent/tools.py`) used by both the in-app agent and the MCP server, so the
  rules live in one place and in code.
- **Approval**: a table `agent_actions` (PENDING → APPROVED/REJECTED). Chosen over SDK interruptions
  because it also works for MCP clients and survives restarts; the model simply has no way to approve.
- **Logging**: `agent_runs` + `agent_tool_calls` (migration `0005_ticket_agent`); log lines without text.
- **Tests**: scripted fake model (`tests/fake_agent_model.py`), in-process MCP client (`mcp.Client(server)`).
- **Evaluation**: `eval/agent_scenarios.py` – fresh demo DB, 8 scenarios, CSV + summary.
- **Out of scope**: UI page for the assistant (API + Swagger for now), streaming answers, PII masking of
  questions (questions are not stored).
