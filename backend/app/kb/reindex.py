"""Rebuild the knowledge-base index from the database: uv run python -m app.kb.reindex"""
import sys

from sqlalchemy import select

from app.database import SessionLocal
from app.kb.embedder import EmbeddingError
from app.kb.service import RESOLVED, document_text, get_kb
from app.models import Ticket

BATCH = 50


def main() -> int:
    kb = get_kb()
    if not kb.available:
        print("Embeddings unavailable: set GEMINI_API_KEY (or LLM_PROVIDER=fake).")
        return 1
    with SessionLocal() as db:
        tickets = db.scalars(select(Ticket).where(Ticket.status.in_(RESOLVED)).order_by(Ticket.id)).all()
        for start in range(0, len(tickets), BATCH):
            batch = tickets[start:start + BATCH]
            try:
                vectors = kb.embedder.embed([document_text(t) for t in batch], "document")
            except EmbeddingError as exc:
                print(f"Embedding failed ({exc}); indexed {start} of {len(tickets)}.")
                return 1
            for t, v in zip(batch, vectors, strict=False):
                kb.store.upsert(t.id, v, t.created_by)
    print(f"Indexed {len(tickets)} resolved/closed tickets with {kb.embedder.name}; store has {kb.store.count()}.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
