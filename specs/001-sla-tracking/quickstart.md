# Quickstart: SLA Tracking

## Prerequisites
- `backend/.env` with `JWT_SECRET` and `SEED_PASSWORD` (see `backend/.env.example`)
- uv, Node 20+, Playwright browsers (`cd e2e && npx playwright install chromium`)

## Run
```powershell
cd backend
uv run alembic upgrade head        # applies 0003_sla_due_at (backfills due_at)
uv run python seed.py              # fresh DB only
uv run uvicorn app.main:app --reload --port 8001
# new terminal
cd frontend
npm run dev                         # http://localhost:5174
```

## Verify
| Scenario | Steps | Expected |
| --- | --- | --- |
| Due date (US1) | Log in as user0 (agent), open any ticket | Due date shown; follows the SLA table ([data-model](./data-model.md)) |
| Overdue (US1) | Find a ticket created > 1 business day ago, HIGH, OPEN | "Overdue" badge in list and detail |
| Priority change (US1) | Change a ticket to LOW | Due date moves to created + 5 business days |
| Dashboard (US2) | Open Dashboard | Open / Overdue / Due today / by priority match the list |
| Employee scope (US2) | Log in as user1 | Counts include only user1's tickets |
| Overdue filter (US3) | Click the Overdue card | List shows only overdue tickets |

## Tests
```powershell
cd backend; uv run pytest -v            # unit + API, all green
cd ..\e2e; npx playwright test          # E2E, starts both servers itself
```
