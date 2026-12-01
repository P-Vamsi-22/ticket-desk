"""Scripted LLM for tests: no network, no cost (spec 003 research R8)."""
import json

from app.llm import LLMError, LLMResponse, StreamUsage


def answer(category="ACCESS", priority="HIGH", reason="Cannot log in.", reply=None) -> str:
    data = {"category": category, "priority": priority, "reason": reason}
    if reply is not None:
        data["reply"] = reply
    return json.dumps(data)


class ScriptedLLM:
    """Each call takes the next item: a JSON string (returned) or an LLMError (raised)."""

    model = "scripted-test-model"

    def __init__(self, *script, stream=("Hello ", "there.")):
        self.script = list(script)
        self.stream = list(stream)
        self.calls: list[tuple[str, str]] = []

    def generate_json(self, system: str, user: str, schema: dict) -> LLMResponse:
        self.calls.append((system, user))
        item = self.script.pop(0) if self.script else answer()
        if isinstance(item, LLMError):
            raise item
        return LLMResponse(item, self.model, input_tokens=100, output_tokens=20)

    def stream_text(self, system: str, user: str, usage: StreamUsage):
        self.calls.append((system, user))
        usage.model, usage.input_tokens, usage.output_tokens = self.model, 50, len(self.stream)
        for piece in self.stream:
            if isinstance(piece, LLMError):
                raise piece
            yield piece
