"""Web sitesi analiz ve yenileme API'si (Faz 11). Tüm uç noktalar patron oturumu ve şirket kapsamı gerektirir.

Gönderim uygulanmamıştır: iletişim taslağı onaylanabilir ve patron kendisi gönderdikten sonra `sent_manual` işaretlenebilir.
"""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import site_redesign, site_service
from backend.agents import PermissionDenied, require_human
from backend.models import Business, Lead, OutreachDraft, SiteAudit, SiteRedesign, User

# Dış site olgularından üretilen yenilemeler betik çalıştırmaz. Etkileşimli örnek
# demolar ise backend.demo.demo_csp ile yalnız sabit hash'li betiğini çalıştırır.
SANDBOX_CSP = "sandbox; default-src 'none'; style-src 'unsafe-inline'"


class RedesignDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["approved", "rejected"]
    note: str | None = Field(default=None, max_length=500)


class OutreachInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    channel: Literal["email", "whatsapp"]
    consent_confirmed: bool = Field(default=False, strict=True)


class OutreachDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["approved", "rejected", "sent_manual"]


def register(app: FastAPI, get_db: Callable[[], Iterator[Session]], current_user: Callable[..., User]) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    def business_or_404(db: Session, user: User, business_id: int) -> Business:
        business = db.scalar(select(Business).where(Business.id == business_id, Business.company_id == user.company_id))
        if business is None:
            raise HTTPException(404, "İşletme bulunamadı")
        return business

    def audit_or_404(db: Session, user: User, audit_id: int) -> SiteAudit:
        row = db.scalar(select(SiteAudit).where(SiteAudit.id == audit_id, SiteAudit.company_id == user.company_id))
        if row is None:
            raise HTTPException(404, "Site denetimi bulunamadı")
        return row

    def redesign_or_404(db: Session, user: User, redesign_id: int, lock: bool = False) -> SiteRedesign:
        query = select(SiteRedesign).where(SiteRedesign.id == redesign_id, SiteRedesign.company_id == user.company_id)
        row = db.scalar(query.with_for_update() if lock else query)
        if row is None:
            raise HTTPException(404, "Yenileme taslağı bulunamadı")
        return row

    def draft_or_404(db: Session, user: User, draft_id: int, lock: bool = False) -> OutreachDraft:
        query = select(OutreachDraft).where(OutreachDraft.id == draft_id, OutreachDraft.company_id == user.company_id)
        row = db.scalar(query.with_for_update() if lock else query)
        if row is None:
            raise HTTPException(404, "İletişim taslağı bulunamadı")
        return row

    @app.post("/api/businesses/{business_id}/site-audit")
    def start_audit(business_id: int, response: Response, db: Db, user: Patron) -> dict[str, object]:
        business = business_or_404(db, user, business_id)
        if site_service.business_website(business) is None:
            raise HTTPException(422, "İşletme kaydında web adresi yok")
        audit, reused = site_service.audit_business(db, business)
        db.commit()
        response.status_code = 200 if reused else 201
        return {**site_service.audit_view(audit, full=True), "reused": reused}

    @app.get("/api/site-audits")
    def list_audits(db: Db, user: Patron, business_id: int | None = None) -> list[dict[str, object]]:
        query = select(SiteAudit).where(SiteAudit.company_id == user.company_id)
        if business_id is not None:
            query = query.where(SiteAudit.business_id == business_id)
        return [site_service.audit_view(row) for row in db.scalars(query.order_by(SiteAudit.id.desc()).limit(50))]

    @app.get("/api/site-audits/{audit_id}")
    def get_audit(audit_id: int, db: Db, user: Patron) -> dict[str, object]:
        return site_service.audit_view(audit_or_404(db, user, audit_id), full=True)

    @app.post("/api/site-audits/{audit_id}/redesign", status_code=201)
    def make_redesign(audit_id: int, db: Db, user: Patron) -> dict[str, object]:
        audit = audit_or_404(db, user, audit_id)
        if audit.status != "fetched":
            raise HTTPException(409, "Yalnız başarıyla çekilmiş denetimden yenileme taslağı üretilebilir")
        row, outcome = site_service.create_redesign(db, audit, "awaiting_approval")
        view = {**site_service.redesign_view(row, audit), "outcome": outcome}
        db.commit()
        return view

    @app.get("/api/site-redesigns/{redesign_id}")
    def get_redesign(redesign_id: int, db: Db, user: Patron) -> dict[str, object]:
        row = redesign_or_404(db, user, redesign_id)
        return site_service.redesign_view(row, db.get(SiteAudit, row.audit_id))

    def sandboxed(html: str) -> HTMLResponse:
        return HTMLResponse(html, headers={"Content-Security-Policy": SANDBOX_CSP, "Cache-Control": "private, no-store"})

    @app.get("/api/site-redesigns/{redesign_id}/preview", response_class=HTMLResponse)
    def preview_redesign(redesign_id: int, db: Db, user: Patron) -> HTMLResponse:
        return sandboxed(redesign_or_404(db, user, redesign_id).html)

    @app.get("/api/site-redesigns/{redesign_id}/report", response_class=HTMLResponse)
    def report_redesign(redesign_id: int, db: Db, user: Patron) -> HTMLResponse:
        return sandboxed(redesign_or_404(db, user, redesign_id).report_html)

    @app.get("/api/site-redesigns/{redesign_id}/export.zip")
    def export_redesign(redesign_id: int, db: Db, user: Patron) -> Response:
        row = redesign_or_404(db, user, redesign_id)
        audit = db.get_one(SiteAudit, row.audit_id)
        content = site_redesign.zip_site(row.html, row.report_html, site_service.findings_export(audit, row))
        return Response(content, media_type="application/zip", headers={
            "Content-Disposition": f'attachment; filename="site-yenileme-{row.id}.zip"',
            "Cache-Control": "private, no-store",
        })

    @app.patch("/api/site-redesigns/{redesign_id}/decision")
    def decide_redesign(redesign_id: int, payload: RedesignDecision, db: Db, user: Patron) -> dict[str, object]:
        row = redesign_or_404(db, user, redesign_id, lock=True)
        try:
            require_human("patron", "redesigns:decide")
        except PermissionDenied as error:
            raise HTTPException(403, str(error)) from None
        if row.status not in ("draft", "awaiting_approval"):
            raise HTTPException(409, "Yenileme taslağı karar beklemiyor")
        row.status, row.decided_at, row.decision_note = payload.status, datetime.now(UTC), payload.note
        db.commit()
        return site_service.redesign_view(row)

    @app.post("/api/site-redesigns/{redesign_id}/outreach-draft", status_code=201)
    def make_outreach(redesign_id: int, payload: OutreachInput, db: Db, user: Patron) -> dict[str, object]:
        row = redesign_or_404(db, user, redesign_id, lock=True)
        try:
            draft = site_service.create_outreach(db, row, payload.channel, payload.consent_confirmed)
        except site_service.NotEligible as error:
            db.rollback()
            raise HTTPException(409, error.message) from None
        view = site_service.outreach_view(draft)
        db.commit()
        return view

    @app.get("/api/outreach-drafts")
    def list_outreach(db: Db, user: Patron, redesign_id: int | None = None) -> list[dict[str, object]]:
        query = select(OutreachDraft).where(OutreachDraft.company_id == user.company_id)
        if redesign_id is not None:
            query = query.where(OutreachDraft.redesign_id == redesign_id)
        return [site_service.outreach_view(row) for row in db.scalars(query.order_by(OutreachDraft.id.desc()).limit(50))]

    @app.get("/api/outreach-drafts/{draft_id}")
    def get_outreach(draft_id: int, db: Db, user: Patron) -> dict[str, object]:
        return site_service.outreach_view(draft_or_404(db, user, draft_id))

    @app.patch("/api/outreach-drafts/{draft_id}/decision")
    def decide_outreach(draft_id: int, payload: OutreachDecision, db: Db, user: Patron) -> dict[str, object]:
        row = draft_or_404(db, user, draft_id, lock=True)
        try:
            require_human("patron", "outreach:decide")
        except PermissionDenied as error:
            raise HTTPException(403, str(error)) from None
        lead = db.scalar(select(Lead).where(Lead.id == row.lead_id).with_for_update()) if row.lead_id else None
        allowed = {"awaiting_approval": ("approved", "rejected"), "draft": ("approved", "rejected"),
                   "approved": ("sent_manual", "rejected")}
        if payload.status not in allowed.get(row.status, ()):
            raise HTTPException(409, "İletişim taslağı bu karara açık değil")
        if payload.status != "rejected" and ((lead is not None and lead.status == "opted_out") or not row.consent_confirmed):
            raise HTTPException(409, "İletişim izni gerekli")
        now = datetime.now(UTC)
        row.status = payload.status
        if payload.status == "sent_manual":
            row.sent_manual_at = now
        else:
            row.decided_at = now
        db.commit()
        return site_service.outreach_view(row)
