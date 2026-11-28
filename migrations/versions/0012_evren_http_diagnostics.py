"""Preserve filtered provider diagnostics without changing historical usage.

Revision ID: 0012
Revises: 0011
"""
from alembic import op
import sqlalchemy as sa


revision = "0012"
down_revision = "0011"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("provider_usage", sa.Column("http_status", sa.Integer(), nullable=True))
    op.add_column("provider_usage", sa.Column("request_id", sa.String(128), nullable=True))
    op.add_column("provider_usage", sa.Column("error_code", sa.String(64), nullable=True))
    op.add_column("provider_usage", sa.Column("error_message", sa.String(256), nullable=True))


def downgrade() -> None:
    for column in ("error_message", "error_code", "request_id", "http_status"):
        op.drop_column("provider_usage", column)
