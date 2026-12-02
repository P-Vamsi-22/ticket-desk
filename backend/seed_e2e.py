"""T029 – fixed data for the Playwright run (spec 001 SC-002, SC-003).

Recreates the E2E database from scratch every run. Refuses to touch any database whose URL
does not contain "e2e", so it can never wipe the dev ticket.db.

Data: 1 agent, 1 employee; tickets = 1 overdue HIGH, 1 LOW due next week, 1 RESOLVED (old).
Expected dashboard for the agent: Open 2, Overdue 1, Due today 0, Overdue HIGH 1.
"""
import os
import sys
from datetime import timedelta
from pathlib import Path

DB_URL = os.environ.get("DATABASE_URL", "")
if "e2e" not in DB_URL or not DB_URL.startswith("sqlite:///"):
    sys.exit("seed_e2e.py: DATABASE_URL must be a sqlite URL containing 'e2e'.")
PASSWORD = os.environ.get("E2E_PASSWORD", "")
if len(PASSWORD) < 8:
    sys.exit("seed_e2e.py: set E2E_PASSWORD (8+ chars).")

db_file = Path(DB_URL.removeprefix("sqlite:///"))
db_file.unlink(missing_ok=True)
# Spec 006: fresh knowledge-base folder too (only an E2E one is ever deleted).
KB_DIR = os.environ.get("KB_DIR", "")
if "e2e" in KB_DIR:
    import shutil

    shutil.rmtree(KB_DIR, ignore_errors=True)

from alembic import command  # noqa: E402  (imports after the safety checks above)
from alembic.config import Config  # noqa: E402

command.upgrade(Config(str(Path(__file__).with_name("alembic.ini"))), "head")

from app.clock import get_now  # noqa: E402
from app.database import SessionLocal  # noqa: E402
from app.models import Comment, Ticket, TicketPriority, TicketStatus, User, UserRole  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.sla import compute_due_at  # noqa: E402


def ticket(title, priority, status, created_at, owner):
    return Ticket(
        title=title,
        description=f"E2E fixture: {title}",
        priority=priority,
        status=status,
        created_by=owner.id,
        created_at=created_at,
        due_at=compute_due_at(created_at, priority),
    )


with SessionLocal() as db:
    agent = User(name="Agnes Agent", email="e2e-agent@example.com",
                 password_hash=hash_password(PASSWORD), role=UserRole.AGENT)
    employee = User(name="Eddie Employee", email="e2e-employee@example.com",
                    password_hash=hash_password(PASSWORD), role=UserRole.EMPLOYEE)
    db.add_all([agent, employee])
    db.flush()
    now = get_now()
    db.add_all([
        ticket("Printer on fire", TicketPriority.HIGH, TicketStatus.OPEN, now - timedelta(days=10), employee),
        ticket("Update VPN docs", TicketPriority.LOW, TicketStatus.OPEN, now, employee),
        ticket("Old resolved issue", TicketPriority.HIGH, TicketStatus.RESOLVED, now - timedelta(days=10), employee),
    ])
    # Spec 006: a resolved printer ticket with its fix, for "Similar resolved tickets".
    jam = ticket("Printer paper jam on floor 2", TicketPriority.MEDIUM, TicketStatus.RESOLVED,
                 now - timedelta(days=20), employee)
    db.add(jam)
    db.flush()
    db.add(Comment(ticket_id=jam.id, author_id=agent.id, body="Cleared the jam and replaced the printer roller."))
    db.commit()

if "e2e" in KB_DIR:
    from app.kb import reindex  # noqa: E402

    reindex.main()
print(f"E2E data ready in {db_file}")
