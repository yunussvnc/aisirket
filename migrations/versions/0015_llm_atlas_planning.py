"""LLM tabanlı Atlas planı: plan notu ve sağlayıcı kullanım muhasebesi sütunları.

Yalnız nullable sütun ekler; mevcut veriler değiştirilmez.

Revision ID: 0015
Revises: 0014
"""

import sqlalchemy as sa
from alembic import op

revision = "0015"
down_revision = "0014"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("goal_runs", sa.Column("plan_note", sa.String(500)))
    op.add_column("provider_usage", sa.Column("provider", sa.String(24)))
    op.add_column("provider_usage", sa.Column("reserved_tokens", sa.Integer()))
    op.add_column("provider_usage", sa.Column("employee_id", sa.Integer(), sa.ForeignKey("employees.id")))


def downgrade() -> None:
    op.drop_column("provider_usage", "employee_id")
    op.drop_column("provider_usage", "reserved_tokens")
    op.drop_column("provider_usage", "provider")
    op.drop_column("goal_runs", "plan_note")
