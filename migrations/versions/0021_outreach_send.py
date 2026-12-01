"""Onaylı dış iletişim (aşama 1): genel iletişim taslağı, alıcı, gönderim durumu ve izi.

`outreach_drafts.redesign_id` boş olabilir (doğrudan işletme/aday taslağı); yeni durumlar sending/sent/failed/unknown.

Revision ID: 0021
Revises: 0020
"""

import re

import sqlalchemy as sa
from alembic import op

revision = "0021"
down_revision = "0020"
branch_labels = None
depends_on = None

OLD = "status IN ('draft','awaiting_approval','approved','rejected','sent_manual')"
NEW = "status IN ('draft','awaiting_approval','approved','sending','sent','sent_manual','failed','unknown','rejected')"
CONSTRAINT = "outreach_drafts_status_check"

# Migration uygulama koduna bağlı kalmasın diye 0021 anındaki doğrulama kopyalandı (backend/outreach.py).
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,24}$")


def valid_email(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    candidate = value.strip()
    return candidate if len(candidate) <= 254 and EMAIL_RE.fullmatch(candidate) else None


def normalize_phone(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if re.search(r"[^\d\s+()\-./]", raw) or "+" in raw[1:]:
        return None
    digits = re.sub(r"\D", "", raw)
    if not raw.startswith("+"):
        if digits.startswith("00"):
            digits = digits[2:]
        elif digits.startswith("0") and len(digits) == 11:
            digits = "90" + digits[1:]
        elif len(digits) == 10 and digits.startswith("5"):
            digits = "90" + digits
        elif not (digits.startswith("90") and len(digits) == 12):
            return None
    if digits.startswith("90"):
        return "+" + digits if re.fullmatch(r"905\d{9}", digits) else None
    return "+" + digits if 8 <= len(digits) <= 15 and not digits.startswith("0") else None


def backfill_recipients() -> None:
    """Eski (yenilemeye bağlı) taslaklar için alıcıyı işletme kaydından doldurur; bulunamayanlar boş kalır (panelde
    "eski taslak – alıcı yok" notu görünür, onay reddedilir)."""
    connection = op.get_bind()
    rows = connection.execute(sa.text(
        "SELECT d.id, d.channel, b.data FROM outreach_drafts d JOIN businesses b ON b.id = d.business_id")).all()
    for draft_id, channel, data in rows:
        data = data if isinstance(data, dict) else {}
        found = valid_email(data.get("email")) if channel == "email" else normalize_phone(data.get("phone"))
        if found is not None:
            connection.execute(sa.text("UPDATE outreach_drafts SET recipient = :r, recipient_source = 'kayıt' WHERE id = :i"),
                               {"r": found, "i": draft_id})


def upgrade() -> None:
    op.alter_column("outreach_drafts", "redesign_id", existing_type=sa.Integer(), nullable=True)
    op.add_column("outreach_drafts", sa.Column("business_id", sa.Integer(), sa.ForeignKey("businesses.id")))
    op.create_index("ix_outreach_drafts_business_id", "outreach_drafts", ["business_id"])
    for column in (sa.Column("recipient", sa.String(254)), sa.Column("recipient_source", sa.String(12)),
                   sa.Column("created_by", sa.String(40)),
                   sa.Column("approved_by", sa.String(120)), sa.Column("decision_note", sa.String(500)),
                   sa.Column("sending_at", sa.DateTime(timezone=True)), sa.Column("sent_at", sa.DateTime(timezone=True)),
                   sa.Column("message_id", sa.String(300)), sa.Column("error_code", sa.String(64))):
        op.add_column("outreach_drafts", column)
    op.execute("UPDATE outreach_drafts SET business_id = (SELECT business_id FROM site_redesigns "
               "WHERE site_redesigns.id = outreach_drafts.redesign_id)")
    op.execute("UPDATE outreach_drafts SET created_by = 'patron'")
    backfill_recipients()
    op.drop_constraint(CONSTRAINT, "outreach_drafts", type_="check")
    op.create_check_constraint(CONSTRAINT, "outreach_drafts", NEW)


def downgrade() -> None:
    op.execute("DELETE FROM outreach_drafts WHERE redesign_id IS NULL")
    op.execute("UPDATE outreach_drafts SET status = 'rejected' WHERE status IN ('sending','unknown')")
    op.execute("UPDATE outreach_drafts SET status = 'sent_manual' WHERE status = 'sent'")
    op.execute("UPDATE outreach_drafts SET status = 'rejected' WHERE status = 'failed'")
    op.drop_constraint(CONSTRAINT, "outreach_drafts", type_="check")
    op.create_check_constraint(CONSTRAINT, "outreach_drafts", OLD)
    for name in ("error_code", "message_id", "sent_at", "sending_at", "decision_note", "approved_by", "created_by",
                 "recipient_source", "recipient"):
        op.drop_column("outreach_drafts", name)
    op.drop_index("ix_outreach_drafts_business_id", "outreach_drafts")
    op.drop_column("outreach_drafts", "business_id")
    op.alter_column("outreach_drafts", "redesign_id", existing_type=sa.Integer(), nullable=False)
