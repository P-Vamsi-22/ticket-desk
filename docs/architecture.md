# Ticket Desk – Architecture

Support-ticket app. Employees raise tickets, agents work on them, every ticket has an SLA due
date. One repo, three parts: `backend/` (API), `frontend/` (UI), `e2e/` (browser test).

```
Browser (React UI :5174) --fetch + Bearer JWT--> FastAPI (:8001) --SQLAlchemy--> SQLite (ticket.db)
```

## 1. Backend – `backend/` (FastAPI, SQLAlchemy 2, Alembic, Python 3.13, uv)

| File | Job |
| --- | --- |
| `app/main.py` | Creates the app, CORS (`config.CORS_ORIGINS`), includes routers, turns every error into Problem Details (`application/problem+json`) |
| `app/config.py` | Reads settings from env / `backend/.env`; refuses to start if `JWT_SECRET` < 32 chars |
| `app/database.py` | Engine + `get_db()` session dependency; `DATABASE_URL` env (default `sqlite:///./ticket.db`) |
| `app/models.py` | `User` (role EMPLOYEE/AGENT, Argon2 `password_hash`), `Ticket` (status, priority, `created_by`, `created_at`, `due_at`), `Comment` |
| `app/schemas.py` | Pydantic in/out models; datetimes sent as UTC with `Z` (`UtcDatetime`) |
| `app/security.py` | Argon2id hash/verify, JWT create/decode (HS256, `sub`/`exp`/`iat` required) |
| `app/deps.py` | `get_current_user` (401), `require_agent` (403), `ensure_ticket_access` (403 if not owner and not agent) |
| `app/sla.py` | Pure SLA rules: `compute_due_at`, `is_overdue`, `end_of_ist_day` |
| `app/clock.py` | `get_now()` – the only source of "now"; tests replace it with a frozen clock |
| `app/routers/*.py` | HTTP endpoints (below) |
| `alembic/versions/` | 0001 initial, 0002 auth (users + password/role), 0003 `due_at` + backfill |

### Endpoints

| Method + path | Who | Notes |
| --- | --- | --- |
| `POST /auth/token` | anyone | OAuth2 password form (`username` = email); 5 failures → 429 for 5 min |
| `GET /auth/me` | logged in | current user |
| `POST /users` | anyone | sign-up, always EMPLOYEE (agents only via `seed.py`) |
| `GET /users/{id}` | self or agent | |
| `GET /tickets` | logged in | employees see only their own; filters `status`, `priority`, `overdue`; paged |
| `POST /tickets` | logged in | owner = token user; server sets `created_at` and `due_at` |
| `GET/PATCH /tickets/{id}` | owner or agent | PATCH priority → `due_at` recalculated |
| `DELETE /tickets/{id}` | agent only | |
| `GET/POST /tickets/{id}/comments` | owner or agent | |
| `GET /dashboard/sla` | logged in | open, overdue, due_today, overdue_by_priority (scoped like the list) |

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

## 2. Frontend – `frontend/` (React 19, Vite, TypeScript, no router library)

| Folder | Job |
| --- | --- |
| `src/api/` | `client.ts` (fetch wrapper, token, Problem Details errors), `auth.ts`, `tickets.ts`, `comments.ts`, `dashboard.ts`, `users.ts` (names), `session.ts` |
| `src/hooks/` | `useHashRoute` (`#/dashboard`, `#/tickets?overdue=1`, `#/tickets/:id`, `#/tickets/new`), `useSession` |
| `src/pages/` | Login, Dashboard, TicketList, TicketDetail, TicketCreate |
| `src/components/` | Layout + TopBar, DueLine (dashboard), SlaPicture (login), TicketTable, TicketFilters, StatCard, DueCell, OverdueBadge, Priority/Status marks, PersonName, Pagination, forms |
| `src/types/` | TypeScript shapes matching the API (`ticket.ts`, `auth.ts`) |
| `src/App.css`, `src/index.css` | All styles; tokens in `index.css` (light + dark). Design plan: `docs/design.md` |
| `src/utils/` | `format.ts` (dates, "due in", "overdue by"), `istCalendar.ts` (IST days for the due line – display only) |

API base URL comes from `VITE_API_URL` (`frontend/.env`, default `http://localhost:8001`).

## 3. Tests

| Where | What | Run |
| --- | --- | --- |
| `backend/tests/` | pytest: unit (`test_sla.py`), API, auth, authZ matrix (`test_authz.py`); `conftest.py` gives an in-memory DB and a frozen `clock` | `cd backend && uv run pytest` |
| `e2e/tests/sla.spec.ts` | Playwright: login → dashboard → Overdue → ticket; own `e2e.db`, API :8011, UI :5175 | `cd e2e && npx playwright test` |
| `frontend/` | type check + lint | `npm run build && npm run lint` |

## 4. How we build features (Spec Kit)

`.specify/memory/constitution.md` → `specs/NNN-name/spec.md` → `plan.md` → `tasks.md` → code.
Every task cites a requirement id (FR-/SC-). Spec Kit command files: `.claude/skills/speckit-*`.
