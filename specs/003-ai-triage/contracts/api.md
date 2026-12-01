# API Contract: AI Triage

All endpoints need `Authorization: Bearer <token>` (no token → 401). Errors are Problem Details.

## POST /triage/suggest — any logged-in user (US1, US3, US4)

Request: `{"title": "Can't log in", "description": "Password reset mail never arrives …"}`
(title 1–200 chars, description 1–5000 chars; else 422)

200 (AI):
```json
{"suggestion_id": 41, "source": "ai", "category": "ACCESS", "priority": "HIGH",
 "reason": "User cannot sign in at all.", "reply": null, "message": null,
 "model": "gemini-2.5-flash", "latency_ms": 1840}
```
200 (fallback): `{"suggestion_id": 42, "source": "fallback", "category": null, "priority": null,
"reason": null, "reply": null, "message": "AI suggestion unavailable – choose the category and
priority yourself.", …}`

## POST /tickets/{id}/triage — agents only (US2)

Same response, plus `reply` (draft answer to the requester). Employee → 403; unknown ticket → 404.

## POST /tickets/{id}/triage/reply/stream — agents only (US6)

Response: `text/plain; charset=utf-8`, chunks of the draft reply as they arrive.
AI not configured or fails before the first chunk → 503 Problem Details with the manual message.
Employee → 403.

## GET /triage/suggestions?limit=50 — agents only (FR-005 evidence)

200: newest first, list of TriageSuggestion (no ticket text, no key).

## Changed: POST /tickets and PATCH /tickets/{id}

New optional fields: `category` (one of the 6 or null) and `triage_suggestion_id` (int).
`triage_suggestion_id` must belong to the caller (else 403) and exist (else 404). The server sets
the suggestion's final values and outcome. `TicketOut` gains `category`.
