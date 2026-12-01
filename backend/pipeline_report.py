"""Gün sonu satış hattı raporu (18:00): deterministik Atlas özeti; patrona e-posta ve panel için saklanır."""

from datetime import datetime
from typing import Any

from sqlalchemy import Engine, func, select
from sqlalchemy.orm import Session

from backend import outreach, pipeline
from backend.models import Business, Lead, OutreachDraft, SalesPipelineRun, SalesReply

CLASS_LABELS = {"interested": "ilgili", "question": "soru", "opt_out": "çıkış/ilgisiz", "bounce": "geri dönen",
                "auto_reply": "otomatik yanıt", "other": "diğer"}


def _count(db: Session, *conditions: Any) -> int:
    return int(db.scalar(select(func.count()).select_from(OutreachDraft).where(*conditions)) or 0)


def waiting_count(db: Session, company_id: int) -> int:
    """Gönderime hazır bekleyen (Atlas onaylı, henüz gönderilmemiş) taslak sayısı."""
    return _count(db, OutreachDraft.company_id == company_id, OutreachDraft.channel == "email",
                  OutreachDraft.approved_by == "atlas", OutreachDraft.status == "approved")


def collect(engine: Engine, company_id: int, now: datetime) -> dict[str, Any]:
    """Günün (İstanbul) sayıları; yalnız sistem kayıtlarından."""
    start, end = pipeline.local_day_bounds(now)
    with Session(engine) as db:
        mine = OutreachDraft.company_id == company_id
        emails = 0
        for row in db.scalars(select(Business).where(Business.company_id == company_id)):
            checked = row.data.get("email_checked_at")
            if row.data.get("email") and isinstance(checked, str) and start <= datetime.fromisoformat(checked) < end:
                emails += 1
        replies = dict(db.execute(select(SalesReply.classification, func.count()).where(
            SalesReply.company_id == company_id, SalesReply.received_at >= start, SalesReply.received_at < end)
            .group_by(SalesReply.classification)).tuples().all())
        hot = [str(name) for name in (db.scalar(select(Business.data["name"].as_string()).where(Business.id == bid))
                                      for bid in db.scalars(select(SalesReply.business_id).where(
                                          SalesReply.company_id == company_id, SalesReply.classification == "interested",
                                          SalesReply.received_at >= start, SalesReply.received_at < end))) if name]
        return {
            "businesses": int(db.scalar(select(func.count()).select_from(Business).where(
                Business.company_id == company_id, Business.collected_at >= start, Business.collected_at < end)) or 0),
            "emails": emails,
            "drafted": _count(db, mine, OutreachDraft.created_by == "pipeline", OutreachDraft.created_at >= start,
                              OutreachDraft.created_at < end),
            "approved": _count(db, mine, OutreachDraft.approved_by == "atlas", OutreachDraft.decided_at >= start,
                               OutreachDraft.decided_at < end),
            "rejected": _count(db, mine, OutreachDraft.status == "rejected",
                               OutreachDraft.decision_note.like("Atlas reddetti%"), OutreachDraft.decided_at >= start,
                               OutreachDraft.decided_at < end),
            "sent": _count(db, mine, OutreachDraft.approved_by == "atlas", OutreachDraft.sent_at >= start,
                           OutreachDraft.sent_at < end),
            "failed": _count(db, mine, OutreachDraft.approved_by == "atlas",
                             OutreachDraft.status.in_(("failed", "unknown")), OutreachDraft.sending_at >= start,
                             OutreachDraft.sending_at < end),
            "replies": replies, "hot_names": hot, "waiting": waiting_count(db, company_id),
            "hot_total": int(db.scalar(select(func.count()).select_from(Lead).join(
                Business, Business.id == Lead.business_id).where(
                Business.company_id == company_id, Lead.status == "hot")) or 0),
        }


def format_report(counts: dict[str, Any], now: datetime, paused_note: str | None, auto_send: bool = True) -> str:
    replies: dict[str, int] = counts["replies"]
    reply_line = ", ".join(f"{CLASS_LABELS.get(kind, kind)} {number}" for kind, number in sorted(replies.items())) or "yok"
    hot = ", ".join(counts["hot_names"]) or "yok"
    lines = [
        f"ATLAS GÜN SONU SATIŞ RAPORU - {pipeline.local(now).date().isoformat()}",
        f"Bulunan işletme: {counts['businesses']}", f"Bulunan e-posta adresi: {counts['emails']}",
        f"Hazırlanan taslak: {counts['drafted']} (Atlas onayı {counts['approved']}, ret {counts['rejected']})",
        f"Gönderilen e-posta: {counts['sent']} (başarısız/belirsiz {counts['failed']})",
        f"Gönderime hazır bekleyen taslak: {counts['waiting']}" + ("" if auto_send else " (otomatik gönderim KAPALI)"),
        f"Gelen yanıtlar: {reply_line}", f"Bugünkü sıcak adaylar: {hot} (toplam sıcak aday {counts['hot_total']})",
    ]
    if paused_note:
        lines.append(f"DİKKAT: Hat duraklatılmış durumda - {paused_note}")
    return "\n".join(lines)


def run_report(engine: Engine, company_id: int, now: datetime) -> dict[str, Any] | None:
    def work() -> dict[str, Any]:
        counts = collect(engine, company_id, now)
        with Session(engine) as db, db.begin():
            state = pipeline.get_state(db, company_id)
            note = state.pause_reason or "acil durdurma anahtarı açık" if pipeline.paused(state) else None
            auto_send = pipeline.auto_send_on(state)
        text = format_report(counts, now, note, auto_send)
        emailed = pipeline.notify_boss(f"Satış hattı gün sonu raporu - {pipeline.local(now).date().isoformat()}",
                                       f"{text}\n\nPanel: {pipeline.panel_link()}")
        return {"text": text, "counts": counts, "emailed": emailed}
    return pipeline.run_stage(engine, company_id, "report", now, work)


def last_report(db: Session, company_id: int) -> dict[str, object] | None:
    row = db.scalar(select(SalesPipelineRun).where(
        SalesPipelineRun.company_id == company_id, SalesPipelineRun.stage == "report",
        SalesPipelineRun.status == "done").order_by(SalesPipelineRun.day.desc()).limit(1))
    if row is None:
        return None
    return {"day": row.day.isoformat(), "text": row.result.get("text"), "emailed": row.result.get("emailed")}


def today_counts(db: Session, company_id: int, now: datetime) -> dict[str, int]:
    """Panel kartı için hafif sayılar."""
    start, end = pipeline.local_day_bounds(now)
    mine = OutreachDraft.company_id == company_id
    return {
        "sent": outreach.sent_today(db, company_id),
        "approved": _count(db, mine, OutreachDraft.approved_by == "atlas", OutreachDraft.decided_at >= start,
                           OutreachDraft.decided_at < end),
        "rejected": _count(db, mine, OutreachDraft.status == "rejected",
                           OutreachDraft.decision_note.like("Atlas reddetti%"), OutreachDraft.decided_at >= start,
                           OutreachDraft.decided_at < end),
        "queued": waiting_count(db, company_id),
        "replies": int(db.scalar(select(func.count()).select_from(SalesReply).where(
            SalesReply.company_id == company_id, SalesReply.received_at >= start, SalesReply.received_at < end)) or 0),
    }
