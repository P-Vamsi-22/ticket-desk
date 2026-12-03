"""Vector store: one Chroma collection of resolved tickets (cosine distance), one vector per ticket."""
import re
from functools import lru_cache

import chromadb

from app import config


class TicketVectorStore:
    def __init__(self, client, name: str):
        self._collection = client.get_or_create_collection(
            name, embedding_function=None, configuration={"hnsw": {"space": "cosine"}}
        )

    def upsert(self, ticket_id: int, vector: list[float], created_by: int) -> None:
        self._collection.upsert(ids=[str(ticket_id)], embeddings=[vector],
                                metadatas=[{"created_by": created_by}])

    def remove(self, ticket_id: int) -> None:
        self._collection.delete(ids=[str(ticket_id)])

    def count(self) -> int:
        return self._collection.count()

    def nearest(self, vector: list[float], k: int, only_owner: int | None = None) -> list[tuple[int, float]]:
        """[(ticket_id, cosine similarity)] best first. only_owner limits results to one user's tickets."""
        if self.count() == 0:
            return []
        where = {"created_by": only_owner} if only_owner is not None else None
        res = self._collection.query(query_embeddings=[vector], n_results=k, where=where)
        return [(int(i), 1.0 - d) for i, d in zip(res["ids"][0], res["distances"][0], strict=False)]


def collection_name(embedder_name: str) -> str:
    # One collection per embedding model, so vectors of different sizes never mix.
    return "resolved-tickets-" + re.sub(r"[^a-zA-Z0-9._-]", "-", embedder_name)


@lru_cache(maxsize=4)
def get_store(embedder_name: str) -> TicketVectorStore:
    return TicketVectorStore(chromadb.PersistentClient(path=config.KB_DIR), collection_name(embedder_name))
