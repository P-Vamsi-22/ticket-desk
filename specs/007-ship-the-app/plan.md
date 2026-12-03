# Plan: 007 Ship the app

## Decisions

| Topic | Choice | Why |
| --- | --- | --- |
| CI | GitHub Actions, 4 jobs (backend, frontend, docker, secret scan) | Repo is on GitHub; jobs run in parallel; required checks block merges |
| Python deps in CI/Docker | `uv sync --locked` | Same versions as dev; fails if `uv.lock` is stale |
| Lint | ruff (pyflakes, syntax, bugbear) · oxlint | Fast; bugbear caught `raise … from` and `zip(strict=)` issues |
| API image | `python:3.13-slim`, uv in build stage only, non-root uid 10001 | Small, no build tools at runtime |
| Web image | Node 22 build → nginx 1.27; `VITE_API_URL=/api` | Same origin → no CORS; static files cached |
| Database in Compose | Postgres 17 + psycopg 3 | Real server DB; same Alembic migrations as SQLite |
| Traces | OpenTelemetry SDK + OTLP/HTTP → Jaeger v2 | Vendor-neutral; one env var switches it on |
| AI span names | GenAI semantic conventions (`chat <model>`, `gen_ai.usage.*`) | Standard attribute names |
| Metrics store | `request_log` table + `/ops/summary` | No extra service; works on SQLite and Postgres |
| Logs | stdlib logging + JSON formatter with trace id | `docker compose logs` is the log store |
| Secrets | git-ignored `.env` files, `env_file`, `${VAR:?}` checks, `.dockerignore`, gitleaks | Never in git or images |

## Files

- `.github/workflows/ci.yml`, `.gitleaks.toml`
- `backend/Dockerfile`, `backend/.dockerignore`, `frontend/Dockerfile`, `frontend/nginx.conf`, `frontend/.dockerignore`
- `docker-compose.yml`, `.env.example`
- `backend/app/observability.py`, `backend/app/routers/ops.py`, `backend/alembic/versions/0006_observability.py`
- `backend/app/database.py` (Postgres), `main.py` (health, middleware), `llm` call sites (spans)
- `frontend/src/pages/OpsPage.tsx`, `frontend/src/api/ops.ts`
- `docs/runbook.md`
