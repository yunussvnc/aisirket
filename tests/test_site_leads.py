"""butikai.online form talebinin CRM'e aktarımı (SITE-LEADS-01)."""

from __future__ import annotations

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend import site_leads
from backend.models import Base, Business, Company, Lead, OutreachDraft


def make_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        db.add(Company(id=1, name="ButikAI"))
    return engine


def sample_lead() -> dict[str, str]:
    return {
        "id": "site-abc",
        "name": "Ayşe Yılmaz",
        "email": "ayse@example.com",
        "company": "İpek Salon",
        "topic": "Paket bilgisi",
        "plan": "randevu",
        "message": "Randevu paketi hakkında bilgi almak istiyorum.",
        "ts": "2026-12-14T19:00:00.000Z",
    }


def test_disabled_without_key(monkeypatch):
    monkeypatch.delenv("SITE_LEADS_KEY", raising=False)
    monkeypatch.setenv("SITE_LEADS_SYNC_ENABLED", "1")
    assert site_leads.enabled() is False
    engine = make_engine()
    assert site_leads.sync_site_leads(engine) == 0


def test_import_creates_business_lead_and_approval_draft(monkeypatch):
    monkeypatch.setenv("SITE_LEADS_KEY", "test-key")
    monkeypatch.setattr(site_leads, "fetch_leads", lambda: [sample_lead()])
    engine = make_engine()

    assert site_leads.sync_site_leads(engine) == 1
    with Session(engine) as db:
        business = db.scalar(select(Business).where(Business.source == "site"))
        assert business is not None
        assert business.external_id.startswith("site-")
        assert business.data["email"] == "ayse@example.com"
        lead = db.scalar(select(Lead).where(Lead.business_id == business.id))
        assert lead is not None and lead.status == "hot"
        draft = db.scalar(select(OutreachDraft).where(OutreachDraft.lead_id == lead.id))
        assert draft is not None
        assert draft.status == "awaiting_approval"
        assert draft.recipient == "ayse@example.com"
        assert draft.recipient_source == "site"
        assert draft.consent_confirmed is True
        assert "randevu" in draft.body


def test_repeated_submission_is_deduplicated(monkeypatch):
    monkeypatch.setenv("SITE_LEADS_KEY", "test-key")
    monkeypatch.setattr(site_leads, "fetch_leads", lambda: [sample_lead(), sample_lead()])
    engine = make_engine()

    assert site_leads.sync_site_leads(engine) == 1
    assert site_leads.sync_site_leads(engine) == 0
    with Session(engine) as db:
        for model in (Business, Lead, OutreachDraft):
            assert db.scalar(select(func.count()).select_from(model)) == 1


def test_invalid_rows_are_skipped(monkeypatch):
    monkeypatch.setenv("SITE_LEADS_KEY", "test-key")
    bad = {"email": "not-an-email", "topic": ""}
    monkeypatch.setattr(site_leads, "fetch_leads", lambda: [bad, {}, sample_lead()])
    engine = make_engine()

    assert site_leads.sync_site_leads(engine) == 1
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Business)) == 1
