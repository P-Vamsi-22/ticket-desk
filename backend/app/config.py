"""Settings. Secrets come from the environment (or a local .env file, which is git-ignored), never from code."""
import os
from pathlib import Path

ENV_FILE = Path(__file__).resolve().parent.parent / ".env"


def _load_env_file() -> None:
    # Tiny .env reader: KEY=VALUE lines. Real environment variables win.
    if not ENV_FILE.exists():
        return
    for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip())


_load_env_file()

JWT_SECRET = os.environ.get("JWT_SECRET", "")
if len(JWT_SECRET) < 32:
    raise RuntimeError(
        "JWT_SECRET is missing or too short (need 32+ chars). Copy .env.example to .env and set it."
    )

JWT_ALGORITHM = "HS256"
ACCESS_TOKEN_MINUTES = int(os.environ.get("ACCESS_TOKEN_MINUTES", "30"))

# Brute-force protection for /auth/token
MAX_FAILED_LOGINS = 5
LOCKOUT_SECONDS = 300

# Browser origins allowed to call the API (CORS). The Playwright run uses its own UI port.
CORS_ORIGINS = [
    origin.strip()
    for origin in os.environ.get(
        "CORS_ORIGINS", "http://localhost:5174,http://127.0.0.1:5174"
    ).split(",")
    if origin.strip()
]

# AI triage (spec 003). The key is read from the environment / .env only (FR-010).
GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-2.5-flash")
# "gemini" (real model) or "fake" (keyword-based, no network: Playwright and offline demos)
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "gemini").strip().lower()
# Per attempt; 2 attempts + 1 s backoff keeps a suggestion under 25 s (research R3).
LLM_TIMEOUT_SECONDS = float(os.environ.get("LLM_TIMEOUT_SECONDS", "12"))

# Knowledge-base search (spec 006): "similar resolved tickets" with embeddings.
GEMINI_EMBED_MODEL = os.environ.get("GEMINI_EMBED_MODEL", "gemini-embedding-001")
EMBED_DIMENSIONS = int(os.environ.get("EMBED_DIMENSIONS", "768"))
# Where Chroma keeps the vectors (git-ignored). Rebuild any time: uv run python -m app.kb.reindex
KB_DIR = os.environ.get("KB_DIR", str(Path(__file__).resolve().parent.parent / ".chroma"))
# Suggestions below this cosine similarity are not shown. Tuned on the 10-query evaluation
# (gemini-embedding-001): correct matches 0.72-0.84, unrelated second places 0.59-0.65.
KB_MIN_SCORE = float(os.environ.get("KB_MIN_SCORE", "0.68"))
# Cache query vectors in memory, so opening the same ticket again skips the embedding call.
# Set KB_QUERY_CACHE=0 to measure the uncached ("before") latency.
KB_QUERY_CACHE = os.environ.get("KB_QUERY_CACHE", "1") != "0"

# Day 18: observability.
# OTLP endpoint for traces (Jaeger in Docker Compose: http://jaeger:4318). Unset = tracing off.
OTEL_EXPORTER_OTLP_ENDPOINT = os.environ.get("OTEL_EXPORTER_OTLP_ENDPOINT", "")
OTEL_SERVICE_NAME = os.environ.get("OTEL_SERVICE_NAME", "ticket-api")
LOG_FORMAT = os.environ.get("LOG_FORMAT", "text")  # "json" = one JSON object per line (Compose)
# LLM price in USD per 1M tokens, for the "LLM cost per day" panel. Set to your model's current price.
LLM_PRICE_INPUT_PER_M = float(os.environ.get("LLM_PRICE_INPUT_PER_M", "0.10"))
LLM_PRICE_OUTPUT_PER_M = float(os.environ.get("LLM_PRICE_OUTPUT_PER_M", "0.40"))
