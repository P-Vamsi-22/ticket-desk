# Plan: 006 Similar resolved tickets

- **Embeddings**: Gemini `gemini-embedding-001`, 768 dimensions (normalised), task types
  RETRIEVAL_DOCUMENT for tickets and RETRIEVAL_QUERY for the search; same `GEMINI_API_KEY`.
- **Vector store**: Chroma 1.5 `PersistentClient` in `backend/.chroma` (git-ignored), one collection per
  embedding model; cosine space. pgvector not used: the app runs on SQLite.
- **Code**: `app/kb/embedder.py` (Gemini + hashing fake), `app/kb/store.py`, `app/kb/service.py`
  (index jobs, search, query-vector LRU cache), `app/routers/kb.py`, hooks in `app/routers/tickets.py`.
- **Indexing**: FastAPI `BackgroundTasks` with plain data (no DB session after the response).
- **UI**: `SimilarTickets` panel on the ticket page (all users), score as "% match", fix text, link.
- **Tests**: `tests/test_kb.py` with a fresh in-memory Chroma per test; E2E `similar.spec.ts`
  (seeded resolved printer ticket, fake embedder, separate `.chroma-e2e`).
- **Evaluation**: `eval/kb_eval.py` (20 resolved tickets, 10 queries, real embeddings);
  latency: `eval/locustfile.py`.
