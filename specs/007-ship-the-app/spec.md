# Feature Specification: Ship the app (CI/CD, containers, observability)

**Feature Branch**: `007-ship-the-app`  **Created**: 2026-12-03  **Status**: Implemented

## Summary

Every change is checked automatically before it can merge, the whole app starts from a clean clone
with one command, and when something is slow, failing or expensive we can see where and why.

## User stories

1. **Safe merges (P1)** – a PR runs lint, tests and builds; a failing test blocks the merge.
   *Accept*: a PR with a broken test shows a red check and "Merging is blocked".
2. **One-command start (P1)** – `docker compose up --build` from a clean clone (plus two `.env` files)
   starts web + api + db and the API reports healthy. *Accept*: done on a second machine/folder.
3. **Secrets stay out (P1)** – keys never in git, images or logs. *Accept*: `.dockerignore`, secret scan in CI.
4. **One trace per request (P1)** – a request and its AI call appear in one trace with model, latency and tokens.
5. **Daily numbers (P2)** – agents see requests, 5xx, p50/p95 and LLM cost per day.
6. **Runbook (P2)** – start, check, fix, roll back without reading the code.

## Functional requirements

- **FR-001** GitHub Actions on every PR and push to master: backend (uv sync --locked, ruff, migrations on
  a fresh DB, pytest + coverage ≥ 90 %), frontend (npm ci, oxlint, tsc + vite build), Docker images build,
  secret scan (gitleaks).
- **FR-002** Multi-stage Dockerfiles: API (uv build stage → slim runtime, non-root, healthcheck, migrates on
  start); web (Node build → nginx, `/api` proxied to the API, streaming not buffered).
- **FR-003** `docker-compose.yml`: db (Postgres 17, healthcheck, volume), api (waits for healthy db), web
  (waits for healthy api), jaeger. Secrets from git-ignored `.env` files; compose refuses to start without them.
- **FR-004** The app runs on SQLite (dev/tests) and Postgres (Compose) with the same migrations.
- **FR-005** `GET /health` checks the database (`SELECT 1`): 200 ok / 503 unreachable.
- **FR-006** `LOG_FORMAT=json`: one JSON object per log line with `trace_id`/`span_id`; one access line per
  request (method, route template, status, ms). Never ticket text, tokens or keys.
- **FR-007** OpenTelemetry: with `OTEL_EXPORTER_OTLP_ENDPOINT` set, a server span per request and a child span
  per AI call (`chat`, `embeddings`, `invoke_agent`) with `gen_ai.request.model`, `gen_ai.usage.input_tokens`,
  `gen_ai.usage.output_tokens`, `llm.latency_ms`, `app.feature`, error status. Off (no-op) when unset.
- **FR-008** Every API request (except `/health`, `/ops/summary`, docs) is stored in `request_log`
  (route template, status, ms). Agent runs store their token totals.
- **FR-009** `GET /ops/summary?days=N` (agents only): per UTC day requests, 4xx, 5xx, error rate, p50/p95,
  AI calls, tokens in/out, cost (`LLM_PRICE_INPUT_PER_M`, `LLM_PRICE_OUTPUT_PER_M`); 5 slowest routes.
- **FR-010** Ops page in the UI (agents only) shows FR-009.
- **FR-011** `docs/runbook.md`: services, first start, secrets + rotation, checks, log/SQL queries,
  thresholds, common problems, deploy/rollback, clean-up.

## Success criteria

- **SC-001** CI green on the PR; master protected with required checks.
- **SC-002** Clean clone → healthy stack with the documented commands only.
- **SC-003** Jaeger shows one trace containing `POST /triage/suggest` and `chat <model>` with tokens.
- **SC-004** All tests deterministic (in-memory span exporter, no network); E2E covers the Ops page.
