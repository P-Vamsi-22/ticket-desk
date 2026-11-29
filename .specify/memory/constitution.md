<!--
Sync Impact Report
- Version change: (template) → 1.0.0
- Principles: all five defined for the first time
  I. Spec First · II. Secure by Default (NON-NEGOTIABLE) · III. Tests Prove Behaviour
  IV. Clear API Contracts · V. Simple, Accessible UI
- Added sections: Technology & Constraints, Development Workflow, Governance
- Removed sections: none
- Templates: no template files changed (they read this file at runtime)
- Deferred TODOs: none
-->
# Ticket Desk Constitution

## Core Principles

### I. Spec First
Every feature MUST start as a spec in `specs/<NNN-feature>/spec.md` before any code is written.
The spec states WHAT and WHY: user stories, acceptance criteria and edge cases, with no
implementation detail. A plan (`plan.md`) and tasks (`tasks.md`) MUST follow, and every task
MUST trace to at least one spec requirement. Code that no task asks for is not merged.
Rationale: the spec is the contract the AI agent and the reviewer both check the work against.

### II. Secure by Default (NON-NEGOTIABLE)
- Every endpoint except `POST /users`, `POST /auth/token` and `GET /health` MUST require a valid
  JWT; no token → 401.
- Authorization is enforced on the server for every request: employees see and change only their
  own tickets, agents see and change all; not allowed → 403. The role is read from the database,
  never trusted from the token or the request body.
- Ownership fields (`created_by`, `author_id`) come from the token, never from the client.
- Passwords are stored only as Argon2id hashes. Secrets live in `.env` or environment variables,
  never in code or git.
- New features MUST keep the authorization matrix tests green and add rows for new endpoints.
Rationale: Day 12 security work is the baseline; a feature may not weaken it.

### III. Tests Prove Behaviour
- Business rules (for example date and SLA calculations) MUST have unit tests, including edge
  cases (weekends, boundaries, time zones) where the spec names them.
- Every new or changed endpoint MUST have API tests for success, validation errors (422) and
  access control (401/403).
- Every user-facing feature MUST have at least one Playwright end-to-end test of its main flow.
- All tests MUST pass before a PR is merged; a red test is fixed, never skipped.
Rationale: tests are the evidence that AI-generated code does what the spec says.

### IV. Clear API Contracts
- REST + JSON. Errors use RFC 7807 Problem Details (`type`, `title`, `status`, `detail`) and
  never echo submitted secrets.
- Request and response shapes are Pydantic schemas; invalid input → 422.
- Every database change is an Alembic migration with a working `downgrade`.
- Computed values (such as a due date or an overdue flag) are calculated in one backend place
  and returned by the API; the frontend displays them and does not recalculate them.
Rationale: one source of truth keeps backend, frontend and tests consistent.

### V. Simple, Accessible UI
- React 19 + TypeScript strict. All HTTP calls live in `frontend/src/api/`; components do not
  call `fetch` directly.
- Every screen that loads data shows loading, empty and error states.
- Every form field has a visible label; errors use `aria-invalid` + `aria-describedby`;
  text contrast meets WCAG AA (Lighthouse accessibility ≥ 90).
- No new runtime dependency without a written reason in the plan.
Rationale: small, predictable building blocks are easier for people and agents to change safely.

## Technology & Constraints

- Backend: Python 3.13, FastAPI, SQLAlchemy 2, Alembic, SQLite (dev), PyJWT + pwdlib[argon2];
  managed with uv. Runs on port 8001.
- Frontend: React 19, Vite, TypeScript (strict), oxlint; managed with npm. Runs on port 5174.
- Tests: pytest (unit + API), Playwright (E2E).
- Security scans before merge: Bandit, Semgrep, pip-audit, npm audit — zero open critical/high.
- Monorepo layout: `backend/`, `frontend/`, `specs/`, `docs/`, `e2e/`.

## Development Workflow

1. Spec → plan → tasks (Spec Kit) on a feature branch named after the spec folder.
2. A peer reviews the spec, plan and tasks before implementation starts.
3. Implement task by task; each commit references the task id (for example `T012`).
4. Open a PR with a description, test results and an AI-usage note (what the AI wrote, what was
   changed or rejected, how it was verified).
5. Merge only when all tests pass and the security scans show zero critical/high.

## Governance

This constitution overrides other practices in this repo. Amendments are made by PR that updates
this file, states the reason, and bumps the version: MAJOR for removing or redefining a
principle, MINOR for adding a principle or section, PATCH for wording fixes. Every spec, plan and
PR review checks compliance with these principles; any exception MUST be written in the plan's
Complexity Tracking table with a justification. Runtime guidance for agents lives in `AGENTS.md`.

**Version**: 1.0.0 | **Ratified**: 2026-11-30 | **Last Amended**: 2026-11-30
