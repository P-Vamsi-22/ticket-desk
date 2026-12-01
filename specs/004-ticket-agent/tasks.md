# Tasks: 004 Ticket assistant agent

- [X] T001 Install `mcp` 2.3.0 and `openai-agents` 0.26.2 (uv)
- [X] T002 Models + migration `0005_ticket_agent`: agent_runs, agent_tool_calls, agent_actions (FR-004, FR-006)
- [X] T003 Tests first: tool scope, not-found for others' tickets, untrusted text, draft-only writes, approval rules, logging (`tests/test_agent_tools.py`)
- [X] T004 `app/agent/tools.py` – 3 tools + approve/reject (FR-001..FR-005)
- [X] T005 Prompt `prompts/ticket_agent_v1.md` (FR-005)
- [X] T006 Tests first: loop, approval via API, injection, max steps, fallback (`tests/test_agent_api.py`, `tests/fake_agent_model.py`)
- [X] T007 `app/agent/runner.py` – Agents SDK + Gemini, max 6 turns, fallback (FR-006..FR-008)
- [X] T008 `app/routers/agent.py` + schemas + router in `main.py` (FR-010)
- [X] T009 Tests first: MCP tools listed with hints, callable, draft-only, schema validation (`tests/test_mcp_server.py`)
- [X] T010 `app/agent/mcp_server.py` (FR-009); `TICKET_MCP_USER` in `.env.example`
- [X] T011 Practice scripts `scripts/day15/01..05`
- [X] T012 Evaluation `eval/agent_scenarios.py` (SC-001, SC-002)
- [X] T013 AGENTS.md + docs/architecture.md
- [ ] T014 Run evaluation with the real model; MCP Inspector + Claude Desktop check (SC-004)
