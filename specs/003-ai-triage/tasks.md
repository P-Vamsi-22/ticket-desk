---

description: "Task list for AI triage"
---

# Tasks: AI Triage

**Input**: Design documents from `/specs/003-ai-triage/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/api.md, quickstart.md

**Tests**: Requested — constitution Principle III and the Day 14 lab. Test tasks come first in each
story and must fail before implementation. Tests use a fake LLM; only T034 calls the real model.

**Organization**: Grouped by user story; every task cites the requirement(s) it implements in `(…)`.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: US1–US6 from spec.md

## Phase 1: Setup

- [X] T001 Add `google-genai` and `openai` to backend/pyproject.toml (`uv add`) (research R1)
- [X] T002 [P] Add `GEMINI_API_KEY`, `GEMINI_MODEL`, `LLM_PROVIDER`, `LLM_TIMEOUT_SECONDS` to backend/app/config.py and placeholders to backend/.env.example; the key is read from env only (FR-010)
- [X] T003 [P] Day 14 practice scripts in backend/scripts/day14/: first call with system + user and token usage, OpenAI-SDK call to Gemini's OpenAI-compatible endpoint, timeout / 429 / bad-key handling, 5-email extraction into Pydantic, sync + async streaming (FR-006, FR-007, FR-010)

## Phase 2: Foundational (blocks every story)

- [X] T004 Write unit tests for PII masking (emails, Indian/international phones, ticket numbers and dates untouched, 4,000-char cut) in backend/tests/test_pii.py — must fail first (FR-008, SC-005)
- [X] T005 Implement `mask_pii` and `prepare_text` in backend/app/triage/pii.py (FR-008)
- [X] T006 [P] Write the versioned prompt backend/prompts/triage_v1.md and the loader/message builder in backend/app/triage/prompt.py (ticket text as delimited data) (FR-009)
- [X] T007 [P] `TriageResult` Pydantic schema (category from the list, priority, reason, optional reply) in backend/app/triage/schema.py (FR-006)
- [X] T008 `LLMClient` protocol, `GeminiClient` (JSON schema output, timeout, usage, streaming, SDK retries off), `KeywordFakeLLM` and `get_llm()` dependency in backend/app/llm.py (FR-007, FR-010; research R1–R3, R8)
- [X] T009 Add `TicketCategory`, `Ticket.category` and the `TriageSuggestion` model in backend/app/models.py (FR-001, FR-005)
- [X] T010 Migration backend/alembic/versions/0004_ai_triage.py: add tickets.category, create triage_suggestions; working downgrade (FR-001, FR-005)
- [X] T011 Write unit tests for the triage service with a scripted fake LLM: valid → ai; invalid then valid → retried; invalid twice, timeout twice, 429 twice → fallback; bad key → fallback without retry; not configured → fallback at once; category outside the list → invalid; masked text reaches the LLM; key never in the record — in backend/tests/test_triage_service.py — must fail first (FR-006, FR-007, FR-008, FR-010, SC-003)
- [X] T012 Implement backend/app/triage/service.py: mask → prompt → call with retry/backoff → validate → record `TriageSuggestion` (tokens, latency, attempts, error code) → result or fallback (FR-005, FR-006, FR-007)

## Phase 3: User Story 1 + 3 + 4 — Suggest on the New ticket form, with fallback (P1) 🎯 MVP

- [X] T013 [US1] API tests in backend/tests/test_triage_api.py: suggest 401 without token, 422 on empty text, 200 AI and 200 fallback; create with `triage_suggestion_id` → ACCEPTED / OVERRIDDEN; someone else's suggestion id → 403; unknown id → 404; due date follows the saved priority — must fail first (FR-002, FR-004, FR-005, FR-013, SC-003, SC-004)
- [X] T014 [US1] Schemas: `TicketCreate/Update.category` + `triage_suggestion_id`, `TicketOut.category`, `TriageRequest`, `TriageSuggestionOut`, `TriageLogItem` in backend/app/schemas.py (FR-001, FR-002)
- [X] T015 [US1] `POST /triage/suggest` in backend/app/routers/triage.py; include the router in backend/app/main.py (FR-002, FR-007)
- [X] T016 [US1] Ticket create/update apply `category` and record the outcome for `triage_suggestion_id` in backend/app/routers/tickets.py (FR-004, FR-005, FR-013)
- [X] T017 [P] [US1] Frontend types + `suggestTriage()` in frontend/src/types/ticket.ts and frontend/src/api/triage.ts; category in ticket create/update calls in frontend/src/api/tickets.ts (FR-001, FR-002)
- [X] T018 [US1] New ticket form: Category field, "Suggest with AI" button, suggestion note with reason, fallback message, keep/override, send `triage_suggestion_id` in frontend/src/pages/TicketCreatePage.tsx (FR-002, FR-004, SC-006)
- [X] T019 [P] [US1] Show the category in the ticket list and detail (CategoryBadge, "Uncategorised") in frontend/src/components/ (FR-001)

## Phase 4: User Story 2 + 6 — Agent triage with draft reply (P2/P3)

- [X] T020 [US2] API tests: agent triage 200 with reply; employee 403; 404; apply via PATCH records ACCEPTED/OVERRIDDEN; reply stream returns text for agents, 403 for employees, 503 when unavailable; log agent-only — must fail first (FR-003, FR-004, FR-005, FR-012)
- [X] T021 [US2] `POST /tickets/{id}/triage`, `POST /tickets/{id}/triage/reply/stream`, `GET /triage/suggestions` in backend/app/routers/triage.py (FR-003, FR-005, FR-012)
- [X] T022 [US2] Add authZ-matrix rows for the four new endpoints in backend/tests/test_authz.py (constitution II)
- [X] T023 [US2] `triageTicket()`, `streamReply()` in frontend/src/api/triage.ts (FR-003, FR-012)
- [X] T024 [US2] AiTriagePanel on the ticket page for agents: Triage with AI → suggestion + reason + reply → Apply / edit; Use reply → comment box; Write draft reply (streamed, Stop) in frontend/src/components/AiTriagePanel.tsx, TicketDetailPage.tsx, CommentForm.tsx (FR-003, FR-004, FR-012)

## Phase 5: User Story 5 — Evaluation (P2)

- [X] T025 [US5] 20 synthetic tickets with expected categories (incl. emails/phones and one prompt-injection attempt) in backend/eval/tickets.json (FR-011)
- [X] T026 [US5] backend/eval/run_eval.py: runs the real service, writes eval/results.csv (expected, suggested, correct, valid, tokens, latency, attempts) and prints accuracy, valid %, avg latency, total tokens; checks no email/phone reached the model (FR-011, SC-001, SC-002, SC-005)

## Phase 6: Polish & Cross-Cutting

- [X] T027 [P] Playwright test with `LLM_PROVIDER=fake`: New ticket → Suggest → Access & login + High → create → ticket shows the category in e2e/tests/triage.spec.ts and e2e/playwright.config.ts (US1)
- [X] T028 [P] Update AGENTS.md and docs/architecture.md (AI triage map, prompt location, fallback rule)
- [X] T029 Run the full suite: pytest, `npm run build`, `npm run lint`, Playwright (constitution III)
- [ ] T030 Run Bandit, Semgrep, pip-audit, npm audit — zero critical/high (constitution workflow 5)
- [ ] T031 Manual quickstart run with the real key: suggest, accept, override, agent triage, stream, fallback without key (SC-003, SC-006)
- [ ] T032 Run the evaluation with the real model; record results in the PR (SC-001, SC-002, SC-005)

## Dependencies & Execution Order

- Setup (T001–T003) → Foundational (T004–T012) → US1 (T013–T019) → US2 (T020–T024) → US5 (T025–T026) → Polish
- Within a story: tests first (fail) → backend → frontend

## Traceability (requirement → tasks)

| Requirement | Tasks |
| --- | --- |
| FR-001 category | T009, T010, T014, T017, T019 |
| FR-002 suggest before create | T013, T014, T015, T017, T018 |
| FR-003 agent triage + reply | T020, T021, T023, T024 |
| FR-004 accept / change | T013, T016, T018, T020, T024 |
| FR-005 record every suggestion | T009, T010, T012, T013, T016, T020, T021 |
| FR-006 output format | T003, T007, T011, T012 |
| FR-007 retry + fallback | T003, T008, T011, T012, T015 |
| FR-008 PII masking | T004, T005, T011 |
| FR-009 versioned prompt | T006 |
| FR-010 key from env | T002, T003, T008, T011 |
| FR-011 evaluation | T025, T026 |
| FR-012 streaming reply | T020, T021, T023, T024 |
| FR-013 SLA follows saved priority | T013, T016 |
| SC-001 – SC-006 | T011, T013, T018, T026, T027, T031, T032 |

Every task cites at least one requirement; every requirement has at least one task.

## Implementation Strategy

1. Setup → Foundational → US1 (MVP: Suggest + fallback + masking) → validate with quickstart
2. Then US2/US6 (agent panel + streaming), then the evaluation, then polish

## Notes

- Commit after each logical group, message starting with the task ids
- Tests never call the real model; the evaluation (T032) does
