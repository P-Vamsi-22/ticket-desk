"""Day 15 – the full tool-calling loop by hand: a lookup_customer tool defined with a JSON schema.

1) app sends question + tool schema  2) model asks for lookup_customer(...)  3) app runs it
4) app sends the tool result back      5) model writes the final answer

    uv run python scripts/day15/01_tool_loop.py
"""
import json

from google import genai
from google.genai import types

from _setup import API_KEY, MODEL

CUSTOMERS = {
    "C-1001": {"name": "Priya Nair", "company": "Zenith Logistics", "plan": "Business", "open_tickets": 2},
    "C-1002": {"name": "Arjun Mehta", "company": "BlueRiver Foods", "plan": "Starter", "open_tickets": 0},
}

LOOKUP_CUSTOMER = types.FunctionDeclaration(
    name="lookup_customer",
    description="Look up a customer by customer id or by email. Read-only.",
    parameters_json_schema={
        "type": "object",
        "properties": {
            "customer_id": {"type": "string", "pattern": "^C-[0-9]{4}$", "description": "e.g. C-1001"},
        },
        "required": ["customer_id"],
        "additionalProperties": False,
    },
)


def lookup_customer(customer_id: str) -> dict:
    return CUSTOMERS.get(customer_id) or {"error": f"No customer {customer_id}"}


client = genai.Client(api_key=API_KEY, http_options=types.HttpOptions(timeout=20_000))
config = types.GenerateContentConfig(
    system_instruction="You are a support assistant. Use tools for customer data; never guess.",
    tools=[types.Tool(function_declarations=[LOOKUP_CUSTOMER])],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)
question = "Which plan is customer C-1001 on, and how many open tickets do they have?"
contents: list = [types.Content(role="user", parts=[types.Part(text=question)])]
print(f"[1] app -> model : {question!r} + tool schema 'lookup_customer'")

for _turn in range(1, 5):  # max steps, so a confused model cannot loop forever
    response = client.models.generate_content(model=MODEL, contents=contents, config=config)
    calls = response.function_calls or []
    if not calls:
        print(f"[5] model -> app : final answer\n    {response.text.strip()}")
        break
    contents.append(response.candidates[0].content)  # keep the model's tool request in the history
    for call in calls:
        print(f"[2] model -> app : tool_use {call.name}({json.dumps(call.args)})")
        result = lookup_customer(**call.args) if call.name == "lookup_customer" else {"error": "unknown tool"}
        print(f"[3] app runs tool: {json.dumps(result)}")
        contents.append(types.Content(role="user", parts=[
            types.Part.from_function_response(name=call.name, response={"result": result})
        ]))
        print("[4] app -> model : tool_result sent back")
else:
    print("Stopped: step limit reached")
