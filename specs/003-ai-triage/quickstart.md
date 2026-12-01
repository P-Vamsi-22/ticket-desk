# Quickstart: AI Triage

1. `backend/.env`: `GEMINI_API_KEY=…`, `GEMINI_MODEL=gemini-2.5-flash` (optional:
   `LLM_TIMEOUT_SECONDS=10`, `LLM_PROVIDER=fake` for offline demos).
2. `cd backend` → `uv sync` → `uv run alembic upgrade head` → `uv run uvicorn app.main:app --reload --port 8001`
3. `cd frontend` → `npm run dev` → http://localhost:5174

| Check | How | Expected |
| --- | --- | --- |
| Suggest | New ticket → type a login problem → Suggest | Access & login + a priority + reason |
| Accept / override | Create as suggested, then another one changed | `GET /triage/suggestions` shows ACCEPTED / OVERRIDDEN |
| Agent triage | As agent, open a ticket → Triage with AI → Apply / Use reply | Category + priority applied, reply in the comment box |
| Streaming | Agent → Write draft reply | Text appears word by word |
| Fallback | Remove the key (or `LLM_TIMEOUT_SECONDS=0.001`) → Suggest | Manual-triage message; ticket still created |
| Masking | Suggest with an email + phone in the text | Log/eval shows `[EMAIL]` / `[PHONE]` sent |
| Evaluation | `uv run python eval/run_eval.py` | `eval/results.csv` + accuracy, valid %, latency, tokens |
| Tests | `uv run pytest` · `cd e2e; npx playwright test` | all green (fake LLM, no network) |
