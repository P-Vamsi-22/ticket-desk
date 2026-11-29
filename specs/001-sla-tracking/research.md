# Research: SLA Tracking

## R1. Store `due_at` or compute it on every read?
- **Decision**: Store `due_at` on the ticket; set it on create and when priority changes. Compute
  `is_overdue` at read time.
- **Rationale**: A stored, indexed `due_at` lets the database filter "overdue" and count the
  dashboard numbers with pagination intact. Overdue depends on "now", so it cannot be stored.
- **Alternatives**: Compute both on read in Python — simpler schema, but the overdue filter and
  counts would need to load every ticket and paginate in memory.

## R2. Time zone handling
- **Decision**: Store UTC (naive, as the existing `created_at`). SLA calendar rules convert to IST
  with a fixed offset `timezone(timedelta(hours=5, minutes=30))`, then back to UTC. API returns
  datetimes as explicit UTC (`...Z`), the browser shows local time.
- **Rationale**: IST has no daylight saving, so a fixed offset is exact. `zoneinfo` would need the
  `tzdata` package on Windows (a new dependency). Returning explicit UTC also fixes the existing
  bug where `created_at` was shown as if it were local time.
- **Alternatives**: `zoneinfo("Asia/Kolkata")` + `tzdata`; storing local times (breaks comparisons).

## R3. Adding business days
- **Decision**: Convert to IST; if Saturday/Sunday, move to the next Monday 00:00; then step forward
  one calendar day at a time, counting only Mon–Fri, until N business days are added; keep the
  time of day.
- **Rationale**: Matches every spec example (Fri 10:00 + 1 → Mon 10:00; Sat 14:00 HIGH → Tue 00:00);
  N ≤ 5 so a loop is clear and fast.
- **Alternatives**: `numpy.busday_offset` (heavy new dependency, date-only).

## R4. Testable "now"
- **Decision**: `app/clock.py` exposes `get_now()` (UTC); routers take it via `Depends(get_now)`;
  tests override it. `app/sla.py` functions take `now` as an argument.
- **Rationale**: Overdue and "due today" results must be deterministic in tests.

## R5. Dashboard endpoint shape
- **Decision**: `GET /dashboard/sla` → `{open, overdue, due_today, overdue_by_priority: {HIGH,
  MEDIUM, LOW}}`, scoped to the caller (employee: own; agent: all).
- **Rationale**: One small request for the dashboard; a separate router avoids clashing with
  `/tickets/{ticket_id}`.

## R6. Overdue filter
- **Decision**: `GET /tickets?overdue=true` adds `status IN (OPEN, IN_PROGRESS) AND due_at < now`;
  combines with the existing status/priority filters and pagination.

## R7. E2E setup
- **Decision**: Root `e2e/` package with `@playwright/test`; `playwright.config.ts` `webServer`
  starts the API with `DATABASE_URL=sqlite:///./e2e.db` after `alembic upgrade head` +
  `seed_e2e.py`, and the Vite dev server. Chromium only.
- **Rationale**: Repeatable data (one known overdue ticket) without touching the dev database.
