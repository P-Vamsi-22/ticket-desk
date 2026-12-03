# Tasks: 007 Ship the app

- [x] T001 Ruff config + fix findings (B904 `raise … from`, B905 `zip(strict=)`, unused import) – FR-001
- [x] T002 Postgres support: psycopg, connect args only for SQLite; migrations 0001–0006 up/down/up on Postgres 16 – FR-004
- [x] T003 Migration 0006: `request_log`, `agent_runs.input_tokens/output_tokens` (with downgrade) – FR-008
- [x] T004 `/health` checks the DB, 503 when down (tests) – FR-005
- [x] T005 Request middleware → `request_log` + access log line (tests: route template, no ticket text) – FR-006, FR-008
- [x] T006 JSON log formatter with trace id (test) – FR-006
- [x] T007 OpenTelemetry setup (OTLP when endpoint set) + FastAPI instrumentation – FR-007
- [x] T008 AI spans: triage `chat`, streamed reply `chat` (ends after last chunk), embeddings, `invoke_agent` (tests with in-memory exporter, one trace) – FR-007
- [x] T009 `/ops/summary` errors, p50/p95, LLM cost per day, slowest routes (tests) – FR-009
- [x] T010 Ops page + nav (agents) + E2E `ops.spec.ts` – FR-010
- [x] T011 Dockerfiles (multi-stage), `.dockerignore`, nginx config – FR-002
- [x] T012 `docker-compose.yml` + `.env.example` – FR-003
- [x] T013 CI workflow + gitleaks config – FR-001
- [x] T014 Runbook – FR-011
- [ ] T015 On the PC: `docker compose up --build` from a clean clone, Jaeger trace, Ops page – SC-002, SC-003
- [ ] T016 GitHub: branch protection on master with required checks; PR with a failing test is blocked – SC-001
