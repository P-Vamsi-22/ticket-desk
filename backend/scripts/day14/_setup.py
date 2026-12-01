"""Shared setup for the Day 14 practice scripts: load backend/.env, never print the key."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app import config  # noqa: E402  (reads backend/.env into the environment)

if not config.GEMINI_API_KEY:
    sys.exit("GEMINI_API_KEY is missing – add it to backend/.env (never put it in code).")

API_KEY = config.GEMINI_API_KEY
MODEL = config.GEMINI_MODEL
SYSTEM = "You are a concise IT support assistant. Answer in at most three sentences."
PROMPT = "My laptop says 'no internet' but my phone works on the same Wi-Fi. What should I check first?"
