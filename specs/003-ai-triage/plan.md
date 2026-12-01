# Implementation Plan: AI Triage

**Branch**: `003-ai-triage` | **Date**: 2026-12-01 | **Spec**: [spec.md](./spec.md)

**Input**: Feature specification from `/specs/003-ai-triage/spec.md`

## Summary

Add AI triage to Ticket Desk. Tickets get a `category` (6 fixed values). A new `app/triage/`
package masks emails and phone numbers, builds the prompt from a versioned file
(`backend/prompts/triage_v1.md`), calls the LLM through one small client (`app/llm.py`, Gemini by
default) with a timeout, retries once on timeout / 429 / 5xx / invalid output, validates the answer
with a Pydantic schema, and otherwise returns a "manual triage" fallback. Every suggestion is stored
in a new `triage_suggestions` table (suggested vs final values, outcome, model, tokens, latency).
Endpoints: `POST /triage/suggest` (any user, before creating), `POST /tickets/{id}/triage` (agents,
adds a draft reply), `POST /tickets/{id}/triage/reply/stream` (agents, streamed draft reply) and
`GET /triage/suggestions` (agents, the log). Ticket create/update accept an optional
`triage_suggestion_id`; the server compares the saved values with the suggestion and records
"accepted" or "overridden". The UI adds a Suggest button on the New ticket form and an AI triage
panel for agents on the ticket page. Tests use a fake LLM; a script evaluates 20 synthetic tickets
against the real model.

## Technical Context

**Language/Version**: Python 3.13 (backend), TypeScript / React 19 (frontend)

**Primary Dependencies**: FastAPI, SQLAlchemy 2, Alembic, Pydantic 2; **new**: `google-genai`
(Gemini SDK, the LLM call) and `openai` (only for the Day 14 practice script that calls Gemini's
OpenAI-compatible endpoint – not used by the app)

**Storage**: SQLite; new migration `0004_ai_triage` (tickets.category + triage_suggestions)

**Testing**: pytest with a fake LLM client (no network, no cost); Playwright with
`LLM_PROVIDER=fake`; `backend/eval/run_eval.py` against the real model

**Target Platform**: Local dev on Windows 11; API :8001, UI :5174

**Project Type**: Web application (backend + frontend monorepo)

**Performance Goals**: Suggestion in < 25 s worst case (2 attempts × 10 s + 1 s backoff);
typically 1–4 s with a Flash model

**Constraints**: Key only from `.env`; no PII (emails, phones) sent; tests never call the network;
provider behind one interface so it can be swapped for OpenAI/Anthropic

**Scale/Scope**: 4 new endpoints, 2 changed endpoints, 1 new table, 1 new column, 2 UI changes

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Result |
| --- | --- | --- |
| I. Spec First | spec.md + checklist before code; every task cites FR/SC ids | PASS |
| II. Secure by Default | All triage endpoints need a JWT (401); ticket triage, reply stream and the log are agent-only (403); `triage_suggestion_id` must belong to the caller; key from env and never logged/returned; PII masked before leaving the server | PASS |
| III. Tests Prove Behaviour | Unit tests for masking, prompt building, retry/fallback and validation; API tests incl. 401/403/422 and accepted/overridden; authZ matrix rows; one Playwright test with the fake LLM | PASS |
| IV. Clear API Contracts | Pydantic schemas in and out; fallback is a normal 200 response with `source: "fallback"` (not an error) for suggest/triage; stream unavailable → Problem Details 503; migration with downgrade; outcome computed only on the server | PASS |
| V. Simple, Accessible UI | HTTP only via `src/api/triage.ts`; suggestion marked as "AI suggestion" in text; loading/error/fallback states; labels on every control; new runtime deps are backend-only and justified (research R1) | PASS |

Post-design re-check (after Phase 1): PASS — Complexity Tracking empty.

## Project Structure

### Documentation (this feature)

```text
specs/003-ai-triage/
├── spec.md
├── plan.md              # this file
├── research.md          # decisions R1–R8
├── data-model.md        # Ticket.category, TriageSuggestion, TriageResult
├── quickstart.md        # how to run and verify
├── contracts/
│   └── api.md           # new + changed endpoints
├── checklists/
│   └── requirements.md
└── tasks.md
```

### Source Code (repository root)

```text
backend/
├── prompts/
│   └── triage_v1.md            # NEW – versioned prompt (FR-009)
├── app/
│   ├── llm.py                  # NEW – LLM client interface, Gemini + fake clients
│   ├── triage/
│   │   ├── __init__.py
│   │   ├── pii.py              # NEW – mask emails / phones (FR-008)
│   │   ├── prompt.py           # NEW – load prompt file, build messages
│   │   ├── schema.py           # NEW – TriageResult (validated LLM output)
│   │   └── service.py          # NEW – timeout, retry, fallback, logging (FR-005–FR-007)
│   ├── routers/triage.py       # NEW – suggest, ticket triage, reply stream, log
│   ├── routers/tickets.py      # CHANGED – category, triage_suggestion_id → outcome
│   ├── models.py               # CHANGED – TicketCategory, Ticket.category, TriageSuggestion
│   ├── schemas.py              # CHANGED – category, triage schemas
│   └── config.py               # CHANGED – GEMINI_*, LLM_PROVIDER, LLM_TIMEOUT_SECONDS
├── alembic/versions/0004_ai_triage.py   # NEW
├── eval/
│   ├── tickets.json            # NEW – 20 synthetic tickets + expected category
│   └── run_eval.py             # NEW – results.csv + summary (FR-011)
├── scripts/day14/              # NEW – Day 14 practice scripts (not part of the app)
└── tests/
    ├── test_pii.py, test_triage_service.py, test_triage_api.py   # NEW
    └── test_authz.py           # CHANGED – rows for the new endpoints

frontend/src/
├── api/triage.ts               # NEW
├── components/AiTriagePanel.tsx, CategoryBadge.tsx   # NEW
├── pages/TicketCreatePage.tsx  # CHANGED – category field + Suggest
├── pages/TicketDetailPage.tsx  # CHANGED – panel for agents
└── types/ticket.ts             # CHANGED – category + triage types

e2e/tests/triage.spec.ts        # NEW – Suggest on the New ticket form (fake LLM)
```

**Structure Decision**: Keep the existing monorepo. AI code is isolated in `app/llm.py` and
`app/triage/` so routers stay thin and the provider can be swapped in one file.

## Complexity Tracking

None.
