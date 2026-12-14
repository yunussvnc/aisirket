"""Tek sayfalık teklif ve kapora kaydı (SITE-LEADS-01 / P0-4)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend import finance, proposal_template
from backend.models import Base, Business, Company, FinanceEntry, Lead, Proposal

ROOT = Path(__file__).resolve().parents[1]


def test_prices_match_public_site_config():
    source = (ROOT / "public-site/src/config/pricing.ts").read_text(encoding="utf-8")
    for plan_id, setup, monthly in (
        ("vitrin", 14_900, 990),
        ("randevu", 29_900, 2_400),
        ("otomasyon", 49_900, 4_900),
    ):
        assert proposal_template.PLANS[plan_id]["setup_kurus"] == setup * 100
        assert proposal_template.PLANS[plan_id]["monthly_kurus"] == monthly * 100
        assert f"setup: {setup}," in source
        assert f"monthly: {monthly}," in source
    assert proposal_template.AUDIT_FEE_KURUS == 3_900 * 100
    assert "price: 3900," in source


def test_document_contains_terms_and_deducts_audit():
    doc = proposal_template.build_proposal("randevu", "İpek Salon", audit_paid=True)
    assert doc["setup_kurus"] == 2_600_000
    assert doc["deposit_kurus"] == 1_300_000
    assert doc["monthly_kurus"] == 240_000
    for text in ("%50", "14 gün", "KDV hariç", "KVKK", "butikai.online", "Denetimi"):
        assert text in doc["document"]
    assert proposal_template.format_kurus(2_990_000) == "29.900 ₺"
    assert "1.000 servis mesajı" in doc["document"]
    assert "%15" in doc["document"]
    vitrin = proposal_template.build_proposal("vitrin")
    assert "servis mesajı" not in vitrin["document"]


def test_unknown_plan_is_rejected():
    with pytest.raises(ValueError):
        proposal_template.build_proposal("yok")


def make_engine():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        db.add(Company(id=1, name="ButikAI"))
        db.add(Business(id=1, company_id=1, source="site", external_id="site-1", data={}))
        db.flush()
        db.add(Lead(id=1, business_id=1, status="awaiting_approval"))
        db.flush()
        db.add(Proposal(id=1, lead_id=1, scope="Randevu", price_kurus=2_990_000))
    return engine


def test_deposit_is_idempotent_and_must_match_half():
    engine = make_engine()
    with Session(engine) as db, db.begin():
        proposal = db.get(Proposal, 1)
        first = finance.record_deposit(db, 1, proposal, "EFT-2026-001", 1_495_000)
        assert first["kind"] == "payment" and first["idempotent"] is False
        second = finance.record_deposit(db, 1, proposal, "EFT-2026-001", 1_495_000)
        assert second["id"] == first["id"] and second["idempotent"] is True
        assert db.query(FinanceEntry).count() == 1

    with Session(engine) as db:
        proposal = db.get(Proposal, 1)
        with pytest.raises(ValueError, match="yarısı"):
            finance.record_deposit(db, 1, proposal, "EFT-2026-002", 100)
        # Aynı referans farklı bir kayıtla kullanılamaz.
        db.add(FinanceEntry(company_id=1, reference="USED", amount_kurus=500, kind="expense"))
        db.flush()
        with pytest.raises(ValueError, match="başka bir kayıt"):
            finance.record_deposit(db, 1, proposal, "USED", 1_495_000)
        db.rollback()
        assert finance.totals(db, 1)["received_kurus"] == 1_495_000
