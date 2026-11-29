"""Planlı 7/24 şirket operasyonları (Faz 8): zamanlamalar ve çalışma kayıtları.

Yalnız ekleme yapar: iki yeni tablo. Mevcut veriler değiştirilmez.

Revision ID: 0018
Revises: 0017
"""

import sqlalchemy as sa
from alembic import op

revision = "0018"
down_revision = "0017"
branch_labels = None
depends_on = None

KINDS = ("morning_report", "daily_lead_research", "daily_opportunity_research", "eod_department_reports",
         "weekly_finance_review", "weekly_strategy_meeting")


def upgrade() -> None:
    kinds = ",".join(f"'{kind}'" for kind in KINDS)
    op.create_table(
        "schedules",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("kind", sa.String(32), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("hour", sa.Integer(), nullable=False, server_default="9"),
        sa.Column("minute", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("weekday", sa.Integer()),
        sa.Column("timezone", sa.String(40), nullable=False, server_default="Europe/Istanbul"),
        sa.Column("max_agent_calls", sa.Integer(), nullable=False, server_default="8"),
        sa.Column("token_budget", sa.Integer(), nullable=False, server_default="30000"),
        sa.Column("last_run_at", sa.DateTime(timezone=True)),
        sa.Column("next_run_at", sa.DateTime(timezone=True)),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint(f"kind IN ({kinds})"),
        sa.CheckConstraint("hour >= 0 AND hour <= 23"),
        sa.CheckConstraint("minute >= 0 AND minute <= 59"),
        sa.CheckConstraint("weekday IS NULL OR (weekday >= 0 AND weekday <= 6)"),
        sa.CheckConstraint("max_agent_calls >= 1 AND max_agent_calls <= 30"),
        sa.CheckConstraint("token_budget >= 0 AND token_budget <= 200000"),
        sa.UniqueConstraint("company_id", "kind"),
    )
    op.create_index("ix_schedules_company_id", "schedules", ["company_id"])
    op.create_table(
        "schedule_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("schedule_id", sa.Integer(), sa.ForeignKey("schedules.id"), nullable=False),
        sa.Column("period_key", sa.String(32), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id")),
        sa.Column("meeting_id", sa.Integer(), sa.ForeignKey("meetings.id")),
        sa.Column("report", sa.String(8000)),
        sa.Column("note", sa.String(300)),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('created','skipped','failed')"),
        sa.UniqueConstraint("schedule_id", "period_key"),
    )
    op.create_index("ix_schedule_runs_schedule_id", "schedule_runs", ["schedule_id"])


def downgrade() -> None:
    op.drop_table("schedule_runs")
    op.drop_table("schedules")
