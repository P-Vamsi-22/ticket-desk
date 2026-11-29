---

description: "Task list for SLA tracking"
---

# Tasks: SLA Tracking

**Input**: Design documents from `/specs/001-sla-tracking/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: Requested — the constitution (Principle III) and the mini-project require unit, API and
one Playwright E2E test. Test tasks come first in each story and must fail before implementation.

**Organization**: Tasks are grouped by user story. Every task cites the spec requirement(s) it
implements in `(…)` so each task traces to the spec.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1, US2, US3 from spec.md
- Paths follow plan.md: `backend/app/`, `backend/tests/`, `frontend/src/`, `e2e/`

## Phase 1: Setup (Shared Infrastructure)

**Purpose**: Test and runtime plumbing the feature needs

- [ ] T001 Create the Playwright package (`@playwright/test`, Chromium) with a `webServer` config that starts the API on an `e2e.db` and the Vite dev server in e2e/package.json and e2e/playwright.config.ts (SC-002; research R7)
- [ ] T002 [P] Read `DATABASE_URL` from the environment (default `sqlite:///./ticket.db`) in backend/app/database.py (research R7)
- [ ] T003 [P] Add a UTC `get_now()` dependency that tests can override in backend/app/clock.py (FR-005; research R4)

---

## Phase 2: Foundational (Blocking Prerequisites)

**Purpose**: The SLA rules and the stored due date that every story uses

**⚠️ CRITICAL**: No user story work can begin until this phase is complete

- [ ] T004 Write unit tests for every User Story 1 example (Wed/Fri/Thu/Mon creation, Saturday start, all three priorities), "due exactly now is not overdue", RESOLVED/CLOSED never overdue, and end-of-day in IST in backend/tests/test_sla.py — must fail first (FR-001, FR-002, FR-003, FR-005, SC-001)
- [ ] T005 Implement the SLA policy and pure functions `compute_due_at`, `is_overdue`, `end_of_ist_day` per data-model.md "SLA policy" in backend/app/sla.py (FR-001, FR-002, FR-003, FR-005)
- [ ] T006 Add `due_at` per data-model.md `Ticket.due_at` (indexed) to backend/app/models.py (FR-001)
- [ ] T007 Create migration `0003_sla_due_at` that adds `due_at`, backfills it from `created_at` + `priority`, makes it NOT NULL, indexes it, and drops it on downgrade in backend/alembic/versions/0003_sla_due_at.py (FR-011)
- [ ] T008 Serialize all ticket and comment datetimes as explicit UTC (`Z`) in backend/app/schemas.py (FR-006; research R2)

**Checkpoint**: `uv run pytest tests/test_sla.py` green; `alembic upgrade head` and `downgrade -1` both work

---

## Phase 3: User Story 1 - Due date and overdue flag on every ticket (Priority: P1) 🎯 MVP

**Goal**: Every ticket shows its SLA due date and an Overdue marker when it is late and still open

**Independent Test**: Create tickets of each priority at known times; list and detail show the
expected due date and overdue marker (spec US1 scenarios 1–8)

### Tests for User Story 1 ⚠️

- [ ] T009 [P] [US1] Write API tests: `due_at` set on create for each priority, client-sent `due_at` ignored, recalculated on priority change, `is_overdue` true/false by status and time (clock overridden), reopen keeps the original due date, 401 without token in backend/tests/test_sla_api.py (FR-001, FR-004, FR-005, FR-006, contracts/api.md)

### Implementation for User Story 1

- [ ] T010 [US1] Add `due_at` and `is_overdue` per data-model.md `Ticket.due_at` and `Ticket.is_overdue` to `TicketOut` in backend/app/schemas.py (FR-006)
- [ ] T011 [US1] Set `due_at` on create, recalculate it when `priority` changes, and return `is_overdue` using `get_now()` in backend/app/routers/tickets.py (FR-001, FR-004, FR-005, FR-006)
- [ ] T012 [US1] Seed `due_at` for all tickets and spread creation times so some are overdue in backend/seed.py (FR-011)
- [ ] T013 [P] [US1] Add `due_at` and `is_overdue` to the `Ticket` type in frontend/src/types/ticket.ts (FR-006)
- [ ] T014 [P] [US1] Create `OverdueBadge` (text + icon, not colour alone) and `DueCell` in frontend/src/components/OverdueBadge.tsx and frontend/src/components/DueCell.tsx (FR-007)
- [ ] T015 [US1] Add a Due column with the Overdue badge to the ticket table in frontend/src/components/TicketTable.tsx (FR-007)
- [ ] T016 [US1] Show the due date and Overdue badge on the ticket detail page in frontend/src/pages/TicketDetailPage.tsx (FR-007)

**Checkpoint**: US1 works on its own — due dates and overdue badges visible in list and detail

---

## Phase 4: User Story 2 - Dashboard with SLA counts (Priority: P2)

**Goal**: A dashboard with Open, Overdue, Due today and Overdue by priority, scoped by role

**Independent Test**: With a known set of tickets, the dashboard counts match spec US2 scenario 1
for an agent and scenario 2 for an employee

### Tests for User Story 2 ⚠️

- [ ] T017 [P] [US2] Write API tests for `GET /dashboard/sla`: spec US2 scenario 1 counts, employee sees own only, all-zero case, "due today" boundary at end of IST day in backend/tests/test_sla_api.py (FR-008, FR-009, SC-003)
- [ ] T018 [P] [US2] Add `/dashboard/sla` rows (no token 401, employee 200 own counts, agent 200 all) to the authorization matrix in backend/tests/test_authz.py (FR-009, SC-004)

### Implementation for User Story 2

- [ ] T019 [US2] Add the `SlaSummary` response model per data-model.md `SlaSummary` in backend/app/schemas.py (FR-008)
- [ ] T020 [US2] Implement `GET /dashboard/sla` with role scoping and register the router in backend/app/routers/dashboard.py and backend/app/main.py (FR-008, FR-009)
- [ ] T021 [P] [US2] Add `getSlaSummary()` and the `SlaSummary` type in frontend/src/api/dashboard.ts and frontend/src/types/ticket.ts (FR-008)
- [ ] T022 [US2] Redesign the app shell: sidebar navigation (Dashboard, Tickets, New ticket), user + role, log out, shared layout styles in frontend/src/components/Layout.tsx, frontend/src/components/Sidebar.tsx, frontend/src/App.tsx, frontend/src/App.css, frontend/src/index.css (SC-002)
- [ ] T023 [P] [US2] Create the `StatCard` component in frontend/src/components/StatCard.tsx (FR-008)
- [ ] T024 [US2] Build the Dashboard page (four counts + overdue-by-priority, loading/empty/error states) and make `#/dashboard` the start page after login in frontend/src/pages/DashboardPage.tsx and frontend/src/hooks/useHashRoute.ts (FR-008, SC-002)

**Checkpoint**: US1 and US2 both work independently

---

## Phase 5: User Story 3 - Show only overdue tickets (Priority: P3)

**Goal**: An "Overdue only" list, reachable from the dashboard's Overdue count

**Independent Test**: Turn on "Overdue only"; the list holds exactly the tickets the dashboard
counts as overdue (spec US3 scenarios 1–2)

### Tests for User Story 3 ⚠️

- [ ] T025 [P] [US3] Write API tests for `GET /tickets?overdue=true`: exact set, combined with status/priority filters, pagination total, invalid value 422, employee sees own only in backend/tests/test_sla_api.py (FR-009, FR-010)

### Implementation for User Story 3

- [ ] T026 [US3] Add the `overdue` query filter in backend/app/routers/tickets.py (FR-010)
- [ ] T027 [US3] Add `overdue` to `listTickets`, an "Overdue only" toggle and `#/tickets?overdue=1` routing in frontend/src/api/tickets.ts, frontend/src/components/TicketFilters.tsx, frontend/src/pages/TicketListPage.tsx and frontend/src/hooks/useHashRoute.ts (FR-010)
- [ ] T028 [US3] Link the Overdue stat card to `#/tickets?overdue=1` in frontend/src/pages/DashboardPage.tsx (FR-010, SC-002)

**Checkpoint**: All user stories independently functional

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T029 Create fixed E2E data (one agent, one overdue HIGH, one due later, one RESOLVED) in backend/seed_e2e.py (SC-002, SC-003)
- [ ] T030 Write the Playwright test: log in as agent → dashboard shows Overdue 1 → click it → list shows only the overdue ticket with its badge → open it and see the due date in e2e/tests/sla.spec.ts (US1, US2, US3, SC-002, SC-003)
- [ ] T031 [P] Document the new endpoint, filter and fields in README.md and backend/README.md (FR-008, FR-010)
- [ ] T032 Run backend tests, `npm run build` + `npm run lint`, Playwright, Bandit, Semgrep, pip-audit and npm audit — all green, zero critical/high (constitution II, III)
- [ ] T033 Walk through quickstart.md and record results (SC-001–SC-005)

---

## Dependencies & Execution Order

### Phase Dependencies

- **Setup (Phase 1)**: none
- **Foundational (Phase 2)**: after Setup — blocks all stories (T005 needs T004's failing tests; T007 needs T005 + T006)
- **US1 (Phase 3)**: after Foundational
- **US2 (Phase 4)**: after Foundational; uses `due_at`/`is_overdue` from US1 for consistent counts
- **US3 (Phase 5)**: after US1 (filter) and US2 (T028 links the dashboard card)
- **Polish (Phase 6)**: after all stories

### Within Each User Story

- Tests first and failing → schemas → router → frontend types/api → components → pages

### Parallel Opportunities

- T002, T003 together
- T009 alongside T013, T014 (backend tests vs frontend components)
- T017, T018, T021, T023 together
- T031 alongside T029–T030

## Parallel Example: User Story 1

```text
Task: "T009 API tests in backend/tests/test_sla_api.py"
Task: "T013 Ticket type in frontend/src/types/ticket.ts"
Task: "T014 OverdueBadge + DueCell in frontend/src/components/"
```

## Traceability: spec requirement → tasks

| Requirement | Tasks |
| --- | --- |
| FR-001 due date by priority | T004, T005, T006, T009, T011 |
| FR-002 business days, weekend start | T004, T005 |
| FR-003 IST calendar | T004, T005 |
| FR-004 recalc on priority change | T009, T011 |
| FR-005 overdue rule | T003, T004, T005, T009, T011 |
| FR-006 returned with every ticket | T008, T009, T010, T011, T013 |
| FR-007 shown in list + detail | T014, T015, T016 |
| FR-008 dashboard counts | T017, T019, T020, T021, T023, T024, T031 |
| FR-009 access rules on counts/filter | T017, T018, T020, T025 |
| FR-010 overdue filter + link | T025, T026, T027, T028, T031 |
| FR-011 existing tickets backfilled | T007, T012 |
| SC-001 – SC-005 | T001, T004, T017, T018, T022, T024, T028–T030, T033 |

Every task cites at least one requirement; every requirement has at least one task.

## Implementation Strategy

### MVP First (User Story 1 Only)

1. Phase 1 Setup → Phase 2 Foundational
2. Phase 3 (US1) → validate with quickstart "Due date" and "Overdue" rows
3. Then US2 (dashboard), then US3 (filter), then Polish (E2E + scans)

## Notes

- Commit after each task or logical group, message starting with the task id (e.g. `T005: …`)
- Verify tests fail before implementing
