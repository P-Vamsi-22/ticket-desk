"""Observability: request_log table + token counts on agent_runs (Day 18)

Revision ID: 0006_observability
Revises: 0005_ticket_agent
Create Date: 2026-12-03
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0006_observability"
down_revision: Union[str, None] = "0005_ticket_agent"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "request_log",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("method", sa.String(8), nullable=False),
        sa.Column("route", sa.String(120), nullable=False),
        sa.Column("status", sa.Integer(), nullable=False),
        sa.Column("duration_ms", sa.Integer(), nullable=False),
    )
    op.create_index("ix_request_log_created_at", "request_log", ["created_at"])
    with op.batch_alter_table("agent_runs") as batch:
        batch.add_column(sa.Column("input_tokens", sa.Integer(), nullable=True))
        batch.add_column(sa.Column("output_tokens", sa.Integer(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("agent_runs") as batch:
        batch.drop_column("output_tokens")
        batch.drop_column("input_tokens")
    op.drop_index("ix_request_log_created_at", table_name="request_log")
    op.drop_table("request_log")
