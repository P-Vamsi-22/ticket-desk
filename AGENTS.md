# AGENTS.md – Ticket Desk

Support-ticket app: FastAPI API (`backend/`) + React UI (`frontend/`) + Playwright test (`e2e/`).
Employees raise tickets, agents handle them; every ticket has an SLA due date and an AI triage suggestion.
Full map: `docs/architecture.md`. Feature specs: `specs/NNN-*/` (Spec Kit).

## Architecture map
- `backend/app/main.py` – app, CORS, routers, Problem Details error handlers
- `backend/app/config.py` – settings from env / `backend/.env` (never hard-code secrets)
- `backend/app/models.py` – User (EMPLOYEE/AGENT), Ticket (`due_at`, `category`), Comment, TriageSuggestion
- `backend/app/schemas.py` – Pydantic in/out; datetimes returned as UTC `Z`
- `backend/app/security.py` – Argon2id passwords, JWT create/decode (HS256)
- `backend/app/deps.py` – **auth gate**: `get_current_user` (401), `require_agent` (403), `ensure_ticket_access` (403)
- `backend/app/routers/` – `auth` (login `/auth/token`, `/auth/me`), `users`, `tickets`, `comments`, `dashboard` (`/dashboard/sla`), `triage`, `agent`
- `backend/app/sla.py` – SLA rules (pure functions); `app/clock.py` – `get_now()`, the only "now"
- `backend/app/llm.py` – **the only place that calls an LLM** (Gemini client, keyword fake, `get_llm()`)
- `backend/app/triage/` – PII masking, prompt building, output schema, retry/fallback service
- `backend/prompts/triage_v1.md` – the triage prompt (versioned; bump the version when it changes)
- `backend/app/kb/` – similar resolved tickets: embedder, Chroma store, service (`python -m app.kb.reindex`)
- `backend/app/agent/` – ticket assistant: `tools.py` (scope + approval rules), `runner.py` (agent loop), `mcp_server.py`
- `backend/app/observability.py` – JSON logs, OpenTelemetry traces (`llm_span` around every AI call), request metrics
- `backend/app/routers/ops.py` – `/ops/summary`: errors, latency, LLM cost per day (agents)
- `backend/alembic/versions/` – migrations 0001–0006
- `frontend/src/api/` – `client.ts` (fetch + Bearer token + errors + streaming), `session.ts` (token in sessionStorage)
- `frontend/src/hooks/useHashRoute.ts` – routes `#/dashboard`, `#/tickets?overdue=1`, `#/tickets/:id`
- `frontend/src/pages/`, `frontend/src/components/` – screens and UI parts; tokens in `index.css`, styles in `App.css`

## Run
- API: `cd backend; uv sync; uv run alembic upgrade head; uv run uvicorn app.main:app --reload --port 8001`
- UI: `cd frontend; npm install; npm run dev` → http://localhost:5174
- Demo data: `cd backend; uv run python seed.py` (password = `SEED_PASSWORD` in `.env`)
- AI: `GEMINI_API_KEY` + `GEMINI_MODEL` in `backend/.env`; `LLM_PROVIDER=fake` runs offline
- Docker: `docker compose up --build -d` (web :8080, api :8001, Jaeger :16686) – see `docs/runbook.md`

## Test (all must pass before a PR)
- `cd backend; uv run ruff check .; uv run pytest` (always uses the fake LLM – never the network)
- `cd frontend; npm run build; npm run lint`
- `cd e2e; npx playwright test` (own `e2e.db`, ports 8011/5175, fake LLM)
- AI quality: `cd backend; uv run python eval/run_eval.py` (real model, 20 tickets)
- Scans: `uv run bandit -r app`, `semgrep --config auto`, `uv run pip-audit`, `npm audit`

## Conventions
- Spec first: new features go constitution → spec → plan → tasks → code; tasks cite FR/SC ids.
- Tests first for business rules; use the `clock` fixture, never real time, in tests.
- Authorization is server-side only. Owner comes from the token, role from the DB.
  Employees see only their own tickets; only agents delete, triage existing tickets and read the AI log.
  Agent/MCP tools: read-only except `add_comment`, which only drafts – a person approves via `/agent/actions/{id}/approve`.
- Errors are Problem Details. Schema changes need an Alembic migration with a working downgrade.
- SLA: HIGH 1 / MEDIUM 3 / LOW 5 business days, weekends skipped, IST. Call `app/sla.py`.
- AI: mask PII before sending, validate output with `TriageResult`, retry once, then fall back to
  manual triage; AI only suggests – a person saves. Never log ticket text or keys.
- Every new AI call goes inside `observability.llm_span(...)` and records tokens with `record_usage`.
- CI must stay green; add a migration + test with every schema change (CI runs migrations on a fresh DB).
- UI look: load the `frontend-design` skill and follow `docs/design.md` before changing how anything looks.
- Secrets only in `backend/.env` (git-ignored). Never log tokens, passwords or API keys.

## Don't
- Don't edit an applied migration – add a new one.
- Don't trust `role`/`created_by` sent by the client, or AI output that fails validation.
- Don't commit `.env`, `*.db`, `node_modules/`, `test-results/`.
