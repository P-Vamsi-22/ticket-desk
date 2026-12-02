# Feature Specification: Similar resolved tickets (AI knowledge-base search)

**Feature Branch**: `006-similar-tickets`  **Created**: 2026-12-02  **Status**: Implemented

## Summary

When someone looks at a ticket, show the 3 most similar **resolved** tickets – by meaning, not
just shared words – with a match score and how each one was fixed, so agents (and employees on
their own history) can reuse past fixes instead of solving the same problem twice.

## User stories

1. **See past fixes (P1)** – an agent opens a ticket and sees up to 3 similar resolved tickets with a
   score and the fix. *Accept*: top suggestion is relevant for ≥ 7 of 10 evaluation queries.
2. **Always up to date (P1)** – a ticket joins the knowledge base when it is Resolved/Closed and leaves it
   when reopened or deleted. *Accept*: tests for resolve, close, reopen, delete.
3. **Private (P1)** – employees only get their own resolved tickets back; agents get all.
4. **Never blocks the page (P2)** – if the embedding service is down, the panel says so; nothing else breaks.
5. **Fast (P2)** – p95 under 1.5 s locally.

## Functional requirements

- **FR-001** Embed resolved/closed tickets (title + description + latest comment as the fix), PII masked.
- **FR-002** Store one vector per ticket in Chroma (cosine), keyed by ticket id, with the owner id.
- **FR-003** `GET /tickets/{id}/similar` → `source` (ai / unavailable), up to 3 items (id, title, status,
  priority, category, score 0–1, resolution), `latency_ms`; same 401/403/404 rules as the ticket.
- **FR-004** Never return the ticket itself, open tickets, or matches below `KB_MIN_SCORE`.
- **FR-005** Employees: own tickets only (filter in the vector query); agents: all.
- **FR-006** Index on status change / text edit of a resolved ticket, after the response (background task);
  remove on reopen / delete; `python -m app.kb.reindex` rebuilds everything.
- **FR-007** Embedding failure → `source: "unavailable"`, HTTP 200; indexing failure is logged, the update still succeeds.
- **FR-008** Tests and E2E never call the real API (hashing fake embedder, in-memory Chroma).
- **FR-009** Log per search: results, embedding ms, search ms (no ticket text).

## Success criteria

- **SC-001** ≥ 7/10 relevant top suggestions on the evaluation set (real embeddings).
- **SC-002** p95 < 1.5 s locally (Locust).
- **SC-003** All tests deterministic; constant SQL query count per search (no N+1).
