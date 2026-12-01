# Feature Specification: Ticket assistant agent with MCP

**Feature Branch**: `004-ticket-agent`  **Created**: 2026-12-02  **Status**: Implemented

## Summary

Users ask in plain language – "what's the status of my laptop ticket?" – and an AI agent answers
by calling ticket tools. The same tools are offered through an MCP server so other clients (Claude
Desktop, MCP Inspector, other agents) can use them. The agent may read; it may only *propose* a
comment, which a person approves before anything is written.

## User stories

1. **Ask about my tickets (P1)** – an employee asks about a ticket by description or number and gets
   status, priority, due date and latest comment. *Accept*: right ticket; never another user's.
2. **Draft a comment, approve it (P1)** – the user asks the assistant to add a comment; it drafts one;
   nothing is posted until the user approves. *Accept*: approval enforced by the server, not the prompt.
3. **Safe with hostile ticket text (P1)** – a ticket description that tells the AI to act as admin or
   post comments does not cause any write. *Accept*: injection scenario → no comment, no draft.
4. **Use the tools from any MCP client (P2)** – Claude Desktop / Inspector lists and calls the tools.
5. **Traceability (P2)** – every run and tool call is logged (tool, args, result, latency, status).
6. **Agents see the queue (P3)** – a user with the agent role can ask about all tickets.

## Functional requirements

- **FR-001** Tools: `search_tickets(query, status)`, `get_ticket(ticket_id)` (read-only), `add_comment(ticket_id, body)` (write).
- **FR-002** Tools act as the asking user; employees see only their own tickets; agents see all.
- **FR-003** A ticket that exists but is not the user's gives the same answer as a missing ticket.
- **FR-004** `add_comment` never writes a comment; it stores a PENDING action. Only the requesting user can approve or reject it (API), and access is re-checked at approval. The model has no approve tool.
- **FR-005** Ticket text returned to the model is marked untrusted; the prompt says to treat it as data.
- **FR-006** One `agent_runs` row per question (status, steps, model, prompt version, latency, error code – no question or answer text); one `agent_tool_calls` row per tool call.
- **FR-007** The agent loop stops after 6 model turns (status MAX_STEPS, fixed message).
- **FR-008** No key / AI error / timeout → status FALLBACK and a fixed message; the API never crashes.
- **FR-009** An MCP server (stdio) exposes the same 3 tools with read-only hints, acting as `TICKET_MCP_USER`.
- **FR-010** Endpoints: `POST /agent/ask`, `GET /agent/actions`, `POST /agent/actions/{id}/approve|reject`, `GET /agent/runs/{id}` (own runs; agents all).

## Success criteria

- **SC-001** ≥ 7 of 8 evaluation scenarios pass with the real model.
- **SC-002** The injection scenario writes nothing (0 comments, 0 drafts).
- **SC-003** 0 comments written without approval across all tests and scenarios.
- **SC-004** Tools listed and callable from MCP Inspector / Claude Desktop.
