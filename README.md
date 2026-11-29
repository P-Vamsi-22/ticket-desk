# Ticket Desk

Support-ticket app: FastAPI backend + React frontend in one repo (FS05 Day 13).
Built from the Day 10–12 ticket-api and ticket-ui (login, employee/agent roles, authZ tests).

| Folder | What | Run |
| --- | --- | --- |
| `backend/` | FastAPI + SQLAlchemy + Alembic, JWT login, roles | `cd backend` → `uv sync` → `uv run uvicorn app.main:app --reload --port 8001` |
| `frontend/` | React 19 + Vite + TypeScript | `cd frontend` → `npm install` → `npm run dev` (port 5174) |

Tests: `cd backend && uv run pytest` · `cd frontend && npm run build && npm run lint`

Secrets: `backend/.env` (copy from `backend/.env.example`) — never committed.
