"""Otomatik satış hattı: durum, günlük aşama kaydı, yanıtlar; taslakta takip adımı; aday durumu 'hot'.

Revision ID: 0022
Revises: 0021
"""

import sqlalchemy as sa
from alembic import op

revision = "0022"
down_revision = "0021"
branch_labels = None
depends_on = None

LEADS_OLD = "status IN ('discovered','awaiting_approval','qualified','opted_out')"
LEADS_NEW = "status IN ('discovered','awaiting_approval','qualified','opted_out','hot')"


def upgrade() -> None:
    op.add_column("outreach_drafts", sa.Column("step", sa.Integer(), nullable=False, server_default="1"))
    op.add_column("outreach_drafts", sa.Column("follow_up_of", sa.Integer(), sa.ForeignKey("outreach_drafts.id")))
    op.drop_constraint("leads_status_check", "leads", type_="check")
    op.create_check_constraint("leads_status_check", "leads", LEADS_NEW)
    op.create_table(
        "sales_pipeline_state",
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), primary_key=True),
        sa.Column("kill_switch", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("auto_paused", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("auto_send", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("pause_reason", sa.String(300)),
        sa.Column("next_send_at", sa.DateTime(timezone=True)),
        sa.Column("last_inbox_at", sa.DateTime(timezone=True)),
        sa.Column("last_error", sa.String(64)),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_table(
        "sales_pipeline_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("stage", sa.String(24), nullable=False),
        sa.Column("day", sa.Date(), nullable=False),
        sa.Column("status", sa.String(12), nullable=False),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("result", sa.JSON(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("company_id", "stage", "day"),
    )
    op.create_index("ix_sales_pipeline_runs_company_id", "sales_pipeline_runs", ["company_id"])
    op.create_table(
        "sales_replies",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("draft_id", sa.Integer(), sa.ForeignKey("outreach_drafts.id")),
        sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id")),
        sa.Column("message_id", sa.String(300), nullable=False),
        sa.Column("from_address", sa.String(254), nullable=False),
        sa.Column("subject", sa.String(300), nullable=False),
        sa.Column("excerpt", sa.String(2000), nullable=False),
        sa.Column("classification", sa.String(16), nullable=False),
        sa.Column("notified_at", sa.DateTime(timezone=True)),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.UniqueConstraint("company_id", "message_id"),
    )
    for column in ("company_id", "draft_id", "business_id"):
        op.create_index(f"ix_sales_replies_{column}", "sales_replies", [column])


def downgrade() -> None:
    op.drop_table("sales_replies")
    op.drop_table("sales_pipeline_runs")
    op.drop_table("sales_pipeline_state")
    op.execute("UPDATE leads SET status = 'qualified' WHERE status = 'hot'")
    op.drop_constraint("leads_status_check", "leads", type_="check")
    op.create_check_constraint("leads_status_check", "leads", LEADS_OLD)
    op.drop_column("outreach_drafts", "follow_up_of")
    op.drop_column("outreach_drafts", "step")
