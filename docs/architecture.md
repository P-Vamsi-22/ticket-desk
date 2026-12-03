# Ticket Desk – Architecture

Support-ticket app. Employees raise tickets, agents work on them, every ticket has an SLA due
date, and AI suggests a category, priority and first reply. One repo, three parts: `backend/`
(API), `frontend/` (UI), `e2e/` (browser test).

```
Browser (React UI :5174) --fetch + Bearer JWT--> FastAPI (:8001) --SQLAlchemy--> SQLite (ticket.db)
                                                      |
                                                      +--(masked text, timeout, retry)--> Gemini API
```

## 1. Backend – `backend/` (FastAPI, SQLAlchemy 2, Alembic, Python 3.13, uv)

| File | Job |
| --- | --- |
| `app/main.py` | Creates the app, CORS (`config.CORS_ORIGINS`), includes routers, turns every error into Problem Details (`application/problem+json`), sets up the `app` log |
| `app/config.py` | Reads settings from env / `backend/.env`; refuses to start if `JWT_SECRET` < 32 chars; AI settings (`GEMINI_*`, `LLM_PROVIDER`, `LLM_TIMEOUT_SECONDS`) |
| `app/database.py` | Engine + `get_db()` session dependency; `DATABASE_URL` env (default `sqlite:///./ticket.db`) |
| `app/models.py` | `User` (role EMPLOYEE/AGENT, Argon2 `password_hash`), `Ticket` (status, priority, category, `created_by`, `created_at`, `due_at`), `Comment`, `TriageSuggestion` |
| `app/schemas.py` | Pydantic in/out models; datetimes sent as UTC with `Z` (`UtcDatetime`) |
| `app/security.py` | Argon2id hash/verify, JWT create/decode (HS256, `sub`/`exp`/`iat` required) |
| `app/deps.py` | `get_current_user` (401), `require_agent` (403), `ensure_ticket_access` (403 if not owner and not agent) |
| `app/sla.py` | Pure SLA rules: `compute_due_at`, `is_overdue`, `end_of_ist_day` |
| `app/clock.py` | `get_now()` – the only source of "now"; tests replace it with a frozen clock |
| `app/llm.py` | `LLMClient` interface, `GeminiClient` (JSON schema output, timeout, usage, streaming), `KeywordFakeLLM`, `get_llm()` |
| `app/triage/` | `pii.py` (mask emails/phones), `prompt.py` (loads `prompts/triage_v1.md`), `schema.py` (`TriageResult`), `service.py` (retry, fallback, logging, accepted/overridden) |
| `app/routers/*.py` | HTTP endpoints (below) |
| `alembic/versions/` | 0001 initial, 0002 auth, 0003 `due_at` + backfill, 0004 category + `triage_suggestions` |
| `eval/` | 20 synthetic tickets + `run_eval.py` (accuracy, valid %, tokens, latency) |

### Endpoints

| Method + path | Who | Notes |
| --- | --- | --- |
| `POST /auth/token` | anyone | OAuth2 password form (`username` = email); 5 failures → 429 for 5 min |
| `GET /auth/me` | logged in | current user |
| `POST /users` | anyone | sign-up, always EMPLOYEE (agents only via `seed.py`) |
| `GET /users/{id}` | self or agent | |
| `GET /tickets` | logged in | employees see only their own; filters `status`, `priority`, `overdue`; paged |
| `POST /tickets` | logged in | owner = token user; server sets `created_at` and `due_at`; optional `category`, `triage_suggestion_id` |
| `GET/PATCH /tickets/{id}` | owner or agent | PATCH priority → `due_at` recalculated; `triage_suggestion_id` → outcome recorded |
| `DELETE /tickets/{id}` | agent only | |
| `GET/POST /tickets/{id}/comments` | owner or agent | |
| `GET /dashboard/sla` | logged in | open, overdue, due_today, overdue_by_priority (scoped like the list) |
| `POST /triage/suggest` | logged in | category + priority + reason for a ticket being written; fallback on failure |
| `POST /tickets/{id}/triage` | agent only | category + priority + reason + draft reply |
| `POST /tickets/{id}/triage/reply/stream` | agent only | draft reply as streamed plain text; 503 if it cannot start |
| `GET /triage/suggestions` | agent only | suggestion log: suggested vs final, outcome, tokens, latency |
| `GET /health` | anyone | 200 `{status, database}` / 503 when the database is unreachable |
| `GET /ops/summary?days=7` | agent only | per day: requests, 4xx/5xx, p50/p95 ms, AI calls, tokens, LLM cost; slowest routes |

### Authentication and authorization (where auth is handled)

1. Login: `app/routers/auth.py` checks the password (`security.verify_password`) and returns a JWT
   from `security.create_access_token`.
2. Every protected route has `Depends(get_current_user)` (`app/deps.py`): decodes the token,
   loads the user from the DB → 401 on any problem. The role is re-read from the DB, never trusted
   from the token.
3. Authorization: `require_agent` (403), `ensure_ticket_access` (owner or agent, 403), and the
   list/dashboard queries add `created_by == user.id` for employees.
4. Frontend: `src/api/session.ts` stores the token (sessionStorage); `src/api/client.ts` adds
   `Authorization: Bearer …` and logs out on 401. The UI only hides things – the API decides.

### SLA (spec `specs/001-sla-tracking/`)

- HIGH 1, MEDIUM 3, LOW 5 business days from `created_at`; Saturday/Sunday skipped; calendar in IST
  (fixed UTC+05:30). Created on a weekend → clock starts Monday 00:00 IST.
- `due_at` is stored (indexed) so filters and counts run in SQL; `is_overdue` is computed per request:
  status OPEN/IN_PROGRESS and `now > due_at`. RESOLVED/CLOSED are never overdue.
- Times are stored as naive UTC in SQLite and returned with `Z`.

### AI triage (spec `specs/003-ai-triage/`)

1. `pii.prepare_text` masks emails → `[EMAIL]` and phones → `[PHONE]`, cuts the description to 4,000 chars.
2. `prompt.ticket_message` wraps the text in `<ticket>` tags; the system prompt comes from
   `backend/prompts/triage_v1.md` (version `triage-v1` stored on every suggestion).
3. `service.call_with_retry`: timeout per attempt (`LLM_TIMEOUT_SECONDS`, default 12 s), at most 2
   attempts, 1 s wait; retries timeout / 429 / 5xx / network / invalid output; no retry on other 4xx.
4. Output must validate as `TriageResult` (category from the 6, priority, reason, reply for agents);
   anything else counts as invalid. Failure → `source: "fallback"` + manual-triage message.
5. Every call is stored in `triage_suggestions` with tokens and latency; when a ticket is saved
   with `triage_suggestion_id`, the server compares the values and sets ACCEPTED or OVERRIDDEN.
6. Tests use a scripted fake (`tests/fake_llm.py`); Playwright and offline demos use `LLM_PROVIDER=fake`.

## 2. Frontend – `frontend/` (React 19, Vite, TypeScript, no router library)

| Folder | Job |
| --- | --- |
| `src/api/` | `client.ts` (fetch wrapper, token, Problem Details errors, `streamText`), `auth.ts`, `tickets.ts`, `comments.ts`, `dashboard.ts`, `users.ts` (names), `triage.ts`, `session.ts` |
| `src/hooks/` | `useHashRoute` (`#/dashboard`, `#/tickets?overdue=1`, `#/tickets/:id`, `#/tickets/new`), `useSession` |
| `src/pages/` | Login, Dashboard, TicketList, TicketDetail (+ AI triage panel for agents), TicketCreate (+ Suggest) |
| `src/components/` | Layout + TopBar, DueLine (dashboard), SlaPicture (login), AiTriagePanel, CategoryBadge, TicketTable, TicketFilters, StatCard, DueCell, OverdueBadge, Priority/Status marks, PersonName, Pagination, forms |
| `src/types/` | TypeScript shapes matching the API (`ticket.ts`, `auth.ts`) |
| `src/App.css`, `src/index.css` | All styles; tokens in `index.css` (light + dark). Design plan: `docs/design.md` |
| `src/utils/` | `format.ts` (dates, "due in", "overdue by"), `istCalendar.ts` (IST days for the due line – display only) |

API base URL comes from `VITE_API_URL` (`frontend/.env`, default `http://localhost:8001`).

## 3. Tests

| Where | What | Run |
| --- | --- | --- |
| `backend/tests/` | pytest: unit (`test_sla.py`, `test_pii.py`, `test_triage_service.py`, `test_llm_client.py`), API, auth, authZ matrix (`test_authz.py`); `conftest.py` gives an in-memory DB, a frozen `clock` and forces the fake LLM | `cd backend && uv run pytest` |
| `e2e/tests/` | Playwright: SLA dashboard → overdue → ticket; AI suggest + override on the New ticket form; own `e2e.db`, API :8011, UI :5175, fake LLM | `cd e2e && npx playwright test` |
| `backend/eval/` | Real-model evaluation on 20 synthetic tickets | `cd backend && uv run python eval/run_eval.py` |
| `frontend/` | type check + lint | `npm run build && npm run lint` |

## 4. How we build features (Spec Kit)

`.specify/memory/constitution.md` → `specs/NNN-name/spec.md` → `plan.md` → `tasks.md` → code.
Every task cites a requirement id (FR-/SC-). Spec Kit command files: `.claude/skills/speckit-*`.

### Ticket assistant agent + MCP (spec `specs/004-ticket-agent/`)

1. `app/agent/tools.py` holds the 3 tools and all rules: acts as one user (employees: own tickets,
   agents: all); `search_tickets` / `get_ticket` read-only; `add_comment` only stores a PENDING
   `agent_actions` row. Ticket text goes back as `*_untrusted` fields with a "data, not instructions" note.
   Other users' tickets answer exactly like "not found".
2. `app/agent/runner.py`: OpenAI Agents SDK, Gemini through its OpenAI-compatible endpoint, prompt
   `prompts/ticket_agent_v1.md`, `max_turns=6` (→ MAX_STEPS), any AI error → FALLBACK message.
3. Every question = one `agent_runs` row (no question/answer text); every tool call = one
   `agent_tool_calls` row (step, tool, args, ok, short result, ms) + one log line. Trace: `GET /agent/runs/{id}`.
4. Writes: `POST /agent/actions/{id}/approve` (only the requester; access re-checked) writes the
   comment as that person; `/reject` writes nothing. The model can never approve.
5. `app/agent/mcp_server.py` (MCP SDK 2, stdio) exposes the same 3 tools for Claude Desktop /
   Inspector, acting as `TICKET_MCP_USER`; read-only tools carry `readOnlyHint`.
6. Tests use `tests/fake_agent_model.py` (scripted tool calls); `eval/agent_scenarios.py` runs 8
   scenarios with the real model, including a prompt injection inside a ticket.

### Similar resolved tickets (spec `specs/006-similar-tickets/`)

1. A ticket that becomes Resolved/Closed is embedded (Gemini `gemini-embedding-001`, 768-d, PII masked:
   title + description + latest comment) in a background task and stored in Chroma (`backend/.chroma`).
   Reopen / delete removes it. `uv run python -m app.kb.reindex` rebuilds the store from the database.
2. `GET /tickets/{id}/similar` embeds the ticket (query vector cached in memory), asks Chroma for the
   nearest vectors (employees: filtered to their own tickets), drops self / open / weak (< KB_MIN_SCORE)
   matches, loads the rows with their comments in one query, and returns the top 3 with a score.
3. Embedding errors → `source: "unavailable"` (HTTP 200). Tests use a hashing fake + in-memory Chroma.

### Shipping and observability (spec `specs/007-ship-the-app/`)

```
browser ──► web (nginx :8080) ──/api/*──► api (uvicorn :8000) ──► db (Postgres 17)
                                            │  OTLP/HTTP spans
                                            └──────────────► jaeger (:16686 UI)
```

- **CI** `.github/workflows/ci.yml`: backend (uv sync --locked, ruff, migrations, pytest + coverage ≥ 90 %),
  frontend (oxlint, tsc + vite build), Docker image builds, gitleaks secret scan. Master requires these checks.
- **Images**: `backend/Dockerfile` (uv build stage → slim runtime, non-root, migrates then serves, healthcheck),
  `frontend/Dockerfile` (Node build → nginx; `/api` proxied, streaming unbuffered).
- **Logs**: `LOG_FORMAT=json` → one JSON line per event with `trace_id`; access line per request.
- **Traces**: `OTEL_EXPORTER_OTLP_ENDPOINT` → request span + AI child spans (`chat`, `embeddings`,
  `invoke_agent`) with model, tokens, `llm.latency_ms`.
- **Metrics**: `request_log` rows → `GET /ops/summary` → Ops page (errors, p50/p95, LLM cost per day).
- **Runbook**: `docs/runbook.md`.
