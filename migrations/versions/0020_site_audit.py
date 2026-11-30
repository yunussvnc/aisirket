"""Web sitesi analiz ve yenileme hattı (Faz 11): denetimler, yenileme taslakları, iletişim taslakları.

Yalnız ekleme yapar: üç yeni tablo. Gönderim yoktur; taslaklar yalnız patron tarafından elle gönderilmiş işaretlenir.

Revision ID: 0020
Revises: 0019
"""

import sqlalchemy as sa
from alembic import op

revision = "0020"
down_revision = "0019"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "site_audits",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id"), nullable=False),
        sa.Column("url", sa.String(2048), nullable=False),
        sa.Column("final_url", sa.String(2048)),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("http_status", sa.Integer()),
        sa.Column("error_code", sa.String(64)),
        sa.Column("fetched_at", sa.DateTime(timezone=True)),
        sa.Column("page_bytes", sa.Integer()),
        sa.Column("score", sa.Integer()),
        sa.Column("findings", sa.JSON(), nullable=False),
        sa.Column("facts", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(24), nullable=False, server_default="FETCH"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("status IN ('queued','fetched','failed','robots_blocked','blocked_url')"),
        sa.CheckConstraint("score IS NULL OR (score >= 0 AND score <= 100)"),
    )
    op.create_index("ix_site_audits_company_id", "site_audits", ["company_id"])
    op.create_index("ix_site_audits_business_id", "site_audits", ["business_id"])
    op.create_table(
        "site_redesigns",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("audit_id", sa.Integer(), sa.ForeignKey("site_audits.id"), nullable=False),
        sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id"), nullable=False),
        sa.Column("template", sa.String(24), nullable=False),
        sa.Column("html", sa.Text(), nullable=False),
        sa.Column("report_html", sa.Text(), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.Column("decision_note", sa.String(500)),
        sa.CheckConstraint("status IN ('draft','awaiting_approval','approved','rejected')"),
        sa.CheckConstraint("length(html) <= 300000"),
    )
    op.create_index("ix_site_redesigns_company_id", "site_redesigns", ["company_id"])
    op.create_index("ix_site_redesigns_audit_id", "site_redesigns", ["audit_id"])
    op.create_index("ix_site_redesigns_business_id", "site_redesigns", ["business_id"])
    op.create_table(
        "outreach_drafts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("redesign_id", sa.Integer(), sa.ForeignKey("site_redesigns.id"), nullable=False),
        sa.Column("lead_id", sa.Integer(), sa.ForeignKey("leads.id")),
        sa.Column("channel", sa.String(12), nullable=False),
        sa.Column("subject", sa.String(200), nullable=False),
        sa.Column("body", sa.String(4000), nullable=False),
        sa.Column("source", sa.String(24), nullable=False),
        sa.Column("opt_out_line", sa.String(300), nullable=False),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("consent_confirmed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("decided_at", sa.DateTime(timezone=True)),
        sa.Column("sent_manual_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("channel IN ('email','whatsapp')"),
        sa.CheckConstraint("status IN ('draft','awaiting_approval','approved','rejected','sent_manual')"),
    )
    op.create_index("ix_outreach_drafts_company_id", "outreach_drafts", ["company_id"])
    op.create_index("ix_outreach_drafts_redesign_id", "outreach_drafts", ["redesign_id"])
    op.create_index("ix_outreach_drafts_lead_id", "outreach_drafts", ["lead_id"])


def downgrade() -> None:
    op.drop_table("outreach_drafts")
    op.drop_table("site_redesigns")
    op.drop_table("site_audits")
