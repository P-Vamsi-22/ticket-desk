"""SLA tracking: tickets.due_at (spec 001, FR-011 backfill)

Revision ID: 0003_sla_due_at
Revises: 0002_auth
Create Date: 2026-11-30
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

from app.sla import compute_due_at

revision: str = "0003_sla_due_at"
down_revision: Union[str, None] = "0002_auth"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

tickets = sa.table(
    "tickets",
    sa.column("id", sa.Integer),
    sa.column("created_at", sa.DateTime),
    sa.column("priority", sa.String),
    sa.column("due_at", sa.DateTime),
)


def upgrade() -> None:
    # 1) add as nullable, 2) backfill existing tickets, 3) make NOT NULL + index.
    with op.batch_alter_table("tickets") as batch:
        batch.add_column(sa.Column("due_at", sa.DateTime(), nullable=True))

    conn = op.get_bind()
    rows = conn.execute(sa.select(tickets.c.id, tickets.c.created_at, tickets.c.priority)).all()
    for ticket_id, created_at, priority in rows:
        conn.execute(
            tickets.update()
            .where(tickets.c.id == ticket_id)
            .values(due_at=compute_due_at(created_at, priority))
        )

    with op.batch_alter_table("tickets") as batch:
        batch.alter_column("due_at", existing_type=sa.DateTime(), nullable=False)
        batch.create_index("ix_tickets_due_at", ["due_at"])


def downgrade() -> None:
    with op.batch_alter_table("tickets") as batch:
        batch.drop_index("ix_tickets_due_at")
        batch.drop_column("due_at")
