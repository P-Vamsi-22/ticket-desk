"""Day 15 check – expose 2 tools (search_tickets, get_ticket) and see which one the model picks.

Pass: the model calls the expected tool first for at least 4 of 5 questions.

    uv run python scripts/day15/02_two_tools_check.py
"""
import json
import time

from google import genai
from google.genai import types

from _setup import API_KEY, MODEL

TICKETS = {
    12: {"title": "Laptop will not boot", "status": "IN_PROGRESS", "priority": "HIGH"},
    14: {"title": "VPN drops every hour", "status": "OPEN", "priority": "MEDIUM"},
    15: {"title": "Printer jam on floor 2", "status": "RESOLVED", "priority": "LOW"},
}

TOOLS = types.Tool(function_declarations=[
    types.FunctionDeclaration(
        name="search_tickets",
        description="Search the user's tickets by key words and/or status. Use when no ticket number is given.",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Key words, e.g. 'laptop'"},
                "status": {"type": "string", "enum": ["OPEN", "IN_PROGRESS", "RESOLVED", "CLOSED"]},
            },
        },
    ),
    types.FunctionDeclaration(
        name="get_ticket",
        description="Get one ticket by its number. Use when the ticket number is known.",
        parameters_json_schema={
            "type": "object",
            "properties": {"ticket_id": {"type": "integer", "minimum": 1}},
            "required": ["ticket_id"],
        },
    ),
])


def run_tool(name: str, args: dict) -> dict:
    if name == "get_ticket":
        t = TICKETS.get(int(args.get("ticket_id", 0)))
        return t or {"error": "not found"}
    words = [w for w in str(args.get("query", "")).lower().split() if w not in {"my", "ticket"}]
    hits = [
        {"id": i, **t} for i, t in TICKETS.items()
        if (not args.get("status") or t["status"] == args["status"])
        and all(w in t["title"].lower() for w in words)
    ]
    return {"tickets": hits}


QUESTIONS = [
    ("What's the status of my laptop ticket?", "search_tickets"),
    ("Show me ticket #14.", "get_ticket"),
    ("Do I have any open tickets?", "search_tickets"),
    ("Who is handling ticket 12 and what priority is it?", "get_ticket"),
    ("Is anything about the printer resolved yet?", "search_tickets"),
]

client = genai.Client(api_key=API_KEY, http_options=types.HttpOptions(timeout=20_000))
config = types.GenerateContentConfig(
    system_instruction="You help users with their IT tickets. Always use a tool; never guess.",
    tools=[TOOLS],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
)

correct = 0
print(f"{'#':<2} {'question':<52} {'expected':<15} {'called':<28} ok")
for n, (question, expected) in enumerate(QUESTIONS, 1):
    contents: list = [types.Content(role="user", parts=[types.Part(text=question)])]
    first_call, answer = None, ""
    for _ in range(4):
        r = client.models.generate_content(model=MODEL, contents=contents, config=config)
        calls = r.function_calls or []
        if not calls:
            answer = (r.text or "").strip()
            break
        contents.append(r.candidates[0].content)
        for c in calls:
            first_call = first_call or f"{c.name}({json.dumps(c.args)})"
            contents.append(types.Content(role="user", parts=[
                types.Part.from_function_response(name=c.name, response={"result": run_tool(c.name, c.args)})
            ]))
    ok = bool(first_call) and first_call.startswith(expected + "(")
    correct += ok
    print(f"{n:<2} {question:<52} {expected:<15} {str(first_call):<28} {'✓' if ok else '✗'}")
    print(f"   answer: {answer[:110]}")
    time.sleep(2)  # stay under the free-tier rate limit

print(f"\nCorrect tool: {correct}/5 -> {'PASS' if correct >= 4 else 'FAIL'} (pass = 4/5)")
