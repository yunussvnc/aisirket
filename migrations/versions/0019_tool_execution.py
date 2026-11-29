"""Yetki kontrollü araç yürütme altyapısı (Faz 9): araç çağrıları ve entegrasyon kotaları.

Yalnız ekleme yapar: iki yeni tablo ve `goal_runs.max_tool_calls` sütunu.

Revision ID: 0019
Revises: 0018
"""

import sqlalchemy as sa
from alembic import op

revision = "0019"
down_revision = "0018"
branch_labels = None
depends_on = None

STATUSES = ("requested", "denied", "running", "done", "failed", "awaiting_approval", "approved", "rejected",
            "not_integrated")


def upgrade() -> None:
    statuses = ",".join(f"'{status}'" for status in STATUSES)
    op.create_table(
        "tool_calls",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id")),
        sa.Column("work_item_id", sa.Integer(), sa.ForeignKey("work_items.id")),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("tool", sa.String(40), nullable=False),
        sa.Column("access", sa.String(16), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("arguments", sa.JSON(), nullable=False),
        sa.Column("result_summary", sa.String(2000)),
        sa.Column("source", sa.String(24), nullable=False),
        sa.Column("error_code", sa.String(64)),
        sa.Column("task_id", sa.Integer(), sa.ForeignKey("tasks.id")),
        sa.Column("follow_up_item_id", sa.Integer(), sa.ForeignKey("work_items.id")),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint(f"status IN ({statuses})"),
        sa.CheckConstraint("access IN ('read','write','external')"),
    )
    op.create_index("ix_tool_calls_company_id", "tool_calls", ["company_id"])
    op.create_index("ix_tool_calls_goal_id", "tool_calls", ["goal_id"])
    op.create_index("ix_tool_calls_task_id", "tool_calls", ["task_id"])
    op.create_index("ix_tool_calls_follow_up_item_id", "tool_calls", ["follow_up_item_id"])
    op.create_index("ix_tool_calls_employee_created", "tool_calls", ["employee_id", "created_at"])
    op.create_table(
        "integration_usage",
        sa.Column("provider", sa.String(24), primary_key=True),
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("calls", sa.Integer(), nullable=False, server_default="0"),
        sa.CheckConstraint("calls >= 0"),
    )
    op.add_column("goal_runs", sa.Column("max_tool_calls", sa.Integer(), nullable=False, server_default="6"))
    op.create_check_constraint("ck_goal_runs_max_tool_calls", "goal_runs", "max_tool_calls >= 0 AND max_tool_calls <= 20")


def downgrade() -> None:
    op.drop_constraint("ck_goal_runs_max_tool_calls", "goal_runs", type_="check")
    op.drop_column("goal_runs", "max_tool_calls")
    op.drop_table("integration_usage")
    op.drop_table("tool_calls")
