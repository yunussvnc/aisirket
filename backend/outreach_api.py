"""Onaylı dış iletişim API'si (aşama 1). Tüm uç noktalar patron oturumu ve şirket kapsamı gerektirir.

E-posta gönderimi yalnız patronun `send` çağrısıyla olur; WhatsApp patronun kendi telefonundan wa.me bağlantısıyla gider
ve patron `mark-sent` ile işaretler. Otomatik gönderim yoktur.
"""

import logging
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import outreach
from backend.agents import PermissionDenied, require_human
from backend.models import Business, Lead, OutreachDraft, User
from backend.site_texts import OPT_OUT_LINE

log = logging.getLogger("outreach")
Status = Literal["draft", "awaiting_approval", "approved", "sending", "sent", "sent_manual", "failed", "unknown", "rejected"]


RETRYABLE = ("smtp_auth", "smtp_connect")  # kesin gönderilmemiş, yeniden denemesi güvenli hatalar


class OutreachEdit(BaseModel):
    model_config = ConfigDict(extra="forbid")
    subject: str | None = Field(default=None, min_length=1, max_length=200, pattern=r"\S")
    body: str | None = Field(default=None, min_length=1, max_length=outreach.MAX_STORED_BODY - 400, pattern=r"\S")


class OutreachResolve(BaseModel):
    model_config = ConfigDict(extra="forbid")
    outcome: Literal["sent", "not_sent", "retry"]


class OutreachReject(BaseModel):
    model_config = ConfigDict(extra="forbid")
    note: str | None = Field(default=None, max_length=500)


def register(app: FastAPI, get_db: Callable[[], Iterator[Session]], current_user: Callable[..., User]) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    def human(user: User, action: str) -> None:
        try:
            require_human("patron", action)
        except PermissionDenied as error:  # pragma: no cover - oturumlu kullanıcı her zaman patrondur
            raise HTTPException(403, str(error)) from None

    def guard(request: Request, user: Patron) -> None:
        """Durum değiştiren uç noktalar: çapraz site isteği (Sec-Fetch-Site) ve JSON dışı içerik türü reddedilir."""
        if request.headers.get("sec-fetch-site", "same-origin") not in ("same-origin", "none"):
            raise HTTPException(403, "Çapraz site isteği reddedildi")
        if not request.headers.get("content-type", "").lower().startswith("application/json"):
            raise HTTPException(415, "İçerik türü application/json olmalı")

    Guard = Annotated[None, Depends(guard)]

    def draft_or_404(db: Session, user: User, draft_id: int) -> OutreachDraft:
        """Kilit sırası opt-out ile aynıdır: önce aday (Lead), sonra taslak; kilitlenme olmaz."""
        peek = db.execute(select(OutreachDraft.lead_id).where(
            OutreachDraft.id == draft_id, OutreachDraft.company_id == user.company_id)).first()
        if peek is None:
            raise HTTPException(404, "İletişim taslağı bulunamadı")
        if peek[0] is not None:
            db.execute(select(Lead.id).where(Lead.id == peek[0]).with_for_update()).all()
        row = db.scalar(select(OutreachDraft).where(OutreachDraft.id == draft_id, OutreachDraft.company_id == user.company_id)
                        .with_for_update())
        if row is None:
            raise HTTPException(404, "İletişim taslağı bulunamadı")
        return row

    def name_of(db: Session, row: OutreachDraft) -> str | None:
        business = db.get(Business, row.business_id) if row.business_id else None
        return str(business.data.get("name")) if business is not None and business.data.get("name") else None

    def opted_out(db: Session, row: OutreachDraft) -> bool:
        lead = db.scalar(select(Lead).where(Lead.id == row.lead_id).with_for_update()) if row.lead_id else None
        return lead is not None and lead.status == "opted_out"

    def refuse(code: str, message: str) -> JSONResponse:
        return JSONResponse({"detail": message, "code": code}, status_code=409)

    @app.get("/api/outreach")
    def list_outreach_items(db: Db, user: Patron, status: Status | None = None, limit: int = 50) -> dict[str, object]:
        outreach.expire_stuck(db, user.company_id)
        db.commit()
        query = select(OutreachDraft).where(OutreachDraft.company_id == user.company_id)
        if status is not None:
            query = query.where(OutreachDraft.status == status)
        rows = list(db.scalars(query.order_by(OutreachDraft.id.desc()).limit(max(1, min(limit, 100)))))
        return {"channels": outreach.channel_status(), "sent_today": outreach.sent_today(db, user.company_id),
                "items": [outreach.view(row, name_of(db, row)) for row in rows]}

    @app.patch("/api/outreach/{draft_id}")
    def edit_outreach(draft_id: int, payload: OutreachEdit, db: Db, user: Patron, _: Guard) -> dict[str, object]:
        human(user, "outreach:decide")
        row = draft_or_404(db, user, draft_id)
        if row.status not in ("draft", "awaiting_approval"):
            raise HTTPException(409, "Taslak yalnız onaydan önce düzenlenebilir")
        if payload.subject is not None and row.channel == "email":
            row.subject = outreach.clean_line(payload.subject, 200)
        if payload.body is not None:
            body = payload.body.strip()
            row.body = body if OPT_OUT_LINE in body else f"{body}\n\n{OPT_OUT_LINE}"  # çıkış satırı silinemez
        db.commit()
        return outreach.view(row, name_of(db, row))

    @app.post("/api/outreach/{draft_id}/approve", response_model=None)
    def approve_outreach(draft_id: int, db: Db, user: Patron, _: Guard) -> dict[str, object] | JSONResponse:
        human(user, "outreach:decide")
        row = draft_or_404(db, user, draft_id)
        # Eski akışla (alıcı gösterilmeden) onaylanmış taslak burada alıcı görülerek yeniden onaylanır.
        if row.status not in ("draft", "awaiting_approval") and not outreach.needs_reconfirm(row):
            raise HTTPException(409, "İletişim taslağı onaya açık değil")
        if opted_out(db, row):
            return refuse("opted_out", outreach.REFUSALS["opted_out"])
        valid = outreach.valid_email(row.recipient) if row.channel == "email" else outreach.normalize_phone(row.recipient)
        if valid is None:
            return refuse("bad_recipient", outreach.REFUSALS["bad_recipient"])
        row.status, row.decided_at, row.approved_by, row.consent_confirmed = "approved", datetime.now(UTC), user.username, True
        db.commit()
        return outreach.view(row, name_of(db, row))

    @app.post("/api/outreach/{draft_id}/reject")
    def reject_outreach(draft_id: int, payload: OutreachReject, db: Db, user: Patron, _: Guard) -> dict[str, object]:
        human(user, "outreach:decide")
        row = draft_or_404(db, user, draft_id)
        if row.status not in ("draft", "awaiting_approval", "approved"):
            raise HTTPException(409, "İletişim taslağı reddedilemez")
        row.status, row.decided_at, row.decision_note = "rejected", datetime.now(UTC), payload.note
        db.commit()
        return outreach.view(row, name_of(db, row))

    @app.post("/api/outreach/{draft_id}/mark-sent", response_model=None)
    def mark_sent(draft_id: int, db: Db, user: Patron, _: Guard) -> dict[str, object] | JSONResponse:
        """WhatsApp: patron mesajı kendi telefonundan gönderdikten sonra 'gönderdim' işaretler."""
        human(user, "external:send_message")
        row = draft_or_404(db, user, draft_id)
        if row.channel != "whatsapp":
            raise HTTPException(409, "Elle gönderildi işareti yalnız WhatsApp taslağı içindir")
        if row.status == "sent_manual":
            return outreach.view(row, name_of(db, row))
        if row.status != "approved":
            raise HTTPException(409, "Yalnız onaylı taslak gönderildi işaretlenebilir")
        if outreach.needs_reconfirm(row):
            return refuse("reconfirm", outreach.REFUSALS["reconfirm"])
        if opted_out(db, row):
            return refuse("opted_out", outreach.REFUSALS["opted_out"])
        row.status, row.sent_manual_at = "sent_manual", datetime.now(UTC)
        db.commit()
        return outreach.view(row, name_of(db, row))

    @app.post("/api/outreach/{draft_id}/resolve", response_model=None)
    def resolve_outreach(draft_id: int, payload: OutreachResolve, db: Db, user: Patron, _: Guard) -> dict[str, object]:
        """Çıkışsız durumlar: `unknown` (sonuç belirsiz) patronun kontrolüyle `sent`/`rejected`; `failed` bağlantı/kimlik
        hatasında `retry` ile yeniden onaylı, diğer failed `not_sent` ile reddedilir."""
        human(user, "external:send_message")
        row = draft_or_404(db, user, draft_id)
        now = datetime.now(UTC)
        if row.status == "unknown" and payload.outcome in ("sent", "not_sent"):
            if payload.outcome == "sent":
                row.status, row.sent_at, row.error_code = "sent", now, None
            else:
                row.status, row.decided_at, row.decision_note = "rejected", now, "Gönderilmedi (patron kontrolü)"
        elif row.status == "failed" and payload.outcome == "retry" and row.error_code in RETRYABLE:
            row.status, row.error_code, row.sending_at = "approved", None, None
        elif row.status == "failed" and payload.outcome == "not_sent":
            row.status, row.decided_at, row.decision_note = "rejected", now, "Vazgeçildi (başarısız gönderim)"
        else:
            raise HTTPException(409, "Bu durum için bu çözüm uygulanamaz")
        db.commit()
        return outreach.view(row, name_of(db, row))

    @app.post("/api/outreach/{draft_id}/send", response_model=None)
    def send_outreach(draft_id: int, db: Db, user: Patron, _: Guard) -> dict[str, object] | JSONResponse:
        """E-posta gönderimi (yalnız `approved`). İdempotent: gönderilmiş taslak tekrar gönderilmez. Üç aşama: kilit +
        'sending' rezervasyonu (kayıt) / SMTP (işlem dışı) / sonuç kaydı; çökme `unknown` bırakır, otomatik tekrar yoktur."""
        human(user, "external:send_message")
        outreach.expire_stuck(db, user.company_id)
        db.commit()  # satır kilitleri bırakılır; ardından aday → taslak sırasıyla kilitlenir
        row = draft_or_404(db, user, draft_id)
        if row.status == "sent":
            return outreach.view(row, name_of(db, row))
        if row.channel != "email":
            raise HTTPException(409, "E-posta gönderimi yalnız e-posta taslağı içindir")
        if row.status == "sending":
            return refuse("sending", "Gönderim sürüyor; sonuç bekleniyor.")
        if row.status == "unknown":
            return refuse("unknown", "Önceki gönderimin sonucu belirsiz; çift gönderim olmaması için otomatik tekrar edilmez. "
                                     "Gönderilmiş klasörünüzü kontrol edin.")
        if row.status != "approved":
            raise HTTPException(409, "Yalnız onaylı taslak gönderilebilir")
        if outreach.needs_reconfirm(row):
            return refuse("reconfirm", outreach.REFUSALS["reconfirm"])
        try:
            outreach.reserve_send(db, row)
        except outreach.SendRefused as error:
            db.rollback()
            return refuse(error.code, error.message)
        message = outreach.build_message(row)
        company_id, row_id = row.company_id, row.id
        db.commit()  # 'sending' kalıcı olur; SMTP boyunca açık işlem ve kilit yoktur
        status, code = outreach.deliver(message)
        final = db.scalar(select(OutreachDraft).where(OutreachDraft.id == row_id, OutreachDraft.company_id == company_id)
                          .with_for_update())
        assert final is not None
        if final.status == "sending":  # bu arada unknown'a düşüp patronca çözüldüyse karar ezilmez
            final.status, final.error_code = status, code
            if status == "sent":
                final.sent_at = datetime.now(UTC)
        db.commit()
        log.info("outreach %s -> %s", row_id, status)
        return outreach.view(final, name_of(db, final))
