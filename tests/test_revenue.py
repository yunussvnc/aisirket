"""Gelir paneli özeti ve API'si (P1)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend import revenue
from backend.api import create_app
from backend.models import (
    Base, Business, Company, FinanceEntry, Lead, OutreachDraft, Proposal, User,
)
from backend.security import hash_password

KEY = "revenue-test-key-" * 3
PASSWORD = "revenue test password"


def make_engine(tmp_path=None):
    url = f"sqlite:///{tmp_path / 'revenue.sqlite'}" if tmp_path else "sqlite:///:memory:"
    engine = create_engine(url)
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        company = Company(name="AI Company OS")
        other = Company(name="Başka Şirket")
        db.add_all([company, other])
        db.flush()
        db.add(User(company_id=company.id, username="patron", password_hash=hash_password(PASSWORD)))
        site = Business(company_id=company.id, source="site", data={"name": "İpek Salon"},
                        collected_at=datetime.now(UTC) - timedelta(days=2))
        csv = Business(company_id=company.id, source="csv", data={"name": "Deniz Klinik"},
                       collected_at=datetime.now(UTC) - timedelta(days=90))
        foreign = Business(company_id=other.id, source="site", data={"name": "Yabancı"})
        db.add_all([site, csv, foreign])
        db.flush()
        hot = Lead(business_id=site.id, status="hot")
        cold = Lead(business_id=csv.id, status="discovered")
        outside = Lead(business_id=foreign.id, status="hot")
        db.add_all([hot, cold, outside])
        db.flush()
        approved = Proposal(lead_id=hot.id, scope="Randevu", price_kurus=2_990_000,
                            monthly_kurus=240_000, status="approved")
        pending = Proposal(lead_id=cold.id, scope="Vitrin", price_kurus=1_490_000,
                           monthly_kurus=99_000)
        outside_proposal = Proposal(lead_id=outside.id, scope="Otomasyon", price_kurus=4_990_000,
                                    monthly_kurus=490_000, status="approved")
        db.add_all([approved, pending, outside_proposal])
        db.flush()
        db.add(FinanceEntry(company_id=company.id, reference="EFT-1", amount_kurus=1_495_000,
                            kind="payment", proposal_id=approved.id))
        db.add(FinanceEntry(company_id=company.id, reference="EFT-2", amount_kurus=50_000,
                            kind="payment"))  # teklife bağlı değil; kapama sayılmaz
        db.add(OutreachDraft(company_id=company.id, business_id=site.id, channel="email",
                             subject="s", body="b", source="partner", opt_out_line="opt"))
    return engine


def test_report_combines_funnel_money_and_isolation():
    engine = make_engine()
    with Session(engine) as db:
        data = revenue.report(db, 1, days=30)

    assert data["leads"]["total"] == 2 and data["leads"]["recent"] == 1
    assert data["leads"]["hot"] == 1
    assert data["leads"]["by_source"] == {"site": 1, "csv": 1}
    assert data["proposals"]["total"] == 2
    assert data["proposals"]["approved"] == 1 and data["proposals"]["awaiting"] == 1
    assert data["proposals"]["closed"] == 1
    assert data["proposals"]["approval_rate"] == 0.5
    assert data["money"]["approved_monthly_kurus"] == 240_000
    assert data["money"]["pipeline_monthly_kurus"] == 339_000
    assert data["money"]["potential_kurus"] == 4_480_000
    assert data["money"]["deposits_kurus"] == 1_495_000
    assert data["pending_drafts"] == 1
    assert "tahsilat değildir" in data["definitions"]["approved_monthly"]


def test_empty_report_is_zeroed():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db:
        data = revenue.report(db, 42)
    assert data["leads"]["total"] == 0 and data["money"]["deposits_kurus"] == 0
    assert data["proposals"]["close_rate"] == 0.0


def test_api_requires_session_and_validates_days(tmp_path):
    engine = make_engine(tmp_path)
    url = f"sqlite:///{tmp_path / 'revenue.sqlite'}"
    app = create_app(url, KEY, secure_cookie=False)
    with TestClient(app, base_url="https://testserver") as anonymous:
        assert anonymous.get("/api/revenue").status_code == 401
    client = TestClient(app, base_url="https://testserver")
    assert client.post("/api/session", json={"username": "patron", "password": PASSWORD}).status_code == 204
    assert client.get("/api/revenue?days=0").status_code == 422
    assert client.get("/api/revenue?days=999").status_code == 422
    response = client.get("/api/revenue?days=7")
    assert response.status_code == 200
    payload = response.json()
    assert payload["money"]["deposits_kurus"] == 1_495_000
    assert "accepted" not in payload
    engine.dispose()
