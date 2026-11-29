"""Çalışan kalıcı hafızası (Faz 6): agent_memories tablosu.

Yalnız yeni tablo ekler; mevcut veriler değiştirilmez.

Revision ID: 0016
Revises: 0015
"""

import sqlalchemy as sa
from alembic import op

revision = "0016"
down_revision = "0015"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agent_memories",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("kind", sa.String(24), nullable=False),
        sa.Column("content", sa.String(1000), nullable=False),
        sa.Column("source", sa.String(24), nullable=False),
        sa.Column("source_ref", sa.String(120)),
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id")),
        sa.Column("work_item_id", sa.Integer(), sa.ForeignKey("work_items.id")),
        sa.Column("verified", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("consent_confirmed", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("archived", sa.Boolean(), nullable=False, server_default="false"),
        sa.CheckConstraint(
            "kind IN ('task_summary','business_rule','company_fact','customer_fact','report',"
            "'strategy_success','strategy_failure')"
        ),
    )
    op.create_index("ix_agent_memories_company_id", "agent_memories", ["company_id"])
    op.create_index("ix_agent_memories_employee_id", "agent_memories", ["employee_id"])
    op.create_index("ix_agent_memories_employee_archived_created", "agent_memories",
                    ["employee_id", "archived", "created_at"])


def downgrade() -> None:
    op.drop_table("agent_memories")
