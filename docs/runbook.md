# Ticket Desk – Runbook

How to start, check, fix and roll back the running app (Docker Compose). Day 18, spec `specs/007-ship-the-app/`.

## 1. What runs where

| Service | Image | Port (host) | Health |
| --- | --- | --- | --- |
| `web` | `ticket-desk-web` (nginx + built React) | http://localhost:8080 | `wget /` |
| `api` | `ticket-desk-api` (FastAPI, uvicorn, non-root) | http://localhost:8001 (`/docs`) | `GET /health` → `{"status":"ok","database":"ok"}` |
| `db` | `postgres:17-alpine` | not exposed | `pg_isready` |
| `jaeger` | `jaegertracing/jaeger:2.22.0` | http://localhost:16686 | UI loads |

The browser only talks to `web`; nginx forwards `/api/*` to `api:8000`. Data lives in the volumes
`pgdata` (Postgres) and `kbdata` (Chroma vectors). Traces are kept in Jaeger's memory (lost on restart).

## 2. First start (clean clone)

```powershell
git clone https://github.com/P-Vamsi-22/ticket-desk.git; cd ticket-desk
copy .env.example .env                    # set POSTGRES_PASSWORD
copy backend\.env.example backend\.env    # set JWT_SECRET, SEED_PASSWORD, GEMINI_API_KEY
docker compose up --build -d
docker compose ps                         # api, db, web = healthy
docker compose exec api python seed.py    # demo users + tickets (password = SEED_PASSWORD)
docker compose exec api python -m app.kb.reindex   # similar-tickets index (needs GEMINI_API_KEY)
```

Migrations run automatically when the `api` container starts (`alembic upgrade head`).

## 3. Secrets

| Secret | Where | Never |
| --- | --- | --- |
| `POSTGRES_PASSWORD` | root `.env` (git-ignored) | in `docker-compose.yml` or an image |
| `JWT_SECRET`, `SEED_PASSWORD`, `GEMINI_API_KEY` | `backend/.env` (git-ignored), passed with `env_file` | in an image (`.dockerignore` drops `.env`), in logs |
| CI | none needed: tests use the fake LLM and a throw-away JWT secret | real keys in GitHub Actions |

In production the same variable names come from the platform's secret store (e.g. GitHub Actions
secrets, a cloud secret manager) instead of `.env` files. The CI "Secret scan" job (gitleaks) fails a
PR that adds a key.

**Rotate a secret:** change it in the `.env` file → `docker compose up -d api` (recreates the container).
A new `JWT_SECRET` logs everyone out. A leaked Gemini key: revoke it in Google AI Studio first.

## 4. Daily checks

| Question | Where |
| --- | --- |
| Is it up? | `docker compose ps` · `curl http://localhost:8001/health` |
| Errors, latency, LLM cost per day | UI → **Ops** (agents) or `GET /ops/summary?days=7` |
| What happened in one request? | Jaeger → service `ticket-api` → a trace: request span + `chat …` / `embeddings …` / `invoke_agent …` child spans with tokens and `llm.latency_ms` |
| Logs | `docker compose logs -f api` (one JSON object per line, with `trace_id`) |

Log queries (PowerShell):

```powershell
docker compose logs api --no-log-prefix | Select-String 'status=5\d\d'          # server errors (5xx)
docker compose logs api --no-log-prefix | Select-String '"level": "ERROR"'
docker compose logs api --no-log-prefix | Select-String 'trace_id": "<id>'    # everything for one request
```

SQL (same numbers as the Ops page):

```sql
-- errors and p95 per day
SELECT date(created_at) AS day, count(*) AS requests,
       sum(CASE WHEN status >= 500 THEN 1 ELSE 0 END) AS errors_5xx,
       percentile_cont(0.95) WITHIN GROUP (ORDER BY duration_ms) AS p95_ms
FROM request_log GROUP BY 1 ORDER BY 1 DESC;
```
Run it with `docker compose exec db psql -U ticketdesk -d ticketdesk`.

## 5. Alerts to act on (thresholds)

| Signal | Threshold | First step |
| --- | --- | --- |
| `/health` 503 | any | §6.1 |
| 5xx error rate | > 1 % of a day's requests | Ops → slowest endpoints; Jaeger → filter `error=true` |
| p95 latency | > 1.5 s | Jaeger: is the time in the LLM span or in the API? |
| LLM cost | > 2× the 7-day average | Ops → AI calls per day; look for a loop or a retry storm |

## 6. Common problems

### 6.1 API unhealthy / 503 from `/health`
1. `docker compose ps` – is `db` healthy? If not: `docker compose logs db`.
2. `docker compose logs api --tail 50` – look for `health: database unreachable` or a migration error.
3. Wrong `POSTGRES_PASSWORD` after the volume was created: Postgres keeps the **first** password.
   Use the old one, or (dev only, deletes data) `docker compose down -v` and start again.

### 6.2 `api` exits at start
- `JWT_SECRET is not set` → fill `backend/.env`.
- `env file backend/.env not found` → `copy backend\.env.example backend\.env`.
- Migration error → fix forward with a new migration; never edit an applied one.

### 6.3 AI features say "unavailable"
- No `GEMINI_API_KEY`, quota or network problem. The app keeps working (manual triage). Check
  Jaeger: the `chat …` span has `error.type` (`timeout`, `rate_limited`, `auth_error`…).

### 6.4 Similar tickets empty after a fresh start
- Index is empty: `docker compose exec api python -m app.kb.reindex`.

### 6.5 Port already in use (8001 / 8080 / 16686)
- Stop the local dev server (`uvicorn … --port 8001`) or change the left side of `ports:` in `docker-compose.yml`.

## 7. Deploy a new version and roll back

```powershell
git pull; docker compose up --build -d     # rebuilds changed images, migrates on start
docker compose ps; curl http://localhost:8001/health
```
Roll back: `git checkout <previous tag or commit>` → `docker compose up --build -d`. If the new
version ran a migration, first downgrade it inside the running new container:
`docker compose exec api alembic downgrade -1`. Back up before risky releases:
`docker compose exec db pg_dump -U ticketdesk ticketdesk > backup.sql`.

## 8. Stop / clean up

```powershell
docker compose down          # stop, keep data
docker compose down -v       # stop and DELETE the database + vectors (dev only)
docker image prune           # free disk space
```
