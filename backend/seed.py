"""Seed the database with fake data. Safe to re-run (skips if users exist).

Day 12: every seeded user can log in with the password in SEED_PASSWORD (.env).
user0@example.com is an AGENT, user1..user7 are EMPLOYEES.
"""

import os
import random
import sys

from sqlalchemy import inspect, select
from sqlalchemy.orm import Session

from app import config  # noqa: F401 - loads .env
from app.database import engine
from app.models import Comment, Ticket, TicketPriority, TicketStatus, User, UserRole
from datetime import timedelta

from app.clock import get_now
from app.security import hash_password
from app.sla import compute_due_at

FIRST_NAMES = ["Ada", "Grace", "Alan", "Edsger", "Barbara", "Donald", "Radia", "Linus"]
LAST_NAMES = ["Lovelace", "Hopper", "Turing", "Dijkstra", "Liskov", "Knuth", "Perlman", "Torvalds"]
TITLES = [
    "Login page crashes on submit",
    "Add dark mode support",
    "Fix typo in settings menu",
    "Slow dashboard load times",
    "Export reports to CSV",
    "Password reset email not sent",
    "Mobile nav overlaps header",
    "Upgrade dependency X to v2",
]
DESCRIPTIONS = [
    "Users report the login form freezes after clicking submit.",
    "Several users requested a dark theme option in preferences.",
    "Minor copy fix needed in the settings sidebar.",
    "Dashboard takes over 5 seconds to render for large accounts.",
    "Need ability to download monthly reports as CSV files.",
    "Reset emails are queued but never delivered.",
    "On screens under 375px the nav covers the page title.",
    "Dependency X has a security advisory; upgrade required.",
]
COMMENT_BODIES = [
    "Can you reproduce this on staging?",
    "I think this started after the last deploy.",
    "Assigned to me, looking into it.",
    "Fixed in PR #123, pending review.",
    "This is a duplicate of ticket #4.",
    "Works on my machine — need more info.",
]


def seed() -> None:
    required_tables = {"users", "tickets", "comments"}
    existing_tables = set(inspect(engine).get_table_names())
    if not required_tables.issubset(existing_tables):
        print("Run 'uv run alembic upgrade head' first.")
        sys.exit(1)

    seed_password = os.environ.get("SEED_PASSWORD", "")
    if len(seed_password) < 8:
        print("Set SEED_PASSWORD (8+ chars) in .env first.")
        sys.exit(1)

    # random (not secrets) is fine here: it only picks fake demo data, never anything security-related.
    rng = random.Random(42)  # nosec B311
    with Session(engine) as db:
        if db.scalar(select(User).limit(1)) is not None:
            print("Database already seeded, skipping.")
            return

        users = [
            User(
                name=f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
                email=f"user{i}@example.com",
                password_hash=hash_password(seed_password),  # Argon2, own random salt per user
                role=UserRole.AGENT if i == 0 else UserRole.EMPLOYEE,
            )
            for i in range(8)
        ]
        db.add_all(users)
        db.flush()

        tickets = []
        now = get_now()
        for i in range(15):
            # Spread creation over the last 10 days so some open tickets are overdue (spec 001).
            created_at = now - timedelta(hours=rng.randint(1, 240))
            priority = rng.choice(list(TicketPriority))
            tickets.append(
                Ticket(
                    title=TITLES[i % len(TITLES)],
                    description=DESCRIPTIONS[i % len(DESCRIPTIONS)],
                    status=rng.choice(list(TicketStatus)),
                    priority=priority,
                    created_by=rng.choice(users).id,
                    created_at=created_at,
                    due_at=compute_due_at(created_at, priority),
                )
            )
        db.add_all(tickets)
        db.flush()

        for _ in range(20):
            db.add(
                Comment(
                    ticket_id=rng.choice(tickets).id,
                    author_id=rng.choice(users).id,
                    body=rng.choice(COMMENT_BODIES),
                )
            )
        db.commit()
        print(f"Seeded {len(users)} users, {len(tickets)} tickets, 20 comments.")
        print("Log in as user0@example.com (AGENT) or user1..user7@example.com (EMPLOYEE).")


if __name__ == "__main__":
    seed()
