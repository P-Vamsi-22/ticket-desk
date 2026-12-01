"""Day 14 – stream the answer token by token to the terminal (sync, then async).

    uv run python scripts/day14/05_stream.py
"""
import asyncio
import time

from google import genai
from google.genai import types

from _setup import API_KEY, MODEL, SYSTEM

PROMPT = "Explain in 5 short bullet points how to write a good support ticket."
client = genai.Client(api_key=API_KEY, http_options=types.HttpOptions(timeout=30_000))
config = types.GenerateContentConfig(system_instruction=SYSTEM + " Here you may use up to 5 bullets.")


def sync_stream() -> None:
    print("--- sync stream ---")
    started, first = time.perf_counter(), None
    for chunk in client.models.generate_content_stream(model=MODEL, contents=PROMPT, config=config):
        if chunk.text:
            first = first or time.perf_counter()
            print(chunk.text, end="", flush=True)
    print(f"\n[first text after {int((first - started) * 1000)} ms, "
          f"done after {int((time.perf_counter() - started) * 1000)} ms]\n")


async def async_stream() -> None:
    print("--- async stream ---")
    stream = await client.aio.models.generate_content_stream(model=MODEL, contents=PROMPT, config=config)
    async for chunk in stream:
        if chunk.text:
            print(chunk.text, end="", flush=True)
    print()


sync_stream()
asyncio.run(async_stream())
