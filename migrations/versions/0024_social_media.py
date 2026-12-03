"""Sosyal medya içerik ve otomatik DM akışı.
Revision ID: 0024
Revises: 0023
"""

import sqlalchemy as sa
from alembic import op

revision = "0024"
down_revision = "0023"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "instagram_messages",
        sa.Column("auto_task_id", sa.Integer(), sa.ForeignKey("tasks.id")),
    )
    op.create_unique_constraint(
        "uq_instagram_auto_task", "instagram_messages", ["auto_task_id"]
    )
    op.add_column("instagram_messages", sa.Column("ai_source", sa.String(24)))
    op.add_column("instagram_messages", sa.Column("ai_error", sa.String(48)))
    op.create_table(
        "social_settings",
        sa.Column(
            "company_id", sa.Integer(), sa.ForeignKey("companies.id"), primary_key=True
        ),
        sa.Column("dm_auto", sa.Boolean(), nullable=False),
        sa.Column("dm_enabled_at", sa.DateTime(timezone=True)),
        sa.Column("publishing", sa.Boolean(), nullable=False),
        sa.Column("daily_dm_limit", sa.Integer(), nullable=False),
        sa.Column("brand_context", sa.String(2000), nullable=False),
    )
    op.create_table(
        "social_assets",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False
        ),
        sa.Column("token", sa.String(64), nullable=False, unique=True),
        sa.Column("mime", sa.String(32), nullable=False),
        sa.Column("data", sa.LargeBinary(), nullable=False),
        sa.Column("public_until", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.create_index("ix_social_assets_company_id", "social_assets", ["company_id"])
    op.create_table(
        "social_posts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False
        ),
        sa.Column("account_id", sa.String(40), nullable=False),
        sa.Column("asset_id", sa.Integer(), sa.ForeignKey("social_assets.id")),
        sa.Column("caption", sa.String(2200), nullable=False),
        sa.Column("media_type", sa.String(16), nullable=False),
        sa.Column("ai_generated", sa.Boolean(), nullable=False),
        sa.Column("status", sa.String(16), nullable=False),
        sa.Column("container_id", sa.String(40)),
        sa.Column("media_id", sa.String(40)),
        sa.Column("error", sa.String(48)),
        sa.Column("scheduled_at", sa.DateTime(timezone=True)),
        sa.Column("approved_at", sa.DateTime(timezone=True)),
        sa.Column("published_at", sa.DateTime(timezone=True)),
        sa.Column("checked_at", sa.DateTime(timezone=True)),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.CheckConstraint(
            "status IN ('draft','creating','processing','ready','publishing','published','failed','unknown','cancelled')"
        ),
    )
    op.create_index("ix_social_posts_company_id", "social_posts", ["company_id"])


def downgrade() -> None:
    op.drop_table("social_posts")
    op.drop_table("social_assets")
    op.drop_table("social_settings")
    op.drop_column("instagram_messages", "ai_error")
    op.drop_column("instagram_messages", "ai_source")
    op.drop_constraint("uq_instagram_auto_task", "instagram_messages", type_="unique")
    op.drop_column("instagram_messages", "auto_task_id")
