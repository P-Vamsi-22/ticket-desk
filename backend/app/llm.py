"""One small LLM client interface (spec 003, research R1/R3/R8).

The app only talks to `LLMClient`; `GeminiClient` is the real provider, `KeywordFakeLLM` is a
deterministic stand-in for E2E tests and offline demos. Swapping providers = one new class here.
"""
from __future__ import annotations

import json
import re
from collections.abc import Iterator
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Protocol

import httpx

from app import config

try:  # google-genai uses httpx2 (a drop-in fork of httpx) when it is installed
    import httpx2
except ImportError:  # pragma: no cover
    httpx2 = None

_TIMEOUT_ERRORS = (httpx.TimeoutException,) + ((httpx2.TimeoutException,) if httpx2 else ())
_NETWORK_ERRORS = (httpx.HTTPError,) + ((httpx2.HTTPError,) if httpx2 else ())


class LLMError(Exception):
    """A failed call. `code` is a short, safe label (never the key or the ticket text)."""

    RETRYABLE = frozenset({"timeout", "rate_limited", "server_error", "network_error"})

    def __init__(self, code: str):
        super().__init__(code)
        self.code = code

    @property
    def retryable(self) -> bool:
        return self.code in self.RETRYABLE


@dataclass
class LLMResponse:
    text: str
    model: str
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass
class StreamUsage:
    """Filled in by `stream_text` when the stream ends."""

    model: str = ""
    input_tokens: int | None = None
    output_tokens: int | None = None
    extra: dict = field(default_factory=dict)


class LLMClient(Protocol):
    model: str

    def generate_json(self, system: str, user: str, schema: dict) -> LLMResponse: ...

    def stream_text(self, system: str, user: str, usage: StreamUsage) -> Iterator[str]: ...


def _error_code_for_status(status: int | None) -> str:
    if status == 429:
        return "rate_limited"
    if status is not None and status >= 500:
        return "server_error"
    return "client_error"  # bad key, bad request, blocked: retrying will not help


class GeminiClient:
    """Google Gemini via the official google-genai SDK. SDK retries are off; we retry ourselves."""

    def __init__(self, api_key: str, model: str, timeout_seconds: float):
        from google import genai
        from google.genai import types

        self._types = types
        self.model = model
        self._client = genai.Client(
            api_key=api_key,
            http_options=types.HttpOptions(timeout=max(1, int(timeout_seconds * 1000))),
        )

    def _call(self, fn):
        from google.genai import errors

        try:
            return fn()
        except errors.APIError as exc:
            raise LLMError(_error_code_for_status(exc.code)) from None
        except _TIMEOUT_ERRORS:
            raise LLMError("timeout") from None
        except _NETWORK_ERRORS:
            raise LLMError("network_error") from None

    @staticmethod
    def _usage(resp) -> tuple[int | None, int | None]:
        usage = getattr(resp, "usage_metadata", None)
        if usage is None:
            return None, None
        out = (usage.candidates_token_count or 0) + (usage.thoughts_token_count or 0)
        return usage.prompt_token_count, out or None

    def generate_json(self, system: str, user: str, schema: dict) -> LLMResponse:
        cfg = self._types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            response_json_schema=schema,
        )
        resp = self._call(
            lambda: self._client.models.generate_content(model=self.model, contents=user, config=cfg)
        )
        tokens_in, tokens_out = self._usage(resp)
        return LLMResponse(resp.text or "", self.model, tokens_in, tokens_out)

    def stream_text(self, system: str, user: str, usage: StreamUsage) -> Iterator[str]:
        cfg = self._types.GenerateContentConfig(system_instruction=system)
        usage.model = self.model
        stream = self._call(
            lambda: self._client.models.generate_content_stream(
                model=self.model, contents=user, config=cfg
            )
        )
        iterator = iter(stream)
        while True:
            chunk = self._call(lambda: next(iterator, None))
            if chunk is None:
                return
            if getattr(chunk, "usage_metadata", None) is not None:
                usage.input_tokens, usage.output_tokens = self._usage(chunk)
            if chunk.text:
                yield chunk.text


# --- Offline stand-in --------------------------------------------------------------------------

_KEYWORDS = [
    ("ACCESS", ("log in", "login", "password", "sign in", "locked", "2fa", "access")),
    ("BILLING", ("invoice", "billing", "charged", "refund", "payment", "subscription")),
    ("FEATURE", ("feature", "would be nice", "please add", "request", "export to")),
    ("HOWTO", ("how do i", "how to", "where can i", "is it possible")),
    ("BUG", ("error", "crash", "broken", "not working", "fails", "bug", "500")),
]
_HIGH = ("cannot", "can't", "urgent", "all users", "down", "locked", "charged twice")


class KeywordFakeLLM:
    """Deterministic fake (LLM_PROVIDER=fake): picks a category from keywords. No network."""

    model = "fake-keyword"

    def _classify(self, text: str) -> tuple[str, str]:
        low = text.lower()
        category = next((c for c, words in _KEYWORDS if any(w in low for w in words)), "OTHER")
        priority = "HIGH" if any(w in low for w in _HIGH) else "MEDIUM" if category == "BUG" else "LOW"
        return category, priority

    def generate_json(self, system: str, user: str, schema: dict) -> LLMResponse:
        category, priority = self._classify(user)
        data = {"category": category, "priority": priority, "reason": f"Keywords point to {category.lower()}."}
        if "reply" in schema.get("properties", {}):
            data["reply"] = "Thanks for reporting this. We are looking into it and will update you here."
        return LLMResponse(json.dumps(data), self.model, len(user.split()), 20)

    def stream_text(self, system: str, user: str, usage: StreamUsage) -> Iterator[str]:
        usage.model, usage.input_tokens = self.model, len(user.split())
        words = re.findall(r"\S+\s*", "Thanks for reporting this. We are looking into it and will update you here.")
        usage.output_tokens = len(words)
        yield from words


@lru_cache(maxsize=1)
def _gemini() -> GeminiClient:
    return GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL, config.LLM_TIMEOUT_SECONDS)


def get_llm() -> LLMClient | None:
    """FastAPI dependency. None = AI not configured → callers return the manual-triage fallback."""
    if config.LLM_PROVIDER == "fake":
        return KeywordFakeLLM()
    if not config.GEMINI_API_KEY:
        return None
    return _gemini()
