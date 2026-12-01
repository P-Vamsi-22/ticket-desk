"""Day 14 check – timeout, 429 and bad key are handled gracefully; the key comes from env.

Uses the app's own client + retry/fallback code (app/llm.py, app/triage/service.py).

    uv run python scripts/day14/03_errors.py
"""
import httpx
from google import genai
from google.genai import types

from _setup import API_KEY, MODEL, PROMPT, SYSTEM
from app.llm import GeminiClient
from app.triage.service import FALLBACK_MESSAGE, call_with_retry

user = f"<ticket>\nTitle: No internet\n\nDescription:\n{PROMPT}\n</ticket>"


def show(name: str, llm) -> None:
    waits = []
    result, stats = call_with_retry(llm, SYSTEM, user, want_reply=False, sleep=waits.append)
    outcome = f"{result.category.value}/{result.priority.value}" if result else f"FALLBACK -> {FALLBACK_MESSAGE}"
    print(f"{name:<22} attempts={stats['attempts']} error={stats['error']} waits={waits} -> {outcome}")


# 1) Normal call
show("1 normal", GeminiClient(API_KEY, MODEL, timeout_seconds=20))

# 2) Timeout: 1 ms is far too short, so every attempt times out → retry once → fallback
show("2 timeout (1 ms)", GeminiClient(API_KEY, MODEL, timeout_seconds=0.001))

# 3) Rate limit: a fake HTTP layer answers 429 like Gemini does when the quota is used up
def always_429(request: httpx.Request) -> httpx.Response:
    return httpx.Response(429, json={"error": {"code": 429, "message": "Resource exhausted (simulated)",
                                               "status": "RESOURCE_EXHAUSTED"}})

limited = GeminiClient(API_KEY, MODEL, timeout_seconds=20)
limited._client = genai.Client(api_key=API_KEY, http_options=types.HttpOptions(
    httpx_client=httpx.Client(transport=httpx.MockTransport(always_429))))
show("3 rate limited (429)", limited)

# 4) Wrong key: a 4xx that retrying cannot fix → no retry, fallback; the key is never printed
show("4 wrong API key", GeminiClient("not-a-real-key", MODEL, timeout_seconds=20))
