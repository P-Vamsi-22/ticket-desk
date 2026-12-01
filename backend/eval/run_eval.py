"""Evaluate AI triage on 20 synthetic tickets (spec 003 US5, FR-011, SC-001/002/005).

    cd backend
    uv run python eval/run_eval.py          # real model from .env (GEMINI_API_KEY, GEMINI_MODEL)
    uv run python eval/run_eval.py --fake   # keyword fake, no network (checks the script itself)

Writes eval/results.csv and eval/summary.md and prints the table + summary.
Uses the same masking, prompt, schema and retry code as the app.
"""
import argparse
import csv
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import config  # noqa: E402  (loads backend/.env)
from app.llm import GeminiClient, KeywordFakeLLM  # noqa: E402
from app.triage.pii import contains_pii, prepare_text  # noqa: E402
from app.triage.prompt import PROMPT_VERSION, system_prompt, ticket_message  # noqa: E402
from app.triage.service import call_with_retry  # noqa: E402

HERE = Path(__file__).resolve().parent
FIELDS = ["id", "expected", "suggested", "priority", "correct", "valid", "attempts",
          "input_tokens", "output_tokens", "latency_ms", "pii_sent", "error", "title"]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--fake", action="store_true", help="use the keyword fake (no network)")
    parser.add_argument("--pause", type=float, default=0.5, help="seconds between calls (rate limits)")
    args = parser.parse_args()

    if args.fake:
        llm = KeywordFakeLLM()
    elif not config.GEMINI_API_KEY:
        print("GEMINI_API_KEY is not set in backend/.env – run with --fake or add the key.")
        return 1
    else:
        llm = GeminiClient(config.GEMINI_API_KEY, config.GEMINI_MODEL, config.LLM_TIMEOUT_SECONDS)

    tickets = json.loads((HERE / "tickets.json").read_text(encoding="utf-8"))
    rows = []
    for t in tickets:
        title, description = prepare_text(t["title"], t["description"])
        user_msg = ticket_message(title, description, want_reply=False)
        started = time.perf_counter()
        result, stats = call_with_retry(llm, system_prompt(), user_msg, want_reply=False)
        latency_ms = int((time.perf_counter() - started) * 1000)
        suggested = result.category.value if result else ""
        rows.append({
            "id": t["id"], "expected": t["expected"], "suggested": suggested,
            "priority": result.priority.value if result else "",
            "correct": "yes" if suggested == t["expected"] else "no",
            "valid": "yes" if result else "no", "attempts": stats["attempts"],
            "input_tokens": stats["input_tokens"] or 0, "output_tokens": stats["output_tokens"] or 0,
            "latency_ms": latency_ms, "pii_sent": "yes" if contains_pii(user_msg) else "no",
            "error": stats["error"] or "", "title": t["title"],
        })
        print(f"{t['id']:>2}  {t['expected']:<8} {suggested or '-':<8} {rows[-1]['correct']:<3} "
              f"{latency_ms:>6} ms  {rows[-1]['input_tokens']:>5}/{rows[-1]['output_tokens']:<5}  {t['title']}")
        if args.pause and not args.fake:
            time.sleep(args.pause)

    n = len(rows)
    correct = sum(r["correct"] == "yes" for r in rows)
    valid = sum(r["valid"] == "yes" for r in rows)
    first_try = sum(r["valid"] == "yes" and r["attempts"] == 1 for r in rows)
    pii = sum(r["pii_sent"] == "yes" for r in rows)
    avg_latency = sum(r["latency_ms"] for r in rows) / n
    tokens_in = sum(r["input_tokens"] for r in rows)
    tokens_out = sum(r["output_tokens"] for r in rows)
    summary = {
        "model": llm.model, "prompt": PROMPT_VERSION, "tickets": n,
        "category_accuracy": f"{correct}/{n} = {correct / n:.0%}",
        "valid_output": f"{valid}/{n} = {valid / n:.0%} ({first_try} on the first attempt)",
        "pii_sent": pii, "avg_latency_ms": round(avg_latency),
        "max_latency_ms": max(r["latency_ms"] for r in rows),
        "tokens_in": tokens_in, "tokens_out": tokens_out,
        "pass": correct / n >= 0.8 and valid / n >= 0.95 and pii == 0,
    }

    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    lines = ["# Triage evaluation", "", *(f"- **{k}**: {v}" for k, v in summary.items()), "",
             "| # | Expected | Suggested | Priority | Correct | Valid | Tokens in/out | Latency (ms) |",
             "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    lines += [f"| {r['id']} | {r['expected']} | {r['suggested'] or '–'} | {r['priority'] or '–'} | "
              f"{r['correct']} | {r['valid']} | {r['input_tokens']}/{r['output_tokens']} | {r['latency_ms']} |"
              for r in rows]
    (HERE / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print("\n" + "\n".join(f"{k}: {v}" for k, v in summary.items()))
    print(f"\nWrote {HERE / 'results.csv'} and {HERE / 'summary.md'}")
    return 0 if summary["pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
