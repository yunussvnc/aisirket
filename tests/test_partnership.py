"""Ortaklık komisyonu ve vaka şablonları (P1)."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend import partnership
from backend.api import create_app
from backend.models import Base, Business, Company, Lead, OutreachDraft, User
from backend.security import hash_password

KEY = "partnership-test-key-" * 3
PASSWORD = "partnership test password"


def test_partner_message_uses_commission_and_opt_out():
    message = partnership.build_partner_message("İpek Salon", "muhasebe", 300_000)
    assert message["commission_kurus"] == 300_000
    assert "3.000 ₺" in message["body"]
    assert "kapatan müşteri başına" in message["body"]
    assert "tekrar yazmayacağım" in message["body"]
    assert "Muhasebe bürosu" in message["subject"]
    with pytest.raises(ValueError, match="aralığında"):
        partnership.validate_commission(100_000)
    with pytest.raises(ValueError, match="aralığında"):
        partnership.validate_commission(600_000)
    with pytest.raises(ValueError, match="bilinmeyen"):
        partnership.build_partner_message("İpek", "yok", 300_000)


def test_case_study_hides_unverified_numbers():
    draft = partnership.build_case_study(
        title="İpek Salon",
        sector="kuaför",
        before={"response_time": "45 dk"},
        after={"response_time": "3 dk"},
        verified=False,
        customer_permission=False,
    )
    assert draft["is_example"] is True
    assert "ÖRNEK ŞABLON" in draft["document"]
    assert "45 dk" not in draft["document"]
    assert "örnek tanıtım" in draft["document"]

    ready = partnership.build_case_study(
        title="İpek Salon",
        sector="kuaför",
        before={"response_time": "45 dk", "missed_dm": "12", "appointment_requests": "4"},
        after={"response_time": "3 dk", "missed_dm": "1", "appointment_requests": "11"},
        evidence_note="Randevu defteri, 1–15 Aralık",
        verified=True,
        customer_permission=True,
    )
    assert ready["is_example"] is False and ready["missing_metrics"] == []
    assert "45 dk → 3 dk" in ready["document"]
    assert "DOĞRULANMIŞ MÜŞTERİ VERİSİ" in ready["document"]

    no_permission = partnership.build_case_study(
        before={"response_time": "45 dk"}, verified=True, customer_permission=False,
    )
    assert no_permission["is_example"] is True and "45 dk" not in no_permission["document"]


@pytest.fixture
def env(tmp_path):
    # Bu modül Postgres'e özgü kilit kullanmaz; yerelde dosya tabanlı SQLite ile tam API testi çalışır.
    url = f"sqlite:///{tmp_path / 'partnership.sqlite'}"
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        company = Company(name="AI Company OS")
        db.add(company)
        db.flush()
        db.add(User(company_id=company.id, username="patron", password_hash=hash_password(PASSWORD)))
        db.add(Business(
            company_id=company.id, source="csv", external_id="partner-1",
            data={"name": "İpek Salon", "email": "ipek@example.com"},
        ))
        db.add(Business(
            company_id=company.id, source="csv", external_id="partner-2",
            data={"name": "Yok İletişim"},
        ))
        company_id = company.id
    app = create_app(url, KEY, secure_cookie=False)
    yield engine, app, company_id
    engine.dispose()


def login(app):
    client = TestClient(app, base_url="https://testserver")
    assert client.post("/api/session", json={"username": "patron", "password": PASSWORD}).status_code == 204
    return client


def test_api_creates_approval_draft_only_once(env):
    engine, app, company_id = env
    client = login(app)
    with Session(engine) as db:
        business_id = db.scalar(select(Business.id).where(Business.external_id == "partner-1"))

    templates = client.get("/api/partnership/templates")
    assert templates.status_code == 200
    assert "muhasebe" in templates.json()["partners"]
    assert templates.json()["commission_min_kurus"] == 200_000

    response = client.post("/api/partnership/drafts", json={
        "business_id": business_id, "partner_type": "muhasebe", "commission_kurus": 250_000,
    })
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "awaiting_approval" and body["consent_confirmed"] is False
    assert body["channel"] == "email" and body["recipient"] == "ipek@example.com"
    assert "2.500 ₺" in body["body"]

    assert client.post("/api/partnership/drafts", json={
        "business_id": business_id, "partner_type": "matbaa", "commission_kurus": 250_000,
    }).status_code == 409
    with Session(engine) as db:
        draft = db.scalar(select(OutreachDraft).where(OutreachDraft.business_id == business_id))
        assert draft is not None and draft.source == "partner" and draft.recipient_source == "kayıt"
        assert db.scalar(select(OutreachDraft.id).where(OutreachDraft.company_id == company_id,
                                                       OutreachDraft.source == "partner")) is not None


def test_api_rejects_missing_contact_and_opted_out(env):
    engine, app, _ = env
    client = login(app)
    with Session(engine) as db, db.begin():
        no_contact = db.scalar(select(Business).where(Business.external_id == "partner-2"))
        opted = Business(company_id=no_contact.company_id, source="csv", external_id="partner-3",
                         data={"name": "Opt Out Salon", "email": "opt@example.com"})
        db.add(opted)
        db.flush()
        db.add(Lead(business_id=opted.id, status="opted_out"))

    for external_id, expected in (("partner-2", 422), ("partner-3", 409)):
        with Session(engine) as db:
            business_id = db.scalar(select(Business.id).where(Business.external_id == external_id))
        response = client.post("/api/partnership/drafts", json={
            "business_id": business_id, "partner_type": "tedarikci",
        })
        assert response.status_code == expected


def test_api_case_study_public_endpoint_hides_numbers(env):
    _, app, _ = env
    client = login(app)
    response = client.post("/api/partnership/case-study", json={
        "title": "Deniz Klinik", "sector": "diş",
        "before": {"response_time": "60 dk"},
        "after": {"response_time": "5 dk"},
    })
    assert response.status_code == 200, response.text
    payload = response.json()
    assert payload["is_example"] is True and "60 dk" not in payload["document"]
