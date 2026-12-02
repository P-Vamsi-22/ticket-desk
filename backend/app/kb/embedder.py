"""Turn ticket text into vectors. Real: Gemini embeddings. Tests / E2E / offline: a hashing fake."""
import hashlib
import logging
import math
import re
from functools import lru_cache
from typing import Literal, Protocol

from app import config

log = logging.getLogger("app.kb")
Kind = Literal["document", "query"]


class EmbeddingError(Exception):
    """The embedding service failed (down, timeout, bad key). The caller shows 'unavailable'."""


class Embedder(Protocol):
    name: str
    min_score: float  # suggestions below this cosine similarity are hidden (scale differs per model)

    def embed(self, texts: list[str], kind: Kind) -> list[list[float]]: ...


def _normalise(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [v / norm for v in vector]


class GeminiEmbedder:
    """gemini-embedding-001 at 768 dimensions; RETRIEVAL_DOCUMENT vs RETRIEVAL_QUERY task types."""

    def __init__(self, api_key: str, model: str, dimensions: int, timeout_seconds: float):
        from google import genai
        from google.genai import types

        self._types = types
        self._client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=int(timeout_seconds * 1000))
        )
        self.model = model
        self.dimensions = dimensions
        self.name = f"{model}-{dimensions}"
        self.min_score = config.KB_MIN_SCORE

    def embed(self, texts: list[str], kind: Kind) -> list[list[float]]:
        task = "RETRIEVAL_QUERY" if kind == "query" else "RETRIEVAL_DOCUMENT"
        try:
            resp = self._client.models.embed_content(
                model=self.model,
                contents=texts,
                config=self._types.EmbedContentConfig(task_type=task, output_dimensionality=self.dimensions),
            )
        except Exception as exc:  # network, timeout, quota, bad key: never crash the request
            raise EmbeddingError(type(exc).__name__) from exc
        vectors = [e.values for e in (resp.embeddings or [])]
        if len(vectors) != len(texts) or any(not v for v in vectors):
            raise EmbeddingError("bad_response")
        return [_normalise(list(v)) for v in vectors]  # reduced dimensions are not unit length


_WORD = re.compile(r"[a-z0-9]+")
_STOP = {"the", "and", "for", "with", "not", "but", "this", "that", "from", "have", "has", "was",
         "are", "can", "cannot", "can't", "after", "when", "since", "every", "please", "my", "our"}


class HashingEmbedder:
    """Deterministic bag-of-words vectors (no network): shared words -> higher cosine similarity."""

    name = "fake-hashing-256"

    def __init__(self, dimensions: int = 256, min_score: float = 0.3):
        self.dimensions = dimensions
        self.min_score = min_score  # word-overlap scores are lower than real embeddings

    def _words(self, text: str) -> list[str]:
        words = [w for w in _WORD.findall(text.lower()) if len(w) >= 3 and w not in _STOP]
        return [w[:-1] if w.endswith("s") and len(w) > 4 else w for w in words]  # tiny stemming

    def embed(self, texts: list[str], kind: Kind) -> list[list[float]]:
        vectors = []
        for text in texts:
            v = [0.0] * self.dimensions
            for w in self._words(text):
                v[int(hashlib.md5(w.encode()).hexdigest(), 16) % self.dimensions] += 1.0
            vectors.append(_normalise(v) if any(v) else [1.0 / math.sqrt(self.dimensions)] * self.dimensions)
        return vectors


@lru_cache(maxsize=1)
def _gemini() -> GeminiEmbedder:
    return GeminiEmbedder(config.GEMINI_API_KEY, config.GEMINI_EMBED_MODEL, config.EMBED_DIMENSIONS,
                          config.LLM_TIMEOUT_SECONDS)


def get_embedder() -> Embedder | None:
    """Fake when LLM_PROVIDER=fake (tests, E2E), None when no key, otherwise Gemini."""
    if config.LLM_PROVIDER == "fake":
        return HashingEmbedder()
    if not config.GEMINI_API_KEY:
        return None
    return _gemini()
