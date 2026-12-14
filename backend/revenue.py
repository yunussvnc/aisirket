"""Gelir görünümü: lead, teklif ve tahsilatı tek kaynaktan özetler (P1).

Tanımlar karar yanıltmasın diye açık tutulur: 'onaylı aylık' onaylanmış
tekliflerdeki aylık bakım tutarıdır, tahsil edilmiş gelir değildir. 'Kapama'
yalnızca banka referansıyla kaydedilmiş kapora içeren teklifleri sayar.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend.models import Business, FinanceEntry, Lead, OutreachDraft, Proposal

SOURCE_LABELS = {
    "site": "Web sitesi",
    "csv": "CSV / manuel",
    "serpapi": "Arama",
    "mock": "Örnek veri",
}
LEAD_STATUS_LABELS = {
    "discovered": "Yeni aday",
    "awaiting_approval": "Teklif onayında",
    "qualified": "Nitelikli",
    "hot": "Sıcak aday",
    "opted_out": "İletişim kapalı",
}


def _as_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value if value.tzinfo else value.replace(tzinfo=UTC)


def _iso(value: datetime | None) -> str:
    parsed = _as_utc(value)
    return parsed.isoformat() if parsed else ""


def _business_name(data: object) -> str:
    if not isinstance(data, dict):
        return "İsimsiz işletme"
    for key in ("company", "name"):
        name = str(data.get(key) or "").strip()
        if name:
            return name[:120]
    return "İsimsiz işletme"


def report(db: Session, company_id: int, days: int = 30) -> dict[str, Any]:
    lead_rows = db.execute(
        select(Lead.id, Lead.status, Business.source, Business.data, Business.collected_at)
        .join(Business, Lead.business_id == Business.id)
        .where(Business.company_id == company_id)
    ).all()
    by_source: dict[str, int] = {}
    by_status: dict[str, int] = {}
    now = datetime.now(UTC)
    recent_leads = 0
    for _, status, source, _, collected_at in lead_rows:
        source_key = str(source)
        by_source[source_key] = by_source.get(source_key, 0) + 1
        status_key = str(status)
        by_status[status_key] = by_status.get(status_key, 0) + 1
        ts = _as_utc(collected_at)
        if ts is not None and 0 <= (now - ts).total_seconds() <= days * 86_400:
            recent_leads += 1

    proposals = list(db.scalars(
        select(Proposal)
        .select_from(Proposal)
        .join(Lead, Proposal.lead_id == Lead.id)
        .join(Business, Lead.business_id == Business.id)
        .where(Business.company_id == company_id)
    ).all())
    deposits = list(db.scalars(
        select(FinanceEntry).where(
            FinanceEntry.company_id == company_id,
            FinanceEntry.kind == "payment",
            FinanceEntry.proposal_id.is_not(None),
        )
    ).all())
    closed_ids = {row.proposal_id for row in deposits}
    approved = [row for row in proposals if row.status == "approved"]
    open_proposals = [row for row in proposals if row.status == "awaiting_approval"]

    def rate(part: int, whole: int) -> float:
        return round(part / whole, 4) if whole else 0.0

    proposal_rows = db.execute(
        select(Proposal.id, Proposal.price_kurus, Proposal.status, Business.data, Business.source)
        .select_from(Proposal)
        .join(Lead, Proposal.lead_id == Lead.id)
        .join(Business, Lead.business_id == Business.id)
        .where(Business.company_id == company_id)
        .order_by(Proposal.id.desc()).limit(20)
    ).all()
    lead_preview = sorted(
        lead_rows,
        key=lambda row: (_as_utc(row[4]) or datetime.min.replace(tzinfo=UTC)),
        reverse=True,
    )[:10]

    return {
        "days": days,
        "leads": {
            "total": len(lead_rows),
            "recent": recent_leads,
            "hot": by_status.get("hot", 0),
            "by_source": by_source,
            "by_status": by_status,
            "preview": [
                {
                    "id": row[0], "name": _business_name(row[3]),
                    "source": row[2], "status": row[1],
                    "collected_at": _iso(row[4]),
                }
                for row in lead_preview
            ],
        },
        "proposals": {
            "total": len(proposals),
            "awaiting": len(open_proposals),
            "approved": len(approved),
            "rejected": sum(1 for row in proposals if row.status == "rejected"),
            "closed": sum(1 for row in proposals if row.id in closed_ids),
            "approval_rate": rate(len(approved), len(proposals)),
            "close_rate": rate(sum(1 for row in proposals if row.id in closed_ids), len(proposals)),
            "preview": [
                {
                    "id": row[0], "name": _business_name(row[3]), "source": row[4],
                    "price_kurus": row[1], "status": row[2],
                }
                for row in proposal_rows
            ],
        },
        "money": {
            "approved_monthly_kurus": sum(row.monthly_kurus for row in approved),
            "pipeline_monthly_kurus": sum(
                row.monthly_kurus for row in (*approved, *open_proposals)
            ),
            "potential_kurus": sum(
                row.price_kurus for row in (*approved, *open_proposals)
            ),
            "deposits_kurus": sum(row.amount_kurus for row in deposits),
        },
        "pending_drafts": int(db.scalar(
            select(func.count()).select_from(OutreachDraft).where(
                OutreachDraft.company_id == company_id,
                OutreachDraft.status == "awaiting_approval",
            )
        ) or 0),
        "labels": {"sources": SOURCE_LABELS, "lead_status": LEAD_STATUS_LABELS},
        "definitions": {
            "approved_monthly": "Onaylanmış tekliflerde taahhütsüz aylık bakım tutarı; tahsilat değildir.",
            "pipeline_monthly": "Onaylı ve onay bekleyen tekliflerin aylık toplamı; olası gelirdir.",
            "deposits": "Yalnızca benzersiz banka referansıyla teklife bağlanan %50 kapora tutarı.",
            "closed": "Kaporası kaydedilmiş teklif sayısı.",
        },
    }
