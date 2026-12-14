"""Gelir paneli: teklife aylık tutar ve kapora-teklif bağlantısı.

Revision ID: 0026
Revises: 0025
"""

import sqlalchemy as sa
from alembic import op

revision = "0026"
down_revision = "0025"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "proposals",
        sa.Column("monthly_kurus", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "finance_entries",
        sa.Column("proposal_id", sa.Integer(), sa.ForeignKey("proposals.id"), nullable=True),
    )
    op.create_index("ix_finance_entries_proposal_id", "finance_entries", ["proposal_id"])


def downgrade() -> None:
    op.drop_index("ix_finance_entries_proposal_id", table_name="finance_entries")
    op.drop_column("finance_entries", "proposal_id")
    op.drop_column("proposals", "monthly_kurus")
