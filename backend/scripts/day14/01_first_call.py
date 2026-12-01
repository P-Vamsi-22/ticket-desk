"""Day 14 – first call: system prompt + user message; print the text and token usage.

    cd backend
    uv run python scripts/day14/01_first_call.py
"""
import time

from google import genai
from google.genai import types

from _setup import API_KEY, MODEL, PROMPT, SYSTEM

client = genai.Client(api_key=API_KEY, http_options=types.HttpOptions(timeout=20_000))  # 20 s

started = time.perf_counter()
response = client.models.generate_content(
    model=MODEL,
    contents=PROMPT,  # the user message
    config=types.GenerateContentConfig(system_instruction=SYSTEM),
)
latency_ms = int((time.perf_counter() - started) * 1000)

usage = response.usage_metadata
print(f"Model:    {MODEL}")
print(f"System:   {SYSTEM}")
print(f"User:     {PROMPT}\n")
print("Response:", response.text.strip(), "\n")
print(f"Tokens:   input {usage.prompt_token_count} | output {usage.candidates_token_count} "
      f"| thinking {usage.thoughts_token_count or 0} | total {usage.total_token_count}")
print(f"Latency:  {latency_ms} ms")
