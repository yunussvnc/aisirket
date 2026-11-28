"""Otonom iş gücü: ajan profilleri, kişiye özel görevler, mesajlar ve hedef sınırları.

Yalnız yeni tablolar ekler; mevcut tablolar ve veriler değiştirilmez.

Revision ID: 0013
Revises: 0012
"""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "agent_profiles",
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False, index=True),
        sa.Column("specialty", sa.String(200), nullable=False),
        sa.Column("system_prompt", sa.String(4000), nullable=False),
        sa.Column("responsibilities", sa.JSON(), nullable=False),
        sa.Column("skills", sa.JSON(), nullable=False),
        sa.Column("tools", sa.JSON(), nullable=False),
        sa.Column("forbidden", sa.JSON(), nullable=False),
        sa.Column("model_preference", sa.String(200)),
        sa.Column("daily_token_limit", sa.Integer(), nullable=False, server_default="20000"),
        sa.CheckConstraint("daily_token_limit >= 0"),
    )
    op.create_table(
        "goal_runs",
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id"), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False, index=True),
        sa.Column("status", sa.String(24), nullable=False, server_default="planning"),
        sa.Column("max_agent_calls", sa.Integer(), nullable=False, server_default="12"),
        sa.Column("agent_calls", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_messages", sa.Integer(), nullable=False, server_default="40"),
        sa.Column("message_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_depth", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("token_budget", sa.Integer(), nullable=False, server_default="60000"),
        sa.Column("tokens_reserved", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tokens_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("plan_source", sa.String(16)),
        sa.Column("final_report", sa.String(8000)),
        sa.Column("decision_note", sa.String(500)),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('planning','running','needs_staffing','synthesizing',"
            "'awaiting_approval','approved','rejected','failed','stopped')"
        ),
        sa.CheckConstraint("agent_calls >= 0 AND agent_calls <= max_agent_calls"),
        sa.CheckConstraint("message_count >= 0 AND message_count <= max_messages"),
        sa.CheckConstraint("max_depth >= 0 AND max_depth <= 3"),
        sa.CheckConstraint("tokens_reserved >= 0 AND tokens_used >= 0 AND token_budget >= 0"),
    )
    op.create_table(
        "work_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id"), nullable=False, index=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False, index=True),
        sa.Column("step_key", sa.String(40), nullable=False),
        sa.Column("skill", sa.String(40), nullable=False),
        sa.Column("department_id", sa.Integer(), sa.ForeignKey("departments.id"), nullable=False),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id")),
        sa.Column("parent_id", sa.Integer(), sa.ForeignKey("work_items.id")),
        sa.Column("task_id", sa.Integer(), sa.ForeignKey("tasks.id", name="fk_work_item_task")),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("instruction", sa.String(1000), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="blocked"),
        sa.Column("depth", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("output", sa.String(4000)),
        sa.Column("output_source", sa.String(16)),
        sa.Column("verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("review_status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("review_note", sa.String(500)),
        sa.Column("tokens_used", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('blocked','unstaffed','queued','running','done','failed','cancelled')"),
        sa.CheckConstraint("review_status IN ('pending','accepted','needs_revision','rejected')"),
        sa.CheckConstraint("depth >= 0 AND depth <= 3"),
        sa.UniqueConstraint("goal_id", "step_key"),
        sa.UniqueConstraint("task_id", name="uq_work_item_task"),
    )
    op.create_index("ix_work_items_employee_status", "work_items", ["employee_id", "status"])
    op.create_table(
        "work_dependencies",
        sa.Column("work_item_id", sa.Integer(), sa.ForeignKey("work_items.id"), primary_key=True),
        sa.Column("depends_on_id", sa.Integer(), sa.ForeignKey("work_items.id"), primary_key=True),
        sa.CheckConstraint("work_item_id <> depends_on_id"),
    )
    op.create_table(
        "agent_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False, index=True),
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id"), nullable=False),
        sa.Column("work_item_id", sa.Integer(), sa.ForeignKey("work_items.id")),
        sa.Column("sender_employee_id", sa.Integer(), sa.ForeignKey("employees.id")),
        sa.Column("recipient_employee_id", sa.Integer(), sa.ForeignKey("employees.id")),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("body", sa.String(2000), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "kind IN ('assignment','request','result','report','help_request','review','meeting','escalation')"
        ),
    )
    op.create_index("ix_agent_messages_goal", "agent_messages", ["goal_id", "id"])
    op.create_index("ix_agent_messages_recipient", "agent_messages", ["recipient_employee_id", "id"])
    op.create_table(
        "agent_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("work_item_id", sa.Integer(), sa.ForeignKey("work_items.id"), nullable=False),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("provider", sa.String(24), nullable=False),
        sa.Column("model", sa.String(200), nullable=False),
        sa.Column("status", sa.String(24), nullable=False, server_default="attempted"),
        sa.Column("reserved_tokens", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("total_tokens", sa.Integer()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("work_item_id", "attempt"),
        sa.CheckConstraint("reserved_tokens >= 0"),
    )
    op.create_index("ix_agent_runs_employee_created", "agent_runs", ["employee_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_agent_runs_employee_created", table_name="agent_runs")
    op.drop_table("agent_runs")
    op.drop_index("ix_agent_messages_recipient", table_name="agent_messages")
    op.drop_index("ix_agent_messages_goal", table_name="agent_messages")
    op.drop_table("agent_messages")
    op.drop_table("work_dependencies")
    op.drop_index("ix_work_items_employee_status", table_name="work_items")
    op.drop_table("work_items")
    op.drop_table("goal_runs")
    op.drop_table("agent_profiles")
