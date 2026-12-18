"""Animasyon Stüdyosu departmanı, kanallar ve video projeleri.

Revision ID: 0027
Revises: 0026
"""
from alembic import op
import sqlalchemy as sa


revision = "0027"
down_revision = "0026"
branch_labels = None
depends_on = None

DEPARTMENT = "Animasyon Stüdyosu"
STAFF = (
    ("Nil", "Departman Müdürü"),
    ("Tuna", "Senarist ve hikâye editörü"),
    ("Lara", "Storyboard ve karakter tasarımcısı"),
    ("Efe", "Render ve ses mühendisi"),
)
CHANNELS = (
    ("foreign", "Yabancı kanal: İngilizce çizgi film serisi", "en", "en_US-lessac-medium",
     "Original English-language cartoon series. Original characters and settings only; "
     "no existing show's characters, names, logos or episodes."),
    ("local", "Yerli kanal: oyun esinli çizgi filmler", "tr", "tr_TR-dfki-medium",
     "Blok kafalı sandbox ve açık dünya şehir oyunlarından esinlenen orijinal karakterler. "
     "Oyun logosu, oyun karakteri ve marka görseli yok; oyun adı yalnız başlıkta geçebilir."),
)


def upgrade() -> None:
    op.create_table(
        "studio_channels",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False, index=True),
        sa.Column("slug", sa.String(40), nullable=False),
        sa.Column("name", sa.String(120), nullable=False),
        sa.Column("language", sa.String(2), nullable=False),
        sa.Column("series", sa.String(500), nullable=False),
        sa.Column("voice", sa.String(80), nullable=False),
        sa.UniqueConstraint("company_id", "slug"),
        sa.CheckConstraint("language IN ('en','tr')"),
    )
    op.create_table(
        "video_projects",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("company_id", sa.Integer(), sa.ForeignKey("companies.id"), nullable=False, index=True),
        sa.Column("channel_id", sa.Integer(), sa.ForeignKey("studio_channels.id"), nullable=False),
        sa.Column("title", sa.String(100), nullable=False),
        sa.Column("description", sa.String(5000), nullable=False, server_default=""),
        sa.Column("script", sa.String(40000), nullable=False),
        sa.Column("story", sa.JSON(), nullable=True),
        sa.Column("status", sa.String(16), nullable=False, server_default="draft"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("log", sa.String(4000), nullable=False, server_default=""),
        sa.Column("output_file", sa.String(300), nullable=True),
        sa.Column("youtube_video_id", sa.String(32), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint(
            "status IN ('draft','queued','voicing','rendering','review','approved','uploading',"
            "'uploaded','failed','rejected')"
        ),
    )
    op.create_index("ix_video_projects_status", "video_projects", ["status"])
    bind = op.get_bind()
    for (company_id,) in bind.execute(sa.text("SELECT id FROM companies")).all():
        _add_department(bind, company_id)


def _add_department(bind: sa.engine.Connection, company_id: int) -> None:
    exists = bind.execute(sa.text("SELECT 1 FROM departments WHERE company_id = :c AND name = :n"),
                          {"c": company_id, "n": DEPARTMENT}).first()
    if exists is None:
        department_id = bind.execute(sa.text(
            "INSERT INTO departments (company_id, name) VALUES (:c, :n) RETURNING id"
        ), {"c": company_id, "n": DEPARTMENT}).scalar_one()
        atlas = bind.execute(sa.text(
            "SELECT id FROM employees WHERE company_id = :c AND department_id IS NULL ORDER BY number LIMIT 1"
        ), {"c": company_id}).scalar()
        numbers = [row[0] for row in bind.execute(sa.text(
            "SELECT number FROM employees WHERE company_id = :c"), {"c": company_id})]
        next_number = max((int(n[3:]) for n in numbers if n.startswith("AI-") and n[3:].isdigit()), default=0) + 1
        manager_id = None
        for offset, (name, role) in enumerate(STAFF):
            employee_id = bind.execute(sa.text(
                "INSERT INTO employees (company_id, department_id, manager_id, number, name, role, active) "
                "VALUES (:c, :d, :m, :num, :name, :role, false) RETURNING id"
            ), {"c": company_id, "d": department_id, "m": manager_id if offset else atlas,
                "num": f"AI-{next_number + offset:03}", "name": name, "role": role}).scalar_one()
            bind.execute(sa.text(
                "INSERT INTO employee_permissions (employee_id, permission) VALUES (:e, 'tasks:assigned')"
            ), {"e": employee_id})
            if offset == 0:
                manager_id = employee_id
    for slug, name, language, voice, series in CHANNELS:
        bind.execute(sa.text(
            "INSERT INTO studio_channels (company_id, slug, name, language, series, voice) "
            "VALUES (:c, :s, :n, :l, :ser, :v) ON CONFLICT (company_id, slug) DO NOTHING"
        ), {"c": company_id, "s": slug, "n": name, "l": language, "ser": series, "v": voice})


def downgrade() -> None:
    op.drop_index("ix_video_projects_status", table_name="video_projects")
    op.drop_table("video_projects")
    op.drop_table("studio_channels")
    bind = op.get_bind()
    department_ids = sa.text("SELECT id FROM departments WHERE name = :n")
    bind.execute(sa.text(
        "DELETE FROM employee_permissions WHERE employee_id IN "
        f"(SELECT id FROM employees WHERE department_id IN ({department_ids.text}))"
    ), {"n": DEPARTMENT})
    bind.execute(sa.text(
        f"DELETE FROM employees WHERE department_id IN ({department_ids.text})"
    ), {"n": DEPARTMENT})
    bind.execute(sa.text("DELETE FROM departments WHERE name = :n"), {"n": DEPARTMENT})
