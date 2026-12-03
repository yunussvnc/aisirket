"""Instagram kalıcı gelen kutusu ve tekrar gönderim koruması.

Revision ID: 0023
Revises: 0022
"""
import sqlalchemy as sa
from alembic import op

revision = "0023"
down_revision = "0022"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "instagram_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("account_id", sa.String(40), nullable=False),
        sa.Column("message_id", sa.String(300), nullable=False),
        sa.Column("sender_id", sa.String(40), nullable=False),
        sa.Column("text", sa.String(4096), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("stored_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("reply_text", sa.String(1000)),
        sa.Column("reply_status", sa.String(16), nullable=False, server_default="none"),
        sa.Column("reply_id", sa.String(300)),
        sa.Column("reply_error", sa.String(40)),
        sa.Column("reply_at", sa.DateTime(timezone=True)),
        sa.Column("goal_id", sa.Integer(), sa.ForeignKey("goals.id")),
        sa.UniqueConstraint("account_id", "message_id"),
        sa.CheckConstraint("reply_status IN ('none','sending','sent','failed','unknown')"),
    )
    op.create_index("ix_instagram_messages_company_id", "instagram_messages", ["company_id"])


def downgrade() -> None:
    op.drop_table("instagram_messages")
