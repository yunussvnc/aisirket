"""Patrona günlük WhatsApp taslak paketi; müşteriye ağ isteği veya otomatik gönderim yapmaz."""

import os
from datetime import datetime
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import Engine, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from backend import outreach, pipeline, sales_rules
from backend.models import Business, OutreachDraft, SalesPipelineRun
from backend.workflow import lock_operations

STAGE = "manual_whatsapp"
CREATOR = "manual_digest"
LIMIT = 10


def enabled_for(company_id: int) -> bool:
    return (os.getenv("MANUAL_WHATSAPP_DIGEST_ENABLED") == "1"
            and os.getenv("MANUAL_WHATSAPP_DIGEST_COMPANY_ID") == str(company_id))


def source_url(value: object) -> str:
    if not isinstance(value, str) or any(char.isspace() for char in value):
        return "Kaynak bağlantısı kayıtta yok"
    try:
        parts = urlsplit(value)
        if parts.scheme in ("http", "https") and parts.hostname and not parts.username and not parts.password:
            return value[:2000]
    except ValueError:
        pass
    return "Kaynak bağlantısı kayıtta yok"


def message_for(business: Business) -> str:
    name = outreach.clean_line(str(business.data.get("name") or "İşletme"), 150)
    category = sales_rules.lower_tr(str(business.data.get("category") or ""))
    if any(key in category for key in ("klinik", "klini", "diş", "veteriner", "güzellik", "kuaför")):
        topic = "randevu taleplerini ve müşteri iletişimini düzenleme"
    elif any(key in category for key in ("kafe", "restoran", "restaurant")):
        topic = "menü, rezervasyon talepleri ve müşteri iletişimini düzenleme"
    else:
        topic = "müşteri taleplerini ve günlük iş takibini düzenleme"
    return (f"Merhaba {name} ekibi, ben ButikAI'den yazıyorum. "
            f"İşletmenize özel web sitesi ve {topic} üzerine dijital çözümler geliştiriyoruz. "
            "İhtiyacınız varsa hangi sürecinizi kolaylaştırabileceğimizi kısaca konuşabilir miyiz?\n\n"
            "ButikAI · @butikai.app\n\nİlgilenmiyorsanız belirtmeniz yeterli; tekrar yazmayacağım.")


def prepare(db: Session, company_id: int) -> tuple[str, list[int]]:
    """Kayıtlı gerçek mobil numaralardan en çok 10 yeni taslak. Telefonun WhatsApp üyeliği doğrulanmış sayılmaz."""
    candidates = db.scalars(select(Business).where(
        Business.company_id == company_id, Business.source != "mock").order_by(Business.id).limit(2000))
    lines = ["BUTIKAI — ELLE GÖNDERİLECEK WHATSAPP TASLAKLARI",
             "Müşterilere otomatik mesaj gönderilmedi. Göndermeden önce alıcıyı ve iletişime uygunluğunu kontrol et.",
             "Numaralar işletme kayıtlarından gelir; WhatsApp hesabı olduğu doğrulanmış değildir."]
    ids: list[int] = []
    seen_phones: set[str] = set()
    for business in candidates:
        # Kanal değiştirmek daha önce iletişim kurulan veya ret vermiş adaya yeniden yazma gerekçesi değildir.
        if pipeline.reply_exists(db, business.id):
            continue
        if db.scalar(select(OutreachDraft.id).where(
            OutreachDraft.company_id == company_id, OutreachDraft.business_id == business.id,
            ((OutreachDraft.channel == "whatsapp") | OutreachDraft.status.in_(
                ("sending", "sent", "sent_manual", "unknown")))).limit(1)) is not None:
            continue
        contact = outreach.resolve_contact(db, business, "whatsapp")
        if contact is None or contact[0] in seen_phones:
            continue
        if db.scalar(select(OutreachDraft.id).where(
            OutreachDraft.company_id == company_id, OutreachDraft.channel == "whatsapp",
            OutreachDraft.recipient == contact[0]).limit(1)) is not None:
            continue
        body = message_for(business)
        if sales_rules.forbidden_term(body):
            continue
        code, draft = outreach.create_draft(db, company_id, CREATOR, business.id, None, "whatsapp", None, body)
        if code is not None or draft is None:
            continue
        # Bu paketin kendi marka imzası vardır; eski e-posta göndereni imzası eklenmez.
        draft.body = body
        draft.source = "PIPELINE"
        ids.append(draft.id)
        seen_phones.add(contact[0])
        name = outreach.clean_line(str(business.data.get("name") or "İşletme"), 150)
        location = outreach.clean_line(" / ".join(str(business.data.get(k) or "")
                                                  for k in ("city", "district", "category")), 250)
        lines.extend(["", f"--- {len(ids)}. {name} | Taslak #{draft.id} ---", location,
                      f"Telefon: {contact[0]} (kaynak: {contact[1]})",
                      f"Kaynak: {source_url(business.data.get('source_url'))}",
                      "KOPYALANACAK MESAJ:", body, "",
                      f"WhatsApp'ta aç (göndermek için senin dokunman gerekir): {outreach.whatsapp_url(contact[0], body)}"])
        if len(ids) >= LIMIT:
            break
    if not ids:
        lines.append("\nBugün pakete eklenecek yeni ve uygun mobil numaralı aday bulunamadı.")
    lines.extend(["", "Sistem, telefonundan yaptığın gönderimleri otomatik göremez.",
                  "Aynı aday sonraki günlük pakete tekrar eklenmez.", f"Panel: {pipeline.panel_link()}"])
    return "\n".join(lines), ids


def run_digest(engine: Engine, company_id: int, now: datetime) -> dict[str, Any] | None:
    """Şirket/gün başına tek SMTP denemesi. Belirsiz durumda yeniden göndermez; sır veya müşteri gövdesi loglanmaz."""
    if not enabled_for(company_id) or not pipeline.enabled():
        return None
    if not outreach.email_configured() or outreach.valid_email(pipeline.boss_address()) is None:
        return None
    day = pipeline.local(now).date()
    with Session(engine) as db, db.begin():
        lock_operations(db)
        state = pipeline.get_state(db, company_id)
        if pipeline.operations_stopped(db, company_id) or pipeline.paused(state):
            return None
        run_id = db.execute(pg_insert(SalesPipelineRun).values(
            company_id=company_id, stage=STAGE, day=day, status="running", updated_at=now,
            result={"delivery": "preparing"}).on_conflict_do_nothing(
                index_elements=["company_id", "stage", "day"]).returning(SalesPipelineRun.id)).scalar()
        if run_id is None:
            return None
        body, ids = prepare(db, company_id)
        result: dict[str, Any] = {"draft_ids": ids, "count": len(ids), "emailed": False,
                                  "delivery": "sending"}
        db.execute(update(SalesPipelineRun).where(SalesPipelineRun.id == run_id).values(result=result))
    # 'sending' kaydı SMTP'den önce kalıcıdır. Worker çökmesi aynı gün otomatik tekrar başlatmaz.
    emailed = pipeline.notify_boss(f"ButikAI WhatsApp mesaj taslakları — {day.isoformat()}", body)
    result.update(emailed=emailed, delivery="smtp_accepted" if emailed else "unknown")
    with Session(engine) as db, db.begin():
        db.execute(update(SalesPipelineRun).where(SalesPipelineRun.id == run_id).values(
            status="done" if emailed else "unknown", result=result, updated_at=now))
    return result
