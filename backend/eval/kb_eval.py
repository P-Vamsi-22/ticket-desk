"""Spec 006 – Mini-Project 2 evaluation: 10 queries against 20 resolved tickets, real Gemini embeddings.

Builds a fresh demo database + in-memory vector store, indexes the 20 resolved tickets, then runs
10 new tickets through the same code the API uses (find_similar). For each query it prints the top 3
with scores; "expected" is my own judgement of the right match, written before running.
Writes eval/kb_results.csv and eval/kb_summary.md (relevance column can be corrected by hand).

    uv run python eval/kb_eval.py            (add --pause 2 on the free tier)
"""
import argparse
import csv
import statistics
import sys
import time
import uuid
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import chromadb  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402

from app import config  # noqa: E402
from app.clock import get_now  # noqa: E402
from app.database import Base  # noqa: E402
from app.kb.embedder import get_embedder  # noqa: E402
from app.kb.service import KnowledgeBase, document_text, find_similar  # noqa: E402
from app.kb.store import TicketVectorStore  # noqa: E402
from app.models import Comment, Ticket, TicketPriority, TicketStatus, User, UserRole  # noqa: E402
from app.sla import compute_due_at  # noqa: E402

HERE = Path(__file__).resolve().parent

LIBRARY = [  # (title, description, how it was fixed)
    ("VPN disconnects every hour", "The VPN client drops the connection at the top of every hour.", "Updated the VPN client to 5.2; the hourly re-key bug is fixed."),
    ("Printer jams on floor 2", "The floor 2 printer jams on every second page.", "Removed torn paper from tray 2 and replaced the pickup roller."),
    ("Outlook keeps asking for my password", "Outlook shows the password prompt again and again.", "Cleared saved credentials in Credential Manager and re-added the account."),
    ("Wi-Fi very slow in meeting room B", "Video calls freeze in room B.", "Moved the room to the 5 GHz access point and removed an old repeater."),
    ("Laptop battery drains in two hours", "Battery goes from 100% to 0 by lunch.", "Battery health was 41%; replaced the battery under warranty."),
    ("External monitor flickers", "Second screen flickers every few seconds.", "Replaced the HDMI cable with a certified one and updated the graphics driver."),
    ("Locked out after too many login attempts", "Account locked after I mistyped my password.", "Unlocked the account in the directory and reset the password with MFA."),
    ("Cannot open the shared finance drive", "Access denied on the S: drive.", "Added the user to the Finance-Readers group; access works after re-login."),
    ("Teams microphone not working", "Others cannot hear me in Teams calls.", "Windows privacy setting blocked the mic for desktop apps; turned it on."),
    ("Payroll portal shows error 500", "Payslip page fails with a server error.", "Portal certificate had expired; vendor renewed it."),
    ("Need Adobe Acrobat installed", "Please install Acrobat for editing PDFs.", "Installed Acrobat Pro from the software centre and assigned a licence."),
    ("Keyboard keys stuck", "Several keys do not respond.", "Replaced the keyboard."),
    ("Laptop is very slow to start", "Takes 10 minutes to reach the desktop.", "Disabled 14 startup apps and replaced the hard disk with an SSD."),
    ("Emails to client bounce back", "Mails to @client.com return undeliverable.", "Client domain had blocked us; asked them to whitelist our mail server."),
    ("Calendar not syncing on phone", "Meetings missing on my phone.", "Removed and re-added the work account on the phone."),
    ("MFA codes not arriving", "No SMS codes when I log in.", "Moved the user to the authenticator app instead of SMS."),
    ("Projector in conference room shows no signal", "Laptop connected but projector says no signal.", "Switched the projector input to HDMI 2 and labelled the cable."),
    ("Software licence expired", "AutoCAD says the licence has expired.", "Renewed the licence and re-activated on the user's machine."),
    ("Browser shows certificate warning on intranet", "Chrome warns the intranet is not secure.", "Installed the company root certificate on the laptop."),
    ("Mouse cursor jumps around", "Cursor moves on its own.", "Replaced the wireless mouse receiver and changed the USB port."),
]

QUERIES = [  # (new ticket title, description, expected library title – my judgement before running)
    ("VPN keeps dropping", "My VPN connection disconnects several times a day.", "VPN disconnects every hour"),
    ("Paper stuck in printer", "The printer near my desk keeps jamming.", "Printer jams on floor 2"),
    ("Outlook password popup", "Outlook asks me to log in again every few minutes.", "Outlook keeps asking for my password"),
    ("People can't hear me on calls", "My voice is not coming through in Teams meetings.", "Teams microphone not working"),
    ("Account locked", "I typed the wrong password a few times and now I can't sign in.", "Locked out after too many login attempts"),
    ("Second screen blinking", "My extra display keeps going black for a second.", "External monitor flickers"),
    ("No access to S: drive", "Getting access denied on the finance share.", "Cannot open the shared finance drive"),
    ("Not getting login codes", "The text message with the verification code never comes.", "MFA codes not arriving"),
    ("Computer takes forever to boot", "My laptop needs ages before I can work.", "Laptop is very slow to start"),
    ("Coffee machine broken", "The coffee machine on floor 3 is leaking.", None),  # no IT match: nothing relevant
]


def main(pause: float) -> None:
    embedder = get_embedder()
    if embedder is None or config.LLM_PROVIDER != "gemini":
        sys.exit("Needs the real model: GEMINI_API_KEY set and LLM_PROVIDER=gemini.")
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    Session = sessionmaker(bind=engine, autoflush=False)
    kb = KnowledgeBase(embedder, TicketVectorStore(chromadb.EphemeralClient(), "eval-" + uuid.uuid4().hex))
    now = get_now()

    with Session() as db:
        agent = User(name="Agnes Agent", email="agnes@demo.test", role=UserRole.AGENT)
        emp = User(name="Ada", email="ada@demo.test", role=UserRole.EMPLOYEE)
        db.add_all([agent, emp])
        db.flush()
        library = []
        for i, (title, desc, fix) in enumerate(LIBRARY):
            created = now - timedelta(days=30 - i)
            t = Ticket(title=title, description=desc, priority=TicketPriority.MEDIUM, status=TicketStatus.RESOLVED,
                       created_by=emp.id, created_at=created, due_at=compute_due_at(created, TicketPriority.MEDIUM))
            db.add(t)
            db.flush()
            db.add(Comment(ticket_id=t.id, author_id=agent.id, body=fix))
            library.append(t)
        db.commit()
        started = time.perf_counter()
        vectors = embedder.embed([document_text(t) for t in library], "document")
        for t, v in zip(library, vectors, strict=False):
            kb.store.upsert(t.id, v, t.created_by)
        index_ms = int((time.perf_counter() - started) * 1000)

        rows, latencies = [], []
        for n, (title, desc, expected) in enumerate(QUERIES, 1):
            q = Ticket(title=title, description=desc, priority=TicketPriority.MEDIUM, status=TicketStatus.OPEN,
                       created_by=emp.id, created_at=now, due_at=compute_due_at(now, TicketPriority.MEDIUM))
            db.add(q)
            db.commit()
            t0 = time.perf_counter()
            res = find_similar(kb, db, agent, q)
            ms = int((time.perf_counter() - t0) * 1000)
            latencies.append(ms)
            top = res.items[0] if res.items else None
            relevant = (top is None) if expected is None else (top is not None and top["title"] == expected)
            rows.append({
                "n": n, "query": title, "expected": expected or "(nothing relevant)",
                "top1": f"{top['title']} ({top['score']:.2f})" if top else "-",
                "top2": f"{res.items[1]['title']} ({res.items[1]['score']:.2f})" if len(res.items) > 1 else "-",
                "top3": f"{res.items[2]['title']} ({res.items[2]['score']:.2f})" if len(res.items) > 2 else "-",
                "relevant": "Y" if relevant else "N", "latency_ms": ms, "source": res.source,
            })
            print(f"{n:>2}. {'✓' if relevant else '✗'} {title:<32} -> {rows[-1]['top1']:<52} | {rows[-1]['top2']} | {ms} ms")
            if pause and n < len(QUERIES):
                time.sleep(pause)

    hits = sum(r["relevant"] == "Y" for r in rows)
    with open(HERE / "kb_results.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    p95 = sorted(latencies)[max(0, int(round(0.95 * len(latencies))) - 1)]
    summary = (
        f"# Similar resolved tickets – 10-query evaluation\n\nEmbedder `{embedder.name}`, min score "
        f"{config.KB_MIN_SCORE}, 20 resolved tickets (indexed in {index_ms} ms).\n\n"
        f"- Relevant top suggestion: **{hits}/10** (target ≥ 7)\n"
        f"- Query latency (uncached, includes the embedding call): median {int(statistics.median(latencies))} ms, "
        f"p95 {p95} ms, max {max(latencies)} ms\n"
        f"- Overall: **{'PASS' if hits >= 7 else 'FAIL'}**\n"
    )
    (HERE / "kb_summary.md").write_text(summary, encoding="utf-8")
    print("\n" + summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--pause", type=float, default=0)
    main(parser.parse_args().pause)
