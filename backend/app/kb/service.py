"""Spec 006: index resolved tickets and find the most similar ones for a ticket.

- A ticket is embedded when it becomes Resolved/Closed and removed when it is reopened or deleted.
- Text sent to the embedding API is PII-masked (same masking as spec 003).
- Employees only ever get their own resolved tickets back; agents get all (FR-005).
- If the embedding service fails, the endpoint answers "unavailable" – the ticket page still works.
"""
import logging
import time
from collections import OrderedDict
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app import config
from app.deps import is_agent
from app.kb.embedder import Embedder, EmbeddingError, get_embedder
from app.kb.store import TicketVectorStore, get_store
from app.models import Ticket, TicketStatus, User
from app.observability import llm_span
from app.triage.pii import mask_pii, prepare_text

log = logging.getLogger("app.kb")
RESOLVED = (TicketStatus.RESOLVED, TicketStatus.CLOSED)
TOP_K = 3
MAX_RESOLUTION = 240
_QUERY_CACHE_SIZE = 256


@dataclass
class KnowledgeBase:
    embedder: Embedder | None
    store: TicketVectorStore | None
    _query_cache: OrderedDict = field(default_factory=OrderedDict)

    @property
    def available(self) -> bool:
        return self.embedder is not None and self.store is not None

    def query_vector(self, text: str) -> list[float]:
        """Embed a query; repeated queries (same ticket opened again) come from a small cache."""
        key = (self.embedder.name, text)
        if not config.KB_QUERY_CACHE:
            with llm_span("embeddings", self.embedder.name, "similar_tickets"):
                return self.embedder.embed([text], "query")[0]
        if key in self._query_cache:
            self._query_cache.move_to_end(key)
            return self._query_cache[key]
        with llm_span("embeddings", self.embedder.name, "similar_tickets"):
            vector = self.embedder.embed([text], "query")[0]
        self._query_cache[key] = vector
        if len(self._query_cache) > _QUERY_CACHE_SIZE:
            self._query_cache.popitem(last=False)
        return vector


_kb: KnowledgeBase | None = None


def get_kb() -> KnowledgeBase:
    """FastAPI dependency (overridden in tests)."""
    global _kb
    if _kb is None:
        embedder = get_embedder()
        _kb = KnowledgeBase(embedder, get_store(embedder.name) if embedder else None)
    return _kb


def _resolution(ticket: Ticket) -> str | None:
    if not ticket.comments:
        return None
    text = ticket.comments[-1].body.strip()
    return text if len(text) <= MAX_RESOLUTION else text[: MAX_RESOLUTION - 1] + "…"


def query_text(ticket: Ticket) -> str:
    title, description = prepare_text(ticket.title, ticket.description)
    return f"{title}\n{description}"


def document_text(ticket: Ticket) -> str:
    """What is embedded for a resolved ticket: problem + how it was fixed (PII masked)."""
    resolution = _resolution(ticket)
    text = query_text(ticket)
    return f"{text}\nResolution: {mask_pii(resolution)}" if resolution else text


@dataclass
class IndexJob:
    """Plain data, so the job can run after the response without the request's DB session."""

    ticket_id: int
    created_by: int
    text: str | None  # None = remove from the index


def job_for(ticket: Ticket) -> IndexJob:
    if ticket.status in RESOLVED:
        return IndexJob(ticket.id, ticket.created_by, document_text(ticket))
    return IndexJob(ticket.id, ticket.created_by, None)


def run_index_job(kb: KnowledgeBase, job: IndexJob) -> bool:
    """Best effort: a failed embedding is logged; `python -m app.kb.reindex` can repair the index."""
    if not kb.available:
        return False
    try:
        if job.text is None:
            kb.store.remove(job.ticket_id)
        else:
            with llm_span("embeddings", kb.embedder.name, "kb_index"):
                vector = kb.embedder.embed([job.text], "document")[0]
            kb.store.upsert(job.ticket_id, vector, job.created_by)
    except EmbeddingError as exc:
        log.warning("kb_index ticket=%s ok=False error=%s", job.ticket_id, exc)
        return False
    log.info("kb_index ticket=%s action=%s", job.ticket_id, "remove" if job.text is None else "upsert")
    return True


@dataclass
class SimilarResult:
    source: str  # "ai" | "unavailable"
    items: list[dict]
    embed_ms: int = 0
    search_ms: int = 0


def find_similar(kb: KnowledgeBase, db: Session, user: User, ticket: Ticket, k: int = TOP_K) -> SimilarResult:
    if not kb.available:
        return SimilarResult("unavailable", [])
    started = time.perf_counter()
    try:
        vector = kb.query_vector(query_text(ticket))
    except EmbeddingError as exc:
        log.warning("kb_similar ticket=%s source=unavailable error=%s", ticket.id, exc)
        return SimilarResult("unavailable", [])
    embedded = time.perf_counter()
    owner = None if is_agent(user) else user.id
    hits = [(tid, score) for tid, score in kb.store.nearest(vector, k + 1, only_owner=owner)
            if tid != ticket.id and score >= kb.embedder.min_score]
    # One query for the tickets + one for all their comments (no N+1 per suggestion).
    stmt = select(Ticket).where(Ticket.id.in_([tid for tid, _ in hits])).options(selectinload(Ticket.comments))
    rows = {t.id: t for t in db.scalars(stmt)}
    items = []
    for tid, score in hits:
        t = rows.get(tid)
        if t is None or t.status not in RESOLVED:  # deleted or reopened since it was indexed
            continue
        items.append({
            "id": t.id, "title": t.title, "status": t.status.value, "priority": t.priority.value,
            "category": t.category.value if t.category else None,
            "score": round(score, 3), "resolution": _resolution(t),
        })
    done = time.perf_counter()
    result = SimilarResult("ai", items[:k], int((embedded - started) * 1000), int((done - embedded) * 1000))
    log.info("kb_similar ticket=%s user=%s results=%s embed_ms=%s search_ms=%s",
             ticket.id, user.id, len(result.items), result.embed_ms, result.search_ms)
    return result
