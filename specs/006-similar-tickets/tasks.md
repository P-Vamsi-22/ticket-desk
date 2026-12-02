# Tasks: 006 Similar resolved tickets

- [X] T001 Add chromadb + locust (uv)
- [X] T002 Config: GEMINI_EMBED_MODEL, EMBED_DIMENSIONS, KB_DIR, KB_MIN_SCORE, KB_QUERY_CACHE
- [X] T003 Embedder (Gemini + hashing fake) and Chroma store
- [X] T004 Service: document/query text with PII masking, index jobs, find_similar with scope + threshold
- [X] T005 Endpoint `GET /tickets/{id}/similar`; index hooks on update/delete; `python -m app.kb.reindex`
- [X] T006 Tests `tests/test_kb.py` (14): index/remove, ranking, scope, access, fallback, PII, threshold, cache, reindex, query count
- [X] T007 UI panel `SimilarTickets.tsx` + styles; E2E `similar.spec.ts`
- [X] T008 Fix N+1 (comments per suggestion) with selectinload: 7 → 4 SQL queries
- [X] T009 Evaluation `eval/kb_eval.py`; load test `eval/locustfile.py`
- [ ] T010 Run evaluation + Locust with real embeddings; tune KB_MIN_SCORE
