# Data Model: AI Triage

## Ticket (changed)

| Field | Type | Rules |
| --- | --- | --- |
| category | TicketCategory, nullable | Set on create/update by the user (possibly from a suggestion); null = "Uncategorised" (FR-001) |

**TicketCategory**: `ACCESS` (Access & login), `BUG` (Bug), `FEATURE` (Feature request),
`BILLING` (Billing), `HOWTO` (How-to question), `OTHER` (Other).

## TriageSuggestion (new table `triage_suggestions`)

| Field | Type | Rules |
| --- | --- | --- |
| id | int PK | |
| kind | `SUGGEST` / `TRIAGE` / `REPLY` | suggest = before create; triage = agent on a ticket; reply = streamed draft |
| requested_by | FK users.id | from the token |
| ticket_id | FK tickets.id, nullable | set for TRIAGE/REPLY, and for SUGGEST once the ticket is created |
| source | `AI` / `FALLBACK` | |
| suggested_category / suggested_priority | nullable | null on fallback and for REPLY |
| final_category / final_priority | nullable | set when the ticket is saved with this suggestion id |
| outcome | `PENDING` / `ACCEPTED` / `OVERRIDDEN` / `FALLBACK` | computed by the server (FR-005) |
| reason | text, nullable | the model's one-sentence reason |
| prompt_version | str | e.g. `triage-v1` (FR-009) |
| model | str, nullable | model name used |
| input_tokens / output_tokens | int, nullable | from the SDK usage data |
| latency_ms | int | total time incl. retry |
| attempts | int | 1 or 2 |
| error | str, nullable | short code: `timeout`, `rate_limited`, `server_error`, `invalid_output`, `not_configured`, `client_error` – never the key or the ticket text |
| created_at | datetime (UTC) | |

**Outcome rule**: when a ticket is created or updated with `triage_suggestion_id`: if the saved
category and priority both equal the suggested ones → `ACCEPTED`, else `OVERRIDDEN`. Only the
person who requested the suggestion can use its id; a fallback suggestion keeps `FALLBACK`.

## TriageResult (validated LLM output, not stored as-is)

| Field | Type | Rules |
| --- | --- | --- |
| category | TicketCategory | must be one of the 6 |
| priority | `HIGH` / `MEDIUM` / `LOW` | |
| reason | str | 1–300 characters |
| reply | str, nullable | only for agent triage; ≤ 1,500 characters |
