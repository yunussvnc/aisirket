"""Web sitesi denetimi, yenileme ve iletişim taslağı iş mantığı (Faz 11). API ve ajan araçları aynı işlevleri kullanır.

Gönderim YOKTUR: iletişim taslakları yalnız kaydedilir; patron kendisi gönderir ve `sent_manual` işaretler.
Ağ erişimi yalnız `FETCHER_FACTORY()` ile üretilen `SiteFetcher` üzerindendir (Firecrawl değildir; kendi sunucumuzdan
doğrudan, SSRF korumalı çekim). Testler fabrikayı sahte çözümleyici/MockTransport ile değiştirir.
"""

from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Literal

from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend import outreach, site_fetch, site_redesign, site_texts
from backend.models import Business, Lead, OutreachDraft, SiteAudit, SiteRedesign
from backend.site_audit import analyze

AUDIT_REUSE = timedelta(minutes=10)
FETCHER_FACTORY: Callable[[], site_fetch.SiteFetcher] = site_fetch.SiteFetcher
TEXT_PROVIDER: site_texts.TextProvider | None = None  # None: deterministik metin (MOCK)

ADVISORY_NS = 731530


def business_website(business: Business) -> str | None:
    value = business.data.get("website")
    return value if isinstance(value, str) and value.strip() else None


def lock_business_audit(db: Session, business_id: int) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(:ns, :id)"), {"ns": ADVISORY_NS, "id": business_id})


def recent_audit(db: Session, business: Business) -> SiteAudit | None:
    return db.scalar(select(SiteAudit).where(
        SiteAudit.business_id == business.id, SiteAudit.company_id == business.company_id,
        SiteAudit.status != "failed",  # geçici başarısızlıklar (zaman aşımı, hız sınırı) yeniden kullanılmaz
        SiteAudit.created_at > datetime.now(UTC) - AUDIT_REUSE).order_by(SiteAudit.id.desc()).limit(1))


def audit_business(db: Session, business: Business, fetch_url: str | None = None) -> tuple[SiteAudit, bool]:
    """(denetim, yeniden_kullanıldı). Ağ çağrısı açık işlem ve danışma kilidi DIŞINDA yapılır (araç yolu gibi):
    kontrol → işlemi bırak → çek → kilitle, yeniden kontrol et, kaydet."""
    url = fetch_url or business_website(business)
    assert url is not None
    business_id, company_id = business.id, business.company_id
    existing = recent_audit(db, business)
    if existing is not None:
        return existing, True
    db.rollback()  # okuma işlemini (ve bağlantıyı) ağ beklemesinden önce bırak
    result = FETCHER_FACTORY().fetch(url)
    fresh = db.scalar(select(Business).where(Business.id == business_id, Business.company_id == company_id))
    assert fresh is not None
    lock_business_audit(db, business_id)
    existing = recent_audit(db, fresh)  # eşzamanlı bir istek aradan önce kaydetmiş olabilir
    if existing is not None:
        return existing, True
    return save_audit(db, fresh, url, result), False


def save_audit(db: Session, business: Business, url: str, result: site_fetch.FetchResult) -> SiteAudit:
    findings: dict[str, object] = {}
    facts: dict[str, object] = {}
    score: int | None = None
    if result.status == "fetched" and result.html is not None:
        analysis = analyze(result.html, result.final_url or url, result.page_bytes, str(business.data.get("name") or "") or None)
        score = int(str(analysis["score"]))
        facts = dict(analysis["facts"])  # type: ignore[call-overload]
        findings = {"items": analysis["findings"], "passed": analysis["passed"], "metrics": analysis["metrics"],
                    "limitations": analysis["limitations"], "limited": analysis["limited"]}
    row = SiteAudit(
        company_id=business.company_id, business_id=business.id, url=url[:2048],
        final_url=(result.final_url or None) and result.final_url[:2048], status=result.status,
        http_status=result.http_status, error_code=result.error_code,
        fetched_at=datetime.now(UTC) if result.status == "fetched" else None, page_bytes=result.page_bytes or None,
        score=score, findings=findings, facts=facts, source="FETCH")
    db.add(row)
    db.flush()
    return row


def audit_view(row: SiteAudit, full: bool = False) -> dict[str, object]:
    view: dict[str, object] = {
        "id": row.id, "business_id": row.business_id, "url": row.url, "final_url": row.final_url, "status": row.status,
        "http_status": row.http_status, "error_code": row.error_code,
        "error_message": site_fetch.message(row.error_code) if row.error_code else None,
        "fetched_at": row.fetched_at.isoformat() if row.fetched_at else None, "page_bytes": row.page_bytes,
        "score": row.score, "source": row.source, "created_at": row.created_at.isoformat(),
    }
    if full:
        view.update(findings=row.findings, facts=row.facts)
    return view


def create_redesign(db: Session, audit: SiteAudit,
                    status: Literal["draft", "awaiting_approval"]) -> tuple[SiteRedesign, dict[str, object]]:
    business = db.get_one(Business, audit.business_id)
    category = str(business.data.get("category") or "")
    city = str(business.data.get("city") or "")
    site_html, missing = site_redesign.render_site(audit.facts, category, city)
    items = [item for item in audit.findings.get("items", []) if isinstance(item, dict)]  # type: ignore[attr-defined]
    summary, source = site_texts.executive_summary(site_redesign.pick_name(audit.facts) or str(business.data.get("name") or "İşletme"),
                                                   audit.score, items, TEXT_PROVIDER)
    limitations = [str(item) for item in audit.findings.get("limitations", [])]  # type: ignore[attr-defined]
    report_html, outcome = site_redesign.build_report(audit.score, items, limitations, site_html, missing, audit.url, summary, source)
    row = SiteRedesign(company_id=audit.company_id, audit_id=audit.id, business_id=audit.business_id,
                       template=site_redesign.pick_template(category), html=site_html, report_html=report_html, status=status)
    db.add(row)
    db.flush()
    return row, outcome


def redesign_view(row: SiteRedesign, audit: SiteAudit | None = None) -> dict[str, object]:
    return {"id": row.id, "audit_id": row.audit_id, "business_id": row.business_id, "template": row.template,
            "status": row.status, "created_at": row.created_at.isoformat(),
            "decided_at": row.decided_at.isoformat() if row.decided_at else None, "decision_note": row.decision_note,
            "html_bytes": len(row.html.encode()), "score_before": audit.score if audit else None}


def findings_export(audit: SiteAudit, redesign: SiteRedesign) -> dict[str, object]:
    return {"url": audit.url, "final_url": audit.final_url, "score": audit.score, "findings": audit.findings,
            "facts": audit.facts, "redesign": {"id": redesign.id, "template": redesign.template, "status": redesign.status},
            "not": "Taslaktır; hiçbir şey işletmeye gönderilmemiştir."}


class NotEligible(Exception):
    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


def create_outreach(db: Session, redesign: SiteRedesign, channel: Literal["email", "whatsapp"],
                    consent_confirmed: bool) -> OutreachDraft:
    """Taslak oluşturur. Aday opt-out ise veya iletişim izni onaylanmadıysa `NotEligible`; hiçbir şey gönderilmez."""
    business = db.get_one(Business, redesign.business_id)
    lead = db.scalar(select(Lead).where(Lead.business_id == business.id).with_for_update())
    if lead is not None and lead.status == "opted_out":
        raise NotEligible("İletişim kapalı: aday iletişimden çıkmış")
    if not consent_confirmed:
        raise NotEligible("İletişim izni gerekli")
    if redesign.status != "approved":
        raise NotEligible("İletişim taslağı için yenileme taslağı önce patron tarafından onaylanmalı")
    if lead is None:
        try:
            with db.begin_nested():
                lead = Lead(business_id=business.id)
                db.add(lead)
                db.flush()
        except IntegrityError:  # eşzamanlı ekleme: mevcut kaydı kullan
            lead = db.scalar(select(Lead).where(Lead.business_id == business.id).with_for_update())
            if lead is None or lead.status == "opted_out":
                raise NotEligible("İletişim kapalı: aday iletişimden çıkmış") from None
    audit = db.get_one(SiteAudit, redesign.audit_id)
    items = [item for item in audit.findings.get("items", []) if isinstance(item, dict)]  # type: ignore[attr-defined]
    name = site_redesign.pick_name(audit.facts) or str(business.data.get("name") or "İşletme")
    subject, body, source, opt_out = site_texts.outreach_text(name, audit.score, items, channel, TEXT_PROVIDER)
    contact = outreach.resolve_contact(db, business, channel)
    draft = OutreachDraft(company_id=redesign.company_id, redesign_id=redesign.id, business_id=business.id,
                          lead_id=lead.id, channel=channel, created_by="patron",
                          recipient=contact[0] if contact else None, recipient_source=contact[1] if contact else None,
                          subject=subject, body=body, source=source[:24], opt_out_line=opt_out,
                          status="awaiting_approval", consent_confirmed=True)
    db.add(draft)
    db.flush()
    return draft


def outreach_view(row: OutreachDraft) -> dict[str, object]:
    return {"id": row.id, "redesign_id": row.redesign_id, "lead_id": row.lead_id, "channel": row.channel,
            "subject": row.subject, "body": row.body, "source": row.source, "opt_out_line": row.opt_out_line,
            "status": row.status, "consent_confirmed": row.consent_confirmed, "created_at": row.created_at.isoformat(),
            "decided_at": row.decided_at.isoformat() if row.decided_at else None,
            "sent_manual_at": row.sent_manual_at.isoformat() if row.sent_manual_at else None,
            "sending": "Gönderim yalnız patron onayıyla olur: e-posta İletişim onayı bölümünden gönderilir, WhatsApp elle gönderilip işaretlenir."}
