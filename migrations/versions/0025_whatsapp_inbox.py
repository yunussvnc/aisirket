"""WhatsApp Cloud API kalıcı gelen kutusu ve tek seferlik yanıt koruması.

Revision ID: 0025
Revises: 0024
"""
import sqlalchemy as sa
from alembic import op

revision = "0025"
down_revision = "0024"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "whatsapp_messages",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False),
        sa.Column("phone_id", sa.String(40), nullable=False),
        sa.Column("message_id", sa.String(300), nullable=False),
        sa.Column("sender", sa.String(20), nullable=False),
        sa.Column("text", sa.String(4096), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("stored_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("reply_text", sa.String(4096)),
        sa.Column("reply_status", sa.String(16), nullable=False, server_default="none"),
        sa.Column("reply_id", sa.String(300)),
        sa.Column("reply_error", sa.String(40)),
        sa.Column("reply_at", sa.DateTime(timezone=True)),
        sa.UniqueConstraint("phone_id", "message_id"),
        sa.CheckConstraint("reply_status IN ('none','sending','sent','failed','unknown')"),
    )
    op.create_index("ix_whatsapp_messages_company_id", "whatsapp_messages", ["company_id"])


def downgrade() -> None:
    op.drop_table("whatsapp_messages")
