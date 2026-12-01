# Research: AI Triage

## R1 – Which LLM SDK

- **Decision**: Google Gemini via the official `google-genai` SDK, model from `GEMINI_MODEL`
  (default `gemini-2.5-flash`).
- **Rationale**: The learner has a Gemini key. The SDK supports system instructions, JSON output
  against a schema, streaming, token usage (`usage_metadata`) and per-request timeouts.
- **Alternatives**: OpenAI / Anthropic SDKs (listed as approved by the course; no key available);
  raw HTTP (more code, no gain). `openai` is installed only for the practice script that calls
  Gemini's OpenAI-compatible endpoint to compare request/response shapes.

## R2 – Structured output

- **Decision**: Ask for JSON with `response_mime_type="application/json"` and a JSON schema built
  from the Pydantic model, then validate the text with `TriageResult.model_validate_json`.
- **Rationale**: The model is steered to the schema, and our own validation is the gate (a value
  outside the category list or a missing field is invalid → retry → fallback).
- **Alternatives**: Trust `response.parsed` alone (still validated by us – cheap insurance);
  free-text parsing (fragile).

## R3 – Timeout, retry, fallback

- **Decision**: 10 s timeout per attempt (`LLM_TIMEOUT_SECONDS`), at most 2 attempts, 1 s wait
  before the retry. Retry on timeout, network error, HTTP 429 and 5xx, and invalid output. No retry
  on other 4xx (bad key, bad request). Any failure after that → `source: "fallback"` with the
  manual-triage message. SDK-level retries are off so the total time stays bounded (< 25 s).
- **Rationale**: Meets FR-007 and the lab's "timeout, retry, fallback".

## R4 – Fallback is a normal response

- **Decision**: `POST /triage/suggest` and `POST /tickets/{id}/triage` return 200 with
  `source: "fallback"`, null suggestion fields and a message. The streaming reply returns
  Problem Details 503 when it cannot start.
- **Rationale**: The UI treats "AI unavailable" as an expected state, not an error page; the
  ticket can always be created.

## R5 – PII masking

- **Decision**: Regex masking before the prompt is built: emails → `[EMAIL]`; phone numbers
  (optional `+` and country code, 10+ digits with spaces/dashes) → `[PHONE]`. Ticket numbers
  (`#14`), dates and short numbers are left alone. Text is cut to 4,000 characters.
- **Rationale**: Simple, testable, covers the policy named in the lab (emails/phones).

## R6 – Recording suggestions and outcomes

- **Decision**: Table `triage_suggestions`. The client sends back only the suggestion id when it
  saves a ticket; the server compares the saved category/priority with the stored suggestion and
  sets the outcome (accepted / overridden). Unused suggestions stay `pending` ("not used").
- **Rationale**: The outcome cannot be faked by the client and every suggestion has tokens and
  latency (SC-004).

## R7 – Prompt in version control

- **Decision**: `backend/prompts/triage_v1.md` holds the system instructions and the category
  definitions; the version name `triage-v1` is stored on each suggestion. The ticket text is sent
  as the user message inside clear delimiters and the prompt says to treat it as data.
- **Rationale**: Prompts are reviewed like code (knowledge check Q3); the delimiter reduces prompt
  injection from ticket text (edge case).

## R8 – Testing without the network

- **Decision**: `app/llm.py` defines a small `LLMClient` protocol. Tests inject a scripted fake via
  FastAPI dependency override. `LLM_PROVIDER=fake` gives a keyword-based fake for Playwright and
  offline demos.
- **Rationale**: Fast, free, deterministic tests (constitution III); real-model quality is measured
  by the evaluation script instead.
