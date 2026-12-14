"""butikai.online iletişim formu taleplerini AI OS CRM'ine aktarır (SITE-LEADS-01).

Site tarafı talebi kendi kalıcı volume'üne yazar; worker kilitli `/api/leads`
uç noktasını 15 dakikada bir okur. Aynı e-posta+konu için tek Business/Lead/
onay bekleyen taslak oluşur. Hiçbir dış mesaj gönderilmez; patron panelden onaylar.
"""

from __future__ import annotations

import hashlib
import logging
import os
from typing import Any

import httpx
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from backend.models import Business, Lead, OutreachDraft

logger = logging.getLogger("aisirket.site_leads")

DEFAULT_URL = "https://butikai.online/api/leads"
SYNC_SECONDS = 900
OPT_OUT_LINE = "İlgilenmiyorsanız belirtmeniz yeterli; tekrar yazmayacağım."


def enabled() -> bool:
    """Anahtar yoksa hiçbir ağ isteği yapılmaz."""
    return (
        os.getenv("SITE_LEADS_SYNC_ENABLED", "1") == "1"
        and bool(os.getenv("SITE_LEADS_KEY", "").strip())
    )


def fetch_leads() -> list[dict[str, Any]]:
    """Kilitli site uç noktasından ham kayıtları okur; hata worker'ı durdurmaz."""
    url = os.getenv("SITE_LEADS_URL", DEFAULT_URL).strip() or DEFAULT_URL
    key = os.getenv("SITE_LEADS_KEY", "").strip()
    with httpx.Client(timeout=10, trust_env=False, follow_redirects=False) as client:
        response = client.get(url, params={"key": key, "limit": 200})
        if response.status_code != 200:
            logger.warning("site_leads_fetch status=%s", response.status_code)
            return []
        try:
            payload = response.json()
        except ValueError:
            return []
    leads = payload.get("leads") if isinstance(payload, dict) else None
    return [item for item in leads if isinstance(item, dict)] if isinstance(leads, list) else []


def _text(item: dict[str, Any], key: str, limit: int) -> str:
    value = item.get(key)
    return str(value).strip()[:limit] if value is not None else ""


def sync_site_leads(engine: Engine) -> int:
    """Yeni site taleplerini Business + Lead + onaylı taslak olarak yazar."""
    if not enabled():
        return 0
    rows = fetch_leads()
    if not rows:
        return 0
    try:
        company_id = int(os.getenv("SITE_LEADS_COMPANY_ID", "1"))
    except ValueError:
        company_id = 1
    created = 0
    with Session(engine) as db, db.begin():
        for item in rows:
            email = _text(item, "email", 160).lower()
            topic = _text(item, "topic", 120)
            if "@" not in email or not topic:
                continue
            fingerprint = hashlib.sha256(f"{email}|{topic}".encode("utf-8")).hexdigest()[:24]
            external_id = f"site-{fingerprint}"
            existing = db.scalar(
                select(Business).where(
                    Business.company_id == company_id,
                    Business.source == "site",
                    Business.external_id == external_id,
                )
            )
            if existing is not None:
                continue
            name = _text(item, "name", 100) or "Site ziyaretçisi"
            company = _text(item, "company", 120)
            plan = _text(item, "plan", 40)
            message = _text(item, "message", 2000)
            ts = _text(item, "ts", 40)
            business = Business(
                company_id=company_id,
                source="site",
                external_id=external_id,
                data={
                    "name": name,
                    "email": email,
                    "company": company,
                    "topic": topic,
                    "plan": plan,
                    "message": message,
                    "submitted_at": ts,
                },
            )
            db.add(business)
            db.flush()
            lead = Lead(business_id=business.id, status="hot")
            db.add(lead)
            db.flush()
            body = (
                f"Ad: {name}\nE-posta: {email}\n"
                + (f"İşletme: {company}\n" if company else "")
                + f"Konu: {topic}\n"
                + (f"Paket: {plan}\n" if plan else "")
                + f"Mesaj: {message or '(mesaj yazılmadı)'}"
            )
            db.add(OutreachDraft(
                company_id=company_id,
                business_id=business.id,
                lead_id=lead.id,
                channel="email",
                subject=f"Yeni site talebi: {topic}"[:200],
                body=body[:4000],
                source="SITE",
                opt_out_line=OPT_OUT_LINE,
                status="awaiting_approval",
                consent_confirmed=True,
                recipient=email,
                recipient_source="site",
                created_by="site_form",
                step=1,
            ))
            created += 1
    if created:
        logger.info("site_leads_imported count=%s", created)
    return created
