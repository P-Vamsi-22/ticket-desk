# Implementation Plan: SLA Tracking

**Branch**: `001-sla-tracking` | **Date**: 2026-11-30 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/001-sla-tracking/spec.md`

## Summary

Add SLA tracking to Ticket Desk. Each ticket gets a stored `due_at` (creation time + 1/3/5 business
days for HIGH/MEDIUM/LOW, weekends skipped, calendar in IST), recalculated when priority changes.
The API adds `due_at` and a computed `is_overdue` to every ticket, an `overdue` list filter and a
`GET /dashboard/sla` summary (open, overdue, due today, overdue by priority) that respects the Day 12
access rules. The React UI is redesigned around a sidebar layout with a new Dashboard page, a Due
column and Overdue badges. All SLA rules live in one pure module (`app/sla.py`) that is unit-tested
with an injectable clock; one Playwright test covers login → dashboard → overdue list.

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript 7 / React 19 (frontend)

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, Pydantic 2 (backend); Vite 8 (frontend);
new dev-only dependency `@playwright/test` (E2E, required by the mini-project)

**Storage**: SQLite (`backend/ticket.db`), schema via Alembic; new migration `0003_sla_due_at`

**Testing**: pytest (unit + API, in-memory SQLite), Playwright (E2E, separate `e2e.db`)

**Target Platform**: Local dev on Windows 11; API on :8001, UI on :5174

**Project Type**: Web application (backend + frontend monorepo)

**Performance Goals**: Dashboard summary < 200 ms for 10k tickets (4 COUNT queries on an indexed
column)

**Constraints**: No new runtime dependency; IST has no daylight saving, so a fixed UTC+05:30
offset is used instead of the tz database (Windows Python has no tz database without `tzdata`)

**Scale/Scope**: < 10k tickets, ~10 users; 1 new endpoint, 2 changed endpoints, 1 new page

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Result |
| --- | --- | --- |
| I. Spec First | spec.md written and reviewed before code; tasks will cite FR/US ids | PASS |
| II. Secure by Default | `/dashboard/sla` and the `overdue` filter require a JWT (401) and reuse the employee/agent scoping; no client-supplied owner or due date | PASS |
| III. Tests Prove Behaviour | Unit tests for every spec example incl. weekends and the "due exactly now" boundary; API tests incl. 401/403/422; one Playwright E2E | PASS |
| IV. Clear API Contracts | `due_at`/`is_overdue` computed only in the backend; Problem Details unchanged; migration has a downgrade; datetimes returned as explicit UTC | PASS |
| V. Simple, Accessible UI | HTTP only via `src/api/`; loading/empty/error states on the dashboard; Overdue shown as text + icon, not colour alone; no new runtime UI dependency | PASS |

Post-design re-check (after Phase 1): PASS — no violations, Complexity Tracking empty.

## Project Structure

### Documentation (this feature)

```text
specs/001-sla-tracking/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R1–R7
├── data-model.md        # Ticket.due_at, SLA policy, summary
├── quickstart.md        # how to run and verify
├── contracts/
│   └── api.md           # changed + new endpoints
├── checklists/
│   └── requirements.md
└── tasks.md             # created by /speckit-tasks
```

### Source Code (repository root)

```text
backend/
├── alembic/versions/0003_sla_due_at.py     # new: due_at column + backfill
├── app/
│   ├── sla.py                               # new: SLA policy, due date, overdue, day bounds
│   ├── clock.py                             # new: get_now() dependency (UTC), overridable in tests
│   ├── models.py                            # Ticket.due_at
│   ├── schemas.py                           # TicketOut.due_at/is_overdue, SlaSummary, UTC datetimes
│   ├── database.py                          # DATABASE_URL from env (for the E2E database)
│   └── routers/
│       ├── tickets.py                       # set/recalc due_at, ?overdue= filter
│       └── dashboard.py                     # new: GET /dashboard/sla
├── seed.py                                  # seeds due_at; adds a few overdue tickets
├── seed_e2e.py                              # new: fixed data for Playwright
└── tests/
    ├── test_sla.py                          # new: unit tests (pure functions)
    ├── test_sla_api.py                      # new: API tests
    └── test_authz.py                        # + /dashboard/sla rows

frontend/
├── src/
│   ├── api/dashboard.ts                     # new
│   ├── api/tickets.ts                       # overdue filter
│   ├── types/ticket.ts                      # due_at, is_overdue, SlaSummary
│   ├── components/Layout.tsx, Sidebar.tsx   # new: redesigned shell
│   ├── components/StatCard.tsx, DueCell.tsx, OverdueBadge.tsx   # new
│   ├── pages/DashboardPage.tsx              # new
│   ├── pages/TicketListPage.tsx, TicketDetailPage.tsx           # due + overdue
│   └── hooks/useHashRoute.ts                # #/dashboard, #/tickets?overdue=1
└── App.css / index.css                      # redesign tokens

e2e/
├── package.json, playwright.config.ts       # starts backend (e2e.db) + frontend
└── tests/sla.spec.ts                        # login → dashboard → overdue list
```

**Structure Decision**: Web application layout (`backend/` + `frontend/`) already in the repo, plus a
root `e2e/` package so Playwright can start both servers. SLA logic is isolated in `app/sla.py` so it
can be unit-tested without the database or HTTP.

## Complexity Tracking

No constitution violations to justify.
