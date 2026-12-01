# AGENTS.md – Ticket Desk

Support-ticket app: FastAPI API (`backend/`) + React UI (`frontend/`) + Playwright test (`e2e/`).
Employees raise tickets, agents handle them; every ticket has an SLA due date.
Full map: `docs/architecture.md`. Feature specs: `specs/NNN-*/` (Spec Kit).

## Architecture map
- `backend/app/main.py` – app, CORS, routers, Problem Details error handlers
- `backend/app/config.py` – settings from env / `backend/.env` (never hard-code secrets)
- `backend/app/models.py` – User (EMPLOYEE/AGENT), Ticket (`due_at`), Comment
- `backend/app/schemas.py` – Pydantic in/out; datetimes returned as UTC `Z`
- `backend/app/security.py` – Argon2id passwords, JWT create/decode (HS256)
- `backend/app/deps.py` – **auth gate**: `get_current_user` (401), `require_agent` (403), `ensure_ticket_access` (403)
- `backend/app/routers/` – `auth` (login `/auth/token`, `/auth/me`), `users`, `tickets`, `comments`, `dashboard` (`/dashboard/sla`)
- `backend/app/sla.py` – SLA rules (pure functions); `app/clock.py` – `get_now()`, the only "now"
- `backend/alembic/versions/` – migrations 0001–0003
- `frontend/src/api/` – `client.ts` (fetch + Bearer token + errors), `session.ts` (token in sessionStorage)
- `frontend/src/hooks/useHashRoute.ts` – routes `#/dashboard`, `#/tickets?overdue=1`, `#/tickets/:id`
- `frontend/src/pages/`, `frontend/src/components/` – screens and UI parts; tokens in `index.css`, styles in `App.css`

## Run
- API: `cd backend; uv sync; uv run alembic upgrade head; uv run uvicorn app.main:app --reload --port 8001`
- UI: `cd frontend; npm install; npm run dev` → http://localhost:5174
- Demo data: `cd backend; uv run python seed.py` (password = `SEED_PASSWORD` in `.env`)

## Test (all must pass before a PR)
- `cd backend; uv run pytest`
- `cd frontend; npm run build; npm run lint`
- `cd e2e; npx playwright test` (own `e2e.db`, ports 8011/5175)
- Scans: `uv run bandit -r app`, `semgrep --config auto`, `uv run pip-audit`, `npm audit`

## Conventions
- Spec first: new features go constitution → spec → plan → tasks → code; tasks cite FR/SC ids.
- Tests first for business rules; use the `clock` fixture, never real time, in tests.
- Authorization is server-side only. Owner comes from the token, role from the DB.
  Employees see only their own tickets; only agents delete.
- Errors are Problem Details. Schema changes need an Alembic migration with a working downgrade.
- SLA: HIGH 1 / MEDIUM 3 / LOW 5 business days, weekends skipped, IST. Don't duplicate the
  rules – call `app/sla.py`.
- Frontend: typed API calls in `src/api/`, no new dependencies without a reason, accessible UI
  (labels, icon + text for status, keyboard usable).
- UI look: load the `frontend-design` skill (`.claude/skills/frontend-design`) and follow `docs/design.md`
  (tokens, due line, red = overdue only) before changing how anything looks.
- Secrets only in `backend/.env` (git-ignored). Never log tokens or passwords.

## Don't
- Don't edit an applied migration – add a new one.
- Don't trust `role`/`created_by` sent by the client.
- Don't commit `.env`, `*.db`, `node_modules/`, `test-results/`.
