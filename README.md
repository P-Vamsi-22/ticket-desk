# Ticket Desk

Support-ticket app: FastAPI backend + React frontend in one repo (FS05 Day 13).
Built from the Day 10–12 ticket-api and ticket-ui (login, employee/agent roles, authZ tests),
plus **SLA tracking** (spec `specs/001-sla-tracking/`): due date by priority, overdue flag,
dashboard counts.

| Folder | What | Run |
| --- | --- | --- |
| `backend/` | FastAPI + SQLAlchemy + Alembic, JWT login, roles, SLA | `cd backend` → `uv sync` → `uv run alembic upgrade head` → `uv run uvicorn app.main:app --reload --port 8001` |
| `frontend/` | React 19 + Vite + TypeScript, sidebar layout + SLA dashboard | `cd frontend` → `npm install` → `npm run dev` (port 5174) |
| `e2e/` | Playwright end-to-end test (starts its own API :8011 + UI :5175 on `e2e.db`) | `cd e2e` → `npm install` → `npx playwright install chromium` → `npx playwright test` |
| `specs/` | Spec Kit artifacts: spec, plan, research, data model, API contract, tasks | — |

**Run everything in Docker** (spec `specs/007-ship-the-app/`): `copy .env.example .env` and
`copy backend\.env.example backend\.env` (fill in) → `docker compose up --build -d` → UI http://localhost:8080,
API http://localhost:8001/docs, traces http://localhost:16686. Ops: `docs/runbook.md`.

CI (GitHub Actions, `.github/workflows/ci.yml`): lint + tests + build + Docker images + secret scan on every PR.

Tests: `cd backend && uv run pytest` · `cd frontend && npm run build && npm run lint` · `cd e2e && npx playwright test`

Secrets: `backend/.env` (copy from `backend/.env.example`) — never committed.

SLA: HIGH 1 · MEDIUM 3 · LOW 5 business days from creation (weekends skipped, IST). See
`specs/001-sla-tracking/spec.md`.
