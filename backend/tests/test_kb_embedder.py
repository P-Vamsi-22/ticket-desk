"""Spec 006: the Gemini embedder with a mocked client (no network) + the hashing fake."""
import math
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app import config
from app.kb import embedder as emb_mod
from app.kb.embedder import EmbeddingError, GeminiEmbedder, HashingEmbedder


def gemini_with(response=None, error=None) -> GeminiEmbedder:
    e = GeminiEmbedder(api_key="test-key", model="gemini-embedding-001", dimensions=3, timeout_seconds=1)
    e._client = Mock()
    if error:
        e._client.models.embed_content.side_effect = error
    else:
        e._client.models.embed_content.return_value = response
    return e


def response(*vectors):
    return SimpleNamespace(embeddings=[SimpleNamespace(values=list(v)) for v in vectors])


def test_vectors_are_normalised_and_task_type_is_set():
    e = gemini_with(response([3, 4, 0], [0, 0, 2]))
    out = e.embed(["a", "b"], "document")
    assert out[0] == pytest.approx([0.6, 0.8, 0.0]) and out[1] == pytest.approx([0, 0, 1])
    kwargs = e._client.models.embed_content.call_args.kwargs
    assert kwargs["model"] == "gemini-embedding-001" and kwargs["contents"] == ["a", "b"]
    assert kwargs["config"].task_type == "RETRIEVAL_DOCUMENT" and kwargs["config"].output_dimensionality == 3
    assert e.min_score == config.KB_MIN_SCORE
    e._client.models.embed_content.return_value = response([1, 0, 0])
    e.embed(["q"], "query")
    assert e._client.models.embed_content.call_args.kwargs["config"].task_type == "RETRIEVAL_QUERY"


@pytest.mark.parametrize("error", [TimeoutError("slow"), ConnectionError("down"), RuntimeError("429")])
def test_service_errors_become_embedding_error(error):
    with pytest.raises(EmbeddingError):
        gemini_with(error=error).embed(["a"], "query")


@pytest.mark.parametrize("bad", [response(), response([1, 0, 0], []), SimpleNamespace(embeddings=None)])
def test_missing_or_empty_vectors_are_rejected(bad):
    with pytest.raises(EmbeddingError, match="bad_response"):
        gemini_with(bad).embed(["a", "b"], "document")


def test_hashing_embedder_is_deterministic_and_unit_length():
    h = HashingEmbedder()
    a, b, c = h.embed(["VPN drops", "VPN drops", "Printer jam"], "document")
    assert a == b and math.isclose(sum(x * x for x in a), 1.0)
    assert sum(x * y for x, y in zip(a, c, strict=False)) < sum(x * y for x, y in zip(a, b, strict=False))
    assert h.embed(["the and"], "query")[0]  # only stop words -> still a valid vector


def test_get_embedder_choices(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "fake")
    assert isinstance(emb_mod.get_embedder(), HashingEmbedder)
    monkeypatch.setattr(config, "LLM_PROVIDER", "gemini")
    monkeypatch.setattr(config, "GEMINI_API_KEY", "")
    assert emb_mod.get_embedder() is None
