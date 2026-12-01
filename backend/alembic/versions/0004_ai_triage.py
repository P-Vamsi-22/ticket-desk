"""AI triage: tickets.category + triage_suggestions (spec 003, FR-001, FR-005)

Revision ID: 0004_ai_triage
Revises: 0003_sla_due_at
Create Date: 2026-12-01
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_ai_triage"
down_revision: Union[str, None] = "0003_sla_due_at"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _enum(name: str, *values: str) -> sa.Enum:
    return sa.Enum(*values, name=name, native_enum=False, length=20)


CATEGORY = ("ACCESS", "BUG", "FEATURE", "BILLING", "HOWTO", "OTHER")
PRIORITY = ("LOW", "MEDIUM", "HIGH")


def upgrade() -> None:
    # Existing tickets stay NULL = "Uncategorised".
    with op.batch_alter_table("tickets") as batch:
        batch.add_column(sa.Column("category", _enum("ticketcategory", *CATEGORY), nullable=True))

    op.create_table(
        "triage_suggestions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("kind", _enum("triagekind", "SUGGEST", "TRIAGE", "REPLY"), nullable=False),
        sa.Column("requested_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column(
            "ticket_id", sa.Integer(), sa.ForeignKey("tickets.id", ondelete="SET NULL"), nullable=True
        ),
        sa.Column("source", _enum("triagesource", "AI", "FALLBACK"), nullable=False),
        sa.Column("suggested_category", _enum("ticketcategory", *CATEGORY), nullable=True),
        sa.Column("suggested_priority", _enum("ticketpriority", *PRIORITY), nullable=True),
        sa.Column("final_category", _enum("ticketcategory", *CATEGORY), nullable=True),
        sa.Column("final_priority", _enum("ticketpriority", *PRIORITY), nullable=True),
        sa.Column(
            "outcome",
            _enum("triageoutcome", "PENDING", "ACCEPTED", "OVERRIDDEN", "FALLBACK"),
            nullable=False,
        ),
        sa.Column("reason", sa.String(300), nullable=True),
        sa.Column("prompt_version", sa.String(40), nullable=False),
        sa.Column("model", sa.String(80), nullable=True),
        sa.Column("input_tokens", sa.Integer(), nullable=True),
        sa.Column("output_tokens", sa.Integer(), nullable=True),
        sa.Column("latency_ms", sa.Integer(), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False),
        sa.Column("error", sa.String(40), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
    )
    op.create_index("ix_triage_suggestions_ticket_id", "triage_suggestions", ["ticket_id"])


def downgrade() -> None:
    op.drop_index("ix_triage_suggestions_ticket_id", table_name="triage_suggestions")
    op.drop_table("triage_suggestions")
    with op.batch_alter_table("tickets") as batch:
        batch.drop_column("category")
