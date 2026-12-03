"""A scripted stand-in for the LLM in agent tests (no network, no cost, same answer every time).

Each script step is either ("tool", name, args) – the model asks for a tool call – or
("say", text) – the model gives its final answer. "loop" keeps asking for a tool forever.
"""
import json
from collections.abc import AsyncIterator

from agents import Model, ModelResponse, Usage
from openai.types.responses import (
    ResponseFunctionToolCall,
    ResponseOutputMessage,
    ResponseOutputText,
)


class ScriptedAgentModel(Model):
    def __init__(self, *steps, loop: tuple | None = None, error: Exception | None = None):
        self.steps = list(steps)
        self.loop = loop
        self.error = error
        self.calls = 0
        self.seen_inputs: list = []

    async def get_response(self, system_instructions, input, model_settings, tools, output_schema,
                           handoffs, tracing, *, previous_response_id=None, conversation_id=None,
                           prompt=None) -> ModelResponse:
        self.calls += 1
        self.seen_inputs.append(input)
        if self.error is not None:
            raise self.error
        step = self.steps.pop(0) if self.steps else self.loop
        if step is None:
            step = ("say", "done")
        if step[0] == "tool":
            item = ResponseFunctionToolCall(
                id=f"fc_{self.calls}", call_id=f"call_{self.calls}", name=step[1],
                arguments=json.dumps(step[2]), type="function_call", status="completed",
            )
        else:
            item = ResponseOutputMessage(
                id=f"msg_{self.calls}", role="assistant", status="completed", type="message",
                content=[ResponseOutputText(text=step[1], type="output_text", annotations=[])],
            )
        # Day 18: fixed token counts per model turn, so cost tracking can be tested.
        usage = Usage(requests=1, input_tokens=40, output_tokens=10, total_tokens=50)
        return ModelResponse(output=[item], usage=usage, response_id=None)

    def stream_response(self, *args, **kwargs) -> AsyncIterator:  # not used by the app
        raise NotImplementedError
