"""Spec 003 research R3: the real Gemini client maps HTTP results to safe error codes.

Uses a fake HTTP layer (httpx.MockTransport) – no network, no key needed.
"""
import json

import httpx
import pytest
from google import genai
from google.genai import types

from app.llm import GeminiClient, LLMError, StreamUsage


def client_answering(handler) -> GeminiClient:
    llm = GeminiClient("test-key", "gemini-test", timeout_seconds=5)
    llm._client = genai.Client(
        api_key="test-key",
        http_options=types.HttpOptions(httpx_client=httpx.Client(transport=httpx.MockTransport(handler))),
    )
    return llm


def ok(request: httpx.Request) -> httpx.Response:
    body = json.loads(request.content)
    assert body["systemInstruction"]["parts"][0]["text"] == "SYS"  # system prompt sent separately
    assert body["generationConfig"]["responseMimeType"] == "application/json"
    assert "test-key" not in request.content.decode()  # key goes in a header, not the body
    return httpx.Response(200, json={
        "candidates": [{"content": {"role": "model", "parts": [{"text": '{"category": "BUG"}'}]}}],
        "usageMetadata": {"promptTokenCount": 42, "candidatesTokenCount": 7, "totalTokenCount": 49},
    })


def test_success_returns_text_and_token_usage():
    resp = client_answering(ok).generate_json("SYS", "USER", {"type": "object"})
    assert resp.text == '{"category": "BUG"}'
    assert (resp.input_tokens, resp.output_tokens, resp.model) == (42, 7, "gemini-test")


@pytest.mark.parametrize(
    "status, code, retryable",
    [(429, "rate_limited", True), (500, "server_error", True), (503, "server_error", True),
     (400, "client_error", False), (403, "client_error", False)],
)
def test_http_errors_become_safe_codes(status, code, retryable):
    def fail(request):
        return httpx.Response(status, json={"error": {"code": status, "message": "x", "status": "X"}})

    with pytest.raises(LLMError) as exc:
        client_answering(fail).generate_json("SYS", "USER", {"type": "object"})
    assert exc.value.code == code and exc.value.retryable is retryable
    assert "test-key" not in str(exc.value)


def test_timeout_becomes_timeout_code():
    def slow(request):
        raise httpx.ReadTimeout("timed out", request=request)

    with pytest.raises(LLMError) as exc:
        client_answering(slow).generate_json("SYS", "USER", {"type": "object"})
    assert exc.value.code == "timeout" and exc.value.retryable


def test_stream_yields_text_and_records_usage():
    chunks = [
        {"candidates": [{"content": {"role": "model", "parts": [{"text": "Hello "}]}}]},
        {"candidates": [{"content": {"role": "model", "parts": [{"text": "world"}]}}],
         "usageMetadata": {"promptTokenCount": 12, "candidatesTokenCount": 2, "totalTokenCount": 14}},
    ]
    sse = "".join(f"data: {json.dumps(c)}\r\n\r\n" for c in chunks)

    def stream(request):
        return httpx.Response(200, text=sse, headers={"content-type": "text/event-stream"})

    usage = StreamUsage()
    assert "".join(client_answering(stream).stream_text("SYS", "USER", usage)) == "Hello world"
    assert (usage.input_tokens, usage.output_tokens) == (12, 2)
