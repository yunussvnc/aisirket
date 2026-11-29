"""Dijital toplantı odası (Faz 5): toplantılar, katılımcılar, turlar ve kararlar.

Yalnız ekleme yapar: dört yeni tablo ve `tasks.meeting_id` boş bırakılabilir sütunu.
Mevcut veriler değiştirilmez.

Revision ID: 0017
Revises: 0016
"""

import sqlalchemy as sa
from alembic import op

revision = "0017"
down_revision = "0016"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "meetings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id")),
        sa.Column("queue_goal_id", sa.Integer(), sa.ForeignKey("goals.id"), nullable=False),
        sa.Column("topic", sa.String(300), nullable=False),
        sa.Column("agenda", sa.JSON(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("max_rounds", sa.Integer(), nullable=False, server_default="2"),
        sa.Column("rounds_done", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_by", sa.String(16), nullable=False),
        sa.Column("source", sa.String(16)),
        sa.Column("summary", sa.String(4000)),
        sa.Column("note", sa.String(500)),
        sa.Column("token_budget", sa.Integer(), nullable=False, server_default="30000"),
        sa.Column("tokens_reserved", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("tokens_used", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("max_agent_calls", sa.Integer(), nullable=False, server_default="3"),
        sa.Column("agent_calls", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("concluded_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("status IN ('scheduled','running','concluded','cancelled','failed')"),
        sa.CheckConstraint("max_rounds >= 1 AND max_rounds <= 3"),
        sa.CheckConstraint("rounds_done >= 0 AND rounds_done <= max_rounds"),
        sa.CheckConstraint("agent_calls >= 0 AND agent_calls <= max_agent_calls"),
        sa.CheckConstraint("tokens_reserved >= 0 AND tokens_used >= 0 AND token_budget >= 0"),
    )
    op.create_index("ix_meetings_company_id", "meetings", ["company_id"])
    op.create_table(
        "meeting_participants",
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id"), primary_key=True),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), primary_key=True),
        sa.Column("role", sa.String(16), nullable=False),
        sa.CheckConstraint("role IN ('chair','member')"),
    )
    op.create_table(
        "meeting_turns",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id"), nullable=False),
        sa.Column("round", sa.Integer(), nullable=False),
        sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id"), nullable=False),
        sa.Column("content", sa.String(1500), nullable=False),
        sa.Column("source", sa.String(16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("meeting_id", "round", "employee_id"),
    )
    op.create_index("ix_meeting_turns_meeting_id", "meeting_turns", ["meeting_id"])
    op.create_table(
        "meeting_decisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id"), nullable=False),
        sa.Column("kind", sa.String(20), nullable=False),
        sa.Column("content", sa.String(500), nullable=False),
        sa.Column("owner_employee_id", sa.Integer(), sa.ForeignKey("employees.id")),
        sa.Column("due_hint", sa.String(60)),
        sa.Column("requires_patron", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("status", sa.String(12), nullable=False, server_default="open"),
        sa.CheckConstraint("kind IN ('decision','action','approval_required')"),
        sa.CheckConstraint("status IN ('open','approved','rejected','done')"),
    )
    op.create_index("ix_meeting_decisions_meeting_id", "meeting_decisions", ["meeting_id"])
    op.add_column("tasks", sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id", name="fk_tasks_meeting")))
    op.create_index("ix_tasks_meeting_id", "tasks", ["meeting_id"])


def downgrade() -> None:
    op.drop_index("ix_tasks_meeting_id", table_name="tasks")
    op.drop_column("tasks", "meeting_id")
    op.drop_table("meeting_decisions")
    op.drop_table("meeting_turns")
    op.drop_table("meeting_participants")
    op.drop_table("meetings")
