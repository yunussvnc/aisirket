"""Ortak LLM sağlayıcı geçidi: kalıcı devre kesici durumu.

Yalnız `provider_health` tablosunu ekler; mevcut tablolar ve veriler değiştirilmez.

Revision ID: 0014
Revises: 0013
"""

import sqlalchemy as sa
from alembic import op

revision = "0014"
down_revision = "0013"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "provider_health",
        sa.Column("provider", sa.String(24), primary_key=True),
        sa.Column("consecutive_failures", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("opened_until", sa.DateTime(timezone=True)),
        sa.Column("last_status", sa.String(24)),
        sa.Column("last_http_status", sa.Integer()),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("provider_health")
