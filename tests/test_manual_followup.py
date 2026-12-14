"""Sıcak listenin 3 dokunuşlu takip dizisi (SITE-LEADS-01 / P0-3)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend import manual_digest, sales_rules
from backend.models import Base, Business, Company, Lead, OutreachDraft

NOW = datetime(2026, 12, 14, 18, 0, tzinfo=UTC)


def make_env(lead_status: str = "discovered", age_days: int = 10):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        db.add(Company(id=1, name="ButikAI"))
        business = Business(
            id=1, company_id=1, source="serpapi", external_id="ChI-test",
            data={"name": "İpek Salon", "category": "Kuaför", "phone": "+905551112233",
                  "city": "İstanbul", "district": "Kadıköy"},
        )
        db.add(business)
        db.flush()
        db.add(Lead(id=1, business_id=business.id, status=lead_status))
        db.add(OutreachDraft(
            id=1, company_id=1, business_id=business.id, lead_id=1, channel="whatsapp",
            subject="", body="İlk mesaj", source="PIPELINE", opt_out_line=manual_digest.OPT_OUT,
            status="sent_manual", recipient="+905551112233", recipient_source="kayıt",
            created_by="patron", step=1, created_at=NOW - timedelta(days=age_days),
        ))
    return engine


def allow_follow_up(monkeypatch):
    monkeypatch.setattr(manual_digest.pipeline, "reply_exists", lambda _db, _business_id: False)


def test_three_touch_creates_step_two_and_three(monkeypatch):
    allow_follow_up(monkeypatch)
    engine = make_env()

    with Session(engine) as db, db.begin():
        text, ids = manual_digest.prepare_follow_ups(db, 1, NOW)
        assert len(ids) == 2
        steps = [db.get(OutreachDraft, draft_id).step for draft_id in ids]
        assert steps == [2, 3]
        for draft_id in ids:
            draft = db.get(OutreachDraft, draft_id)
            assert draft.follow_up_of == 1
            assert draft.status == "awaiting_approval"
            assert draft.recipient == "+905551112233"
            assert sales_rules.forbidden_term(draft.body) is None
        assert "TAKİP TASLAKLARI" in text

    with Session(engine) as db, db.begin():
        _, again = manual_digest.prepare_follow_ups(db, 1, NOW)
        assert again == []


def test_recent_first_message_is_not_followed_up(monkeypatch):
    allow_follow_up(monkeypatch)
    engine = make_env(age_days=1)
    with Session(engine) as db, db.begin():
        _, ids = manual_digest.prepare_follow_ups(db, 1, NOW)
        assert ids == []


def test_opted_out_lead_is_skipped(monkeypatch):
    allow_follow_up(monkeypatch)
    engine = make_env(lead_status="opted_out")
    with Session(engine) as db, db.begin():
        _, ids = manual_digest.prepare_follow_ups(db, 1, NOW)
        assert ids == []


def test_replied_business_is_skipped(monkeypatch):
    monkeypatch.setattr(manual_digest.pipeline, "reply_exists", lambda _db, _business_id: True)
    engine = make_env()
    with Session(engine) as db, db.begin():
        _, ids = manual_digest.prepare_follow_ups(db, 1, NOW)
        assert ids == []


def test_follow_up_body_has_no_price_or_guarantee():
    engine = make_env()
    with Session(engine) as db:
        business = db.get(Business, 1)
        for step in (2, 3):
            body = manual_digest.follow_up_body(business, step)
            assert len(body) < 900
            assert sales_rules.forbidden_term(body) is None
            assert "butikai.online" in body
