"""Day 14 – the same prompt through the OpenAI Python SDK (Gemini's OpenAI-compatible endpoint).

Compare the request and response shapes with 01_first_call.py.

    uv run python scripts/day14/02_openai_compat.py
"""
import time

from openai import OpenAI

from _setup import API_KEY, MODEL, PROMPT, SYSTEM

client = OpenAI(
    api_key=API_KEY,
    base_url="https://generativelanguage.googleapis.com/v1beta/openai/",
    timeout=20.0,
    max_retries=0,
)

started = time.perf_counter()
response = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": SYSTEM},  # OpenAI style: system is a message in the list
        {"role": "user", "content": PROMPT},
    ],
)
latency_ms = int((time.perf_counter() - started) * 1000)

print("Response:", response.choices[0].message.content.strip(), "\n")
print(f"Tokens:   prompt {response.usage.prompt_tokens} | completion {response.usage.completion_tokens} "
      f"| total {response.usage.total_tokens}")
print(f"Latency:  {latency_ms} ms\n")
print("Shape comparison")
print("  google-genai : generate_content(model, contents=user, config.system_instruction=system)")
print("                 -> response.text, response.usage_metadata.prompt_token_count / candidates_token_count")
print("  openai SDK   : chat.completions.create(model, messages=[system, user])")
print("                 -> response.choices[0].message.content, response.usage.prompt_tokens / completion_tokens")
