"""Day 17 – check the embedding model works and see what "similar" means in numbers.

    uv run python scripts/day17/01_embed_check.py
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app import config  # noqa: E402
from app.kb.embedder import GeminiEmbedder  # noqa: E402

if not config.GEMINI_API_KEY:
    sys.exit("Set GEMINI_API_KEY in backend/.env")
emb = GeminiEmbedder(config.GEMINI_API_KEY, config.GEMINI_EMBED_MODEL, config.EMBED_DIMENSIONS, 20)
texts = [
    "VPN disconnects every hour",
    "My VPN connection keeps dropping",
    "Printer jams on floor 2",
    "The coffee machine is leaking",
]
t0 = time.perf_counter()
docs = emb.embed(texts, "document")
query = emb.embed(["VPN keeps dropping"], "query")[0]
ms = int((time.perf_counter() - t0) * 1000)
print(f"Model {emb.model}, {len(docs[0])} dimensions, 2 calls in {ms} ms\n")
print('Cosine similarity to the query "VPN keeps dropping":')
for text, vec in sorted(zip(texts, docs, strict=False), key=lambda p: -sum(a * b for a, b in zip(query, p[1], strict=False))):
    print(f"  {sum(a * b for a, b in zip(query, vec, strict=False)):.3f}  {text}")
