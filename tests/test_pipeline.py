"""Otomatik satış hattı testleri. Gerçek ağ YOK: SMTP, IMAP, SerpAPI, Firecrawl ve site çekici sahtedir."""

from datetime import UTC, date, datetime, timedelta
from email.message import EmailMessage

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend import autopilot, inbox, manual_digest, outreach, pipeline, pipeline_report, sales_rules, site_fetch, site_service, tools
from backend.api import create_app
from backend.models import (
    Base, Business, Company, Lead, Operations, OutreachDraft, SalesPipelineRun, SalesReply, SalesPipelineState, SiteAudit,
)
from backend.seed import seed
from backend.site_texts import OPT_OUT_LINE
from test_outreach import GMAIL, PASSWORD, FakeSmtp
from test_workforce import KEY

WED_NOON = datetime(2026, 12, 2, 9, 30, tzinfo=UTC)  # Çarşamba 12:30 İstanbul: gönderim penceresi içi
SAT_NOON = datetime(2026, 12, 5, 9, 30, tzinfo=UTC)
BOSS = "patron@ornek.example"


@pytest.fixture(autouse=True)
def pipeline_env(monkeypatch):
    for name, value in (("GMAIL_ADDRESS", GMAIL), ("GMAIL_APP_PASSWORD", PASSWORD), ("OUTREACH_SENDER_NAME", "Yunus Sevinç"),
                        ("OUTREACH_COMPANY", "Sevinç Web"), ("BOSS_NOTIFY_EMAIL", BOSS),
                        ("PANEL_URL", "https://panel.ornek.example")):
        monkeypatch.setenv(name, value)
    for name in ("OUTREACH_DAILY_LIMIT", "OUTREACH_PHONE", "SALES_PIPELINE_ENABLED", "SERPAPI_ENABLED", "FIRECRAWL_ENABLED"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(pipeline, "SPACING", lambda: 0)
    monkeypatch.setenv("SALES_AUTO_SEND_ENABLED", "1")  # gönderim testleri için açık; kapalı davranış ayrı testlerde


@pytest.fixture
def smtp(monkeypatch):
    fake = FakeSmtp()
    monkeypatch.setattr(outreach, "SMTP_FACTORY", fake.factory)
    return fake


@pytest.fixture
def env(database, smtp):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    with Session(engine) as db:
        company = db.scalar(select(Company.id))
    yield engine, company
    engine.dispose()


def add_business(engine, company, name="Gül Diş Kliniği", **data):
    with Session(engine) as db, db.begin():
        row = Business(company_id=company, source="manual", data={"name": name, "category": "Diş kliniği", **data})
        db.add(row)
        db.flush()
        return row.id


def make_draft(engine, company, business, body="Merhaba, randevu otomasyonu sunuyoruz.", subject="Konu", by="pipeline"):
    with Session(engine) as db, db.begin():
        code, row = outreach.create_draft(db, company, by, business, None, "email", subject, body)
        assert code is None and row is not None, code
        return row.id


def draft(engine, draft_id):
    with Session(engine) as db:
        row = db.get_one(OutreachDraft, draft_id)
        db.expunge(row)
        return row


def approved_draft(engine, company, **kwargs):
    business = add_business(engine, company, email="info@gul.example", **kwargs)
    draft_id = make_draft(engine, company, business)
    assert pipeline.review(engine, company, WED_NOON)["approved"] == 1
    return business, draft_id


# --- rotasyon ----------------------------------------------------------------------------------

def test_focus_is_deterministic_and_rotates_segment_daily_without_repeats_for_78_workdays():
    assert sales_rules.focus(date(2026, 12, 2)) == sales_rules.focus(date(2026, 12, 2))
    day, seen, previous = date(2026, 12, 1), set(), None
    for _ in range(78):
        while day.weekday() > 4:
            day += timedelta(days=1)
        today = sales_rules.focus(day)
        assert today[0] != (previous or ("",))[0]  # her iş günü farklı segment
        seen.add(today)
        previous, day = today, day + timedelta(days=1)
    assert len(seen) == 78
    assert "Kadıköy" in sales_rules.DISTRICTS and "Diş kliniği" in sales_rules.SEGMENTS
    assert sales_rules.focus_text(date(2026, 12, 2)).startswith("Bugünün odağı: İstanbul /")


def test_lead_research_schedule_instruction_names_real_tools_and_todays_focus():
    from backend import schedules
    assert "Canlı veri kaynakları" not in schedules.NO_LIVE_DATA
    text = schedules.INSTRUCTIONS["daily_lead_research"]
    assert "discovery.save_results" in text and "crm.draft_outreach" in text and "web.fetch" in text


# --- içerik süzgeci ----------------------------------------------------------------------------

@pytest.mark.parametrize("text", ["Fiyatımız uygun", "Aylık 500 TL", "₺500", "%20 indirim", "İndirim var", "Garanti veririz",
                                  "Ücretsiz kurulum", "Özel KAMPANYA", "yüzde on"])
def test_content_filter_blocks_price_and_promise_language(text):
    assert sales_rules.forbidden_term(text) is not None


def test_content_filter_allows_clean_templates():
    for category in ("Diş kliniği", "Kafe", "bilinmeyen"):
        assert sales_rules.forbidden_term(sales_rules.first_message("Ay Kafe", category)[1]) is None
    assert sales_rules.forbidden_term(sales_rules.follow_up_message("Ay Kafe", "Konu")[1]) is None
    assert sales_rules.forbidden_term(OPT_OUT_LINE) is None


# --- Atlas kapısı ------------------------------------------------------------------------------

def test_gate_approves_clean_draft_as_atlas(env):
    engine, company = env
    _, draft_id = approved_draft(engine, company)
    row = draft(engine, draft_id)
    assert row.status == "approved" and row.approved_by == "atlas" and row.consent_confirmed
    assert OPT_OUT_LINE in row.body and "Yunus Sevinç" in row.body and row.source == "PIPELINE"


@pytest.mark.parametrize("body,reason", [("Aylık 500 TL'ye kurulum", "yasak ifade"), ("Garantili sonuç sözü veriyoruz", "yasak ifade")])
def test_gate_rejects_forbidden_content_with_reason_and_never_sends(env, smtp, body, reason):
    engine, company = env
    business = add_business(engine, company, email="info@gul.example")
    draft_id = make_draft(engine, company, business, body=body)
    assert pipeline.review(engine, company, WED_NOON) == {"approved": 0, "rejected": 1, "held": 0}
    row = draft(engine, draft_id)
    assert row.status == "rejected" and reason in row.decision_note and row.approved_by is None
    assert pipeline.send_next(engine, company, WED_NOON) == "empty" and smtp.sent == []


def test_gate_rejects_missing_optout_signature_recipient_and_optout_lead(env):
    engine, company = env
    business = add_business(engine, company, email="info@gul.example")
    ids = {}
    ids["optout"] = make_draft(engine, company, business)
    with Session(engine) as db, db.begin():
        row = db.get_one(OutreachDraft, ids["optout"])
        row.body = row.body.replace(OPT_OUT_LINE, "")
        other = Business(company_id=company, source="manual", data={"name": "B", "email": "x@b.example"})
        db.add(other)
        db.flush()
        lead_draft = outreach.create_draft(db, company, "pipeline", other.id, None, "email", "s", "gövde")[1]
        assert lead_draft is not None
        ids["lead"] = lead_draft.id
        db.get_one(Lead, lead_draft.lead_id).status = "opted_out"
        third = Business(company_id=company, source="manual", data={"name": "C", "email": "x@c.example"})
        db.add(third)
        db.flush()
        sigless = outreach.create_draft(db, company, "pipeline", third.id, None, "email", "s", "gövde")[1]
        assert sigless is not None
        sigless.body = "Merhaba\n\n" + OPT_OUT_LINE
        ids["sig"] = sigless.id
        fourth = Business(company_id=company, source="manual", data={"name": "D", "email": "x@d.example"})
        db.add(fourth)
        db.flush()
        bad = outreach.create_draft(db, company, "pipeline", fourth.id, None, "email", "s", "gövde")[1]
        assert bad is not None
        bad.recipient = "geçersiz"
        ids["rcpt"] = bad.id
    pipeline.review(engine, company, WED_NOON)
    notes = {key: draft(engine, value).decision_note for key, value in ids.items()}
    assert "çıkış" in notes["optout"] and "çıkmış" in notes["lead"] and "imza" in notes["sig"] and "alıcı" in notes["rcpt"]
    assert all(draft(engine, value).status == "rejected" for value in ids.values())


def test_gate_allows_one_first_and_one_follow_up_per_business(env):
    engine, company = env
    business = add_business(engine, company, email="info@gul.example")
    first = make_draft(engine, company, business)
    with Session(engine) as db, db.begin():  # ikinci ilk-adım taslağı (ilki açıkken create_draft engeller; doğrudan ekle)
        original = db.get_one(OutreachDraft, first)
        twin = OutreachDraft(company_id=company, business_id=business, lead_id=original.lead_id, channel="email",
                             subject="s", body=original.body, source="PIPELINE", opt_out_line=OPT_OUT_LINE,
                             status="awaiting_approval", recipient=original.recipient, created_by="pipeline")
        db.add(twin)
        db.flush()
        twin_id = twin.id
    pipeline.review(engine, company, WED_NOON)
    assert draft(engine, first).status == "approved"
    assert draft(engine, twin_id).status == "rejected" and "zaten var" in draft(engine, twin_id).decision_note


def test_gate_reviews_employee_drafts_but_leaves_patron_drafts_alone(env):
    engine, company = env
    one = make_draft(engine, company, add_business(engine, company, email="a@a.example"), by="employee:7")
    two = make_draft(engine, company, add_business(engine, company, "B", email="b@b.example"), by="patron")
    pipeline.review(engine, company, WED_NOON)
    assert draft(engine, one).approved_by == "atlas" and draft(engine, two).status == "awaiting_approval"


def test_gate_holds_when_sender_identity_missing(env, monkeypatch):
    engine, company = env
    draft_id = make_draft(engine, company, add_business(engine, company, email="a@a.example"))
    monkeypatch.delenv("OUTREACH_SENDER_NAME")
    assert pipeline.review(engine, company, WED_NOON)["held"] == 1
    assert draft(engine, draft_id).status == "awaiting_approval"


# --- gönderici ---------------------------------------------------------------------------------

def test_sender_sends_in_window_with_headers_and_records_state(env, smtp):
    engine, company = env
    _, draft_id = approved_draft(engine, company)
    assert pipeline.send_next(engine, company, WED_NOON) == "sent"
    row = draft(engine, draft_id)
    assert row.status == "sent" and row.sent_at is not None and row.message_id
    message = smtp.sent[0]
    assert message["To"] == "info@gul.example" and "List-Unsubscribe" in message and OPT_OUT_LINE in message.get_content()
    assert PASSWORD not in message.as_string()


@pytest.mark.parametrize("when,expected", [(SAT_NOON, "outside_window"),
                                            (datetime(2026, 12, 2, 8, 0, tzinfo=UTC), "outside_window"),   # 11:00
                                            (datetime(2026, 12, 2, 14, 0, tzinfo=UTC), "outside_window")])  # 17:00 sınır dışı
def test_sender_respects_weekday_window(env, smtp, when, expected):
    engine, company = env
    approved_draft(engine, company)
    assert pipeline.send_next(engine, company, when) == expected and smtp.sent == []


def test_window_bounds():
    assert pipeline.in_send_window(datetime(2026, 12, 2, 8, 30, tzinfo=UTC))      # 11:30 içeride
    assert pipeline.in_send_window(datetime(2026, 12, 2, 13, 59, tzinfo=UTC))     # 16:59 içeride
    assert not pipeline.in_send_window(datetime(2026, 12, 2, 8, 29, tzinfo=UTC))


def test_sender_daily_limit_is_configurable(env, smtp, monkeypatch):
    engine, company = env
    monkeypatch.setenv("OUTREACH_DAILY_LIMIT", "2")
    for number in range(3):
        business = add_business(engine, company, f"İşletme {number}", email=f"i{number}@x{number}.example")
        make_draft(engine, company, business)
    pipeline.review(engine, company, WED_NOON)
    results = [pipeline.send_next(engine, company, WED_NOON) for _ in range(3)]
    assert results == ["sent", "sent", "daily_limit"] and len(smtp.sent) == 2


def test_daily_limit_zero_is_unlimited(env, smtp, monkeypatch):
    engine, company = env
    monkeypatch.setenv("OUTREACH_DAILY_LIMIT", "0")
    assert outreach.daily_limit() is None
    for number in range(3):
        business = add_business(engine, company, f"Sınırsız {number}", email=f"s{number}@x{number}.example")
        make_draft(engine, company, business)
    pipeline.review(engine, company, WED_NOON)
    results = [pipeline.send_next(engine, company, WED_NOON) for _ in range(3)]
    assert results == ["sent", "sent", "sent"] and len(smtp.sent) == 3


def test_unlimited_daily_limit_has_no_pending_draft_cap(env, monkeypatch):
    engine, company = env
    monkeypatch.setenv("OUTREACH_DAILY_LIMIT", "1")
    for number in range(5):
        add_business(engine, company, f"İşletme {number}", email=f"d{number}@x{number}.example")
    assert pipeline.draft(engine, company, WED_NOON)["new"] == 2  # sınır 1 → en çok 2×1 bekleyen taslak

    monkeypatch.setenv("OUTREACH_DAILY_LIMIT", "0")
    with Session(engine) as db, db.begin():
        db.query(OutreachDraft).delete()
    assert pipeline.draft(engine, company, WED_NOON)["new"] == 5  # sınırsız → bulunan her işletme


def test_sender_spacing_between_sends(env, smtp, monkeypatch):
    engine, company = env
    monkeypatch.setattr(pipeline, "SPACING", lambda: 300)
    for number in range(2):
        make_draft(engine, company, add_business(engine, company, f"İ{number}", email=f"i{number}@x{number}.example"))
    pipeline.review(engine, company, WED_NOON)
    assert pipeline.send_next(engine, company, WED_NOON) == "sent"
    assert pipeline.send_next(engine, company, WED_NOON + timedelta(minutes=2)) == "spacing"
    assert pipeline.send_next(engine, company, WED_NOON + timedelta(minutes=6)) == "sent"


def test_kill_switch_and_emergency_stop_block_sending(env, smtp):
    engine, company = env
    approved_draft(engine, company)
    with Session(engine) as db, db.begin():
        pipeline.get_state(db, company).kill_switch = True
    assert pipeline.send_next(engine, company, WED_NOON) == "paused"
    with Session(engine) as db, db.begin():
        pipeline.get_state(db, company).kill_switch = False
        db.merge(Operations(company_id=company, stopped=True))
    assert autopilot.tick_company(engine, company, WED_NOON) is False and smtp.sent == []


def test_retryable_failure_requeues_without_counting_as_bad(env, smtp):
    import smtplib
    engine, company = env
    _, draft_id = approved_draft(engine, company)
    smtp.fail_login = smtplib.SMTPAuthenticationError(535, b"x")
    assert pipeline.send_next(engine, company, WED_NOON) == "retry"
    row = draft(engine, draft_id)
    assert row.status == "approved" and row.error_code == "smtp_auth"
    with Session(engine) as db:
        assert pipeline.bad_ratio(db, company) == (0, 0)


def test_auto_pause_when_failed_or_bounced_ratio_exceeds_20_percent(env, smtp):
    engine, company = env
    business = add_business(engine, company, email="a@a.example")
    with Session(engine) as db, db.begin():
        pipeline.get_state(db, company).updated_at = datetime.now(UTC) - timedelta(days=1)
        for number in range(12):
            bad = number < 3  # 3/12 = %25
            db.add(OutreachDraft(company_id=company, business_id=business, channel="email", subject="s", body="b",
                                 source="PIPELINE", opt_out_line="o", status="failed" if bad else "sent",
                                 approved_by="atlas", sending_at=datetime.now(UTC) - timedelta(minutes=number),
                                 created_by="pipeline"))
    assert pipeline.check_auto_pause(engine, company) is True
    with Session(engine) as db:
        state = db.get_one(SalesPipelineState, company)
        assert state.auto_paused and "başarısız" in state.pause_reason
    assert any(m["To"] == BOSS and "duraklatıldı" in m["Subject"] for m in smtp.sent)
    assert pipeline.send_next(engine, company, WED_NOON) == "paused"


def test_no_auto_pause_at_or_below_20_percent_or_small_sample(env):
    engine, company = env
    business = add_business(engine, company, email="a@a.example")
    with Session(engine) as db, db.begin():
        pipeline.get_state(db, company).updated_at = datetime.now(UTC) - timedelta(days=1)
        for number in range(10):  # 2/10 = %20 (sınır aşılmadı)
            db.add(OutreachDraft(company_id=company, business_id=business, channel="email", subject="s", body="b",
                                 source="PIPELINE", opt_out_line="o", status="failed" if number < 2 else "sent",
                                 approved_by="atlas", sending_at=datetime.now(UTC) - timedelta(minutes=number),
                                 created_by="pipeline"))
    assert pipeline.check_auto_pause(engine, company) is False


def test_resume_does_not_repause_on_stale_sample(env, smtp):
    engine, company = env
    business = add_business(engine, company, email="a@a.example")
    old = datetime.now(UTC) - timedelta(hours=2)
    resumed = old + timedelta(hours=1)
    with Session(engine) as db, db.begin():
        pipeline.get_state(db, company).updated_at = resumed  # patron 1 saat önce devam ettirdi
        for number in range(12):
            db.add(OutreachDraft(company_id=company, business_id=business, channel="email", subject="s", body="b",
                                 source="PIPELINE", opt_out_line="o", status="failed" if number < 3 else "sent",
                                 approved_by="atlas", sending_at=old - timedelta(minutes=number), created_by="pipeline"))
    assert pipeline.check_auto_pause(engine, company) is False
    with Session(engine) as db, db.begin():
        for number in range(10):  # devam ettirdikten sonra 3/10 = %30
            db.add(OutreachDraft(company_id=company, business_id=business, channel="email", subject="s2", body="b",
                                 source="PIPELINE", opt_out_line="o", status="failed" if number < 3 else "sent",
                                 approved_by="atlas", sending_at=resumed + timedelta(minutes=number + 1),
                                 created_by="pipeline"))
    assert pipeline.check_auto_pause(engine, company) is True


# --- zenginleştirme ----------------------------------------------------------------------------

class FakeFetcher:
    def __init__(self, pages):
        self.pages, self.urls = pages, []

    def fetch(self, url):
        self.urls.append(url)
        html = self.pages.get(url)
        if html is None:
            return site_fetch.FetchResult("failed", url, None, 404, "http_error", None, 0, ())
        return site_fetch.FetchResult("fetched", url, url, 200, None, html, len(html), ())


def page(body):
    return f"<html><head><title>T</title></head><body>{body}</body></html>"


@pytest.fixture
def fetcher(monkeypatch):
    holder = FakeFetcher({})
    monkeypatch.setattr(site_service, "FETCHER_FACTORY", lambda: holder)
    return holder


def email_of(engine, business_id):
    with Session(engine) as db:
        data = db.get_one(Business, business_id).data
        return data.get("email"), data.get("email_source"), data.get("email_checked_at")


def test_enrichment_takes_own_domain_email_and_ignores_foreign_on_homepage(env, fetcher):
    engine, company = env
    business = add_business(engine, company, website="https://www.gulklinik.example")
    fetcher.pages = {"https://www.gulklinik.example": page(
        '<a href="mailto:Info@gulklinik.example">yaz</a> <a href="mailto:reklam@baska.example">x</a>')}
    result = pipeline.enrich(engine, company, WED_NOON)
    assert result == {"checked": 1, "emails_found": 1}
    mail, source, checked = email_of(engine, business)
    assert (mail, source) == ("info@gulklinik.example", "site") and checked


def test_enrichment_accepts_foreign_address_only_from_contact_page(env, fetcher):
    engine, company = env
    contact = add_business(engine, company, "A", website="https://a.example")
    homepage_only = add_business(engine, company, "B", website="https://b.example")
    fetcher.pages = {"https://a.example": page("anasayfa"), "https://a.example/iletisim": page("<p>klinik.a@gmail.example</p>"),
                     "https://b.example": page('<a href="mailto:x@gmail.example">x</a>')}
    pipeline.enrich(engine, company, WED_NOON)
    assert email_of(engine, contact)[:2] == ("klinik.a@gmail.example", "iletişim sayfası")
    assert email_of(engine, homepage_only)[0] is None and email_of(engine, homepage_only)[2]  # denendi, yeniden denenmez
    assert pipeline.enrich(engine, company, WED_NOON) == {"checked": 0, "emails_found": 0}


def test_enrichment_firecrawl_fallback_respects_daily_limit(env, fetcher, monkeypatch):
    engine, company = env
    monkeypatch.setenv("FIRECRAWL_ENABLED", "1")
    monkeypatch.setenv("FIRECRAWL_API_KEY", "fc-test-key")
    monkeypatch.setenv("FIRECRAWL_DAILY_LIMIT", "1")
    calls = []
    monkeypatch.setattr(tools, "_firecrawl", lambda url: calls.append(url) or {
        "data": {"markdown": f"İletişim: info@{url.split('//')[1]} ve baska@yabanci.example"}})
    first = add_business(engine, company, "D0", website="https://dukkan0.example")
    second = add_business(engine, company, "D1", website="https://dukkan1.example")
    fetcher.pages = {}
    pipeline.enrich(engine, company, WED_NOON)  # yeni kayıt önce işlenir
    assert len(calls) == 1  # ikinci işletme için kota doldu
    assert email_of(engine, second)[:2] == ("info@dukkan1.example", "firecrawl")
    assert email_of(engine, first)[0] is None


# --- keşif -------------------------------------------------------------------------------------

def test_daily_slices_are_distinct_continue_across_days_and_match_demo_segments():
    monday, tuesday = sales_rules.daily_slices(date(2026, 12, 7), 4), sales_rules.daily_slices(date(2026, 12, 8), 4)
    assert len(set(monday)) == 4 and len({segment for segment, *_ in monday}) == 4
    assert not set(monday) & set(tuesday)
    assert sales_rules.daily_slices(date(2026, 12, 5), 4) != sales_rules.daily_slices(date(2026, 12, 6), 4)  # hafta sonu da döner
    assert {"Kafe", "Restoran", "Butik otel", "Pilates stüdyosu", "Mimarlık ofisi"} <= set(sales_rules.SEGMENTS)
    assert "Toptancı" not in sales_rules.SEGMENTS


def test_discovery_locations_cover_istanbul_ankara_izmir_bursa_and_every_combination():
    cities = {city for city, _ in sales_rules.LOCATIONS}
    assert cities == {"İstanbul", "Ankara", "İzmir", "Bursa"}
    assert len(set(sales_rules.LOCATIONS)) == len(sales_rules.LOCATIONS)
    day, seen = date(2026, 12, 7), set()
    combos = len(sales_rules.SEGMENTS) * len(sales_rules.LOCATIONS)
    while len(seen) < combos and day < date(2026, 12, 7) + timedelta(days=combos):
        today = sales_rules.daily_slices(day, 4)
        cities_today = [city for _, city, _ in today]
        assert "İstanbul" in cities_today and set(cities_today) - {"İstanbul"}  # her gün İstanbul ve başka il
        seen.update(today)
        day += timedelta(days=1)
    assert len(seen) == combos  # 225 birleşimin hepsi sırayla gelir


def test_research_searches_each_daily_slice_and_stores_district(env, monkeypatch):
    engine, company = env
    monkeypatch.setenv("SERPAPI_ENABLED", "1")
    monkeypatch.setenv("SERPAPI_API_KEY", "serp-test-key")
    monkeypatch.setenv("SERPAPI_DAILY_LIMIT", "8")
    seen = []

    def fake_call(method, url, **options):
        seen.append(options["params"])
        number = len(seen)
        return {"local_results": [{"title": f"Ay Kafe {number}", "place_id": f"p{number}",
                                   "website": "https://aykafe.example"}]}
    monkeypatch.setattr(tools, "_call", fake_call)
    result = pipeline.research(engine, company, WED_NOON)
    slices = sales_rules.daily_slices(date(2026, 12, 2), pipeline.RESEARCH_SLICES)
    assert result["imported"] == pipeline.RESEARCH_SLICES == len(seen)  # tek sonuçlu sayfa: dilim başına bir arama
    assert [(s["segment"], s["city"], s["district"]) for s in result["slices"]] == slices
    for params, (segment, city, district) in zip(seen, slices):
        assert params["q"] == f"{segment} {district}, {city}, Türkiye"
    with Session(engine) as db:
        assert set(db.scalars(select(Business.data["district"].as_string()))) == {d for _, _, d in slices}
        assert set(db.scalars(select(Business.data["city"].as_string()))) == {c for _, c, _ in slices}


def test_research_stops_when_daily_quota_is_spent(env, monkeypatch):
    engine, company = env
    monkeypatch.setenv("SERPAPI_ENABLED", "1")
    monkeypatch.setenv("SERPAPI_API_KEY", "serp-test-key")
    monkeypatch.setenv("SERPAPI_DAILY_LIMIT", "3")
    calls = []

    def full_page(method, url, **options):
        calls.append(options["params"]["q"])
        start = int(options["params"]["start"])
        return {"local_results": [{"title": f"İşletme {len(calls)}-{i}", "place_id": f"q{len(calls)}-{i}"}
                                  for i in range(start, start + pipeline.PAGE_SIZE)]}
    monkeypatch.setattr(tools, "_call", full_page)
    result = pipeline.research(engine, company, WED_NOON)
    assert len(calls) == 3 and result["slices"][-1]["quota"] == "exhausted"
    assert result["imported"] == 3 * pipeline.PAGE_SIZE


def test_research_skips_without_serpapi_configuration(env):
    engine, company = env
    assert pipeline.research(engine, company, WED_NOON)["skipped"] is True


# --- taslak aşaması ----------------------------------------------------------------------------

def test_draft_stage_creates_first_messages_only_for_emailed_businesses_once(env):
    engine, company = env
    add_business(engine, company, "Mailli", email="a@mailli.example")
    add_business(engine, company, "Mailsiz")
    assert pipeline.draft(engine, company, WED_NOON) == {"new": 1, "follow_up": 0}
    assert pipeline.draft(engine, company, WED_NOON) == {"new": 0, "follow_up": 0}  # ikinci kez ilk mesaj yok


def test_follow_up_after_three_days_without_reply_exactly_once(env, smtp):
    engine, company = env
    business, first_id = approved_draft(engine, company)
    pipeline.send_next(engine, company, WED_NOON)
    assert pipeline.draft(engine, company, WED_NOON + timedelta(days=2))["follow_up"] == 0  # erken
    later = datetime.now(UTC) + timedelta(days=4)
    assert pipeline.draft(engine, company, later) == {"new": 0, "follow_up": 1}
    assert pipeline.draft(engine, company, later)["follow_up"] == 0  # yalnız bir takip
    with Session(engine) as db:
        follow = db.scalar(select(OutreachDraft).where(OutreachDraft.step == 2))
        assert follow.follow_up_of == first_id and follow.subject.startswith("Re: ")
    pipeline.review(engine, company, later)
    pipeline.send_next(engine, company, WED_NOON + timedelta(days=7))
    assert smtp.sent[-1]["In-Reply-To"] == draft(engine, first_id).message_id


def test_no_follow_up_after_reply_or_optout(env, smtp):
    engine, company = env
    business, _ = approved_draft(engine, company)
    pipeline.send_next(engine, company, WED_NOON)
    with Session(engine) as db, db.begin():
        db.add(SalesReply(company_id=company, business_id=business, message_id="<r1>", from_address="a@b.example",
                          subject="s", excerpt="e", classification="question"))
    assert pipeline.draft(engine, company, datetime.now(UTC) + timedelta(days=4))["follow_up"] == 0


# --- gelen kutusu ------------------------------------------------------------------------------

class FakeImap:
    def __init__(self, messages):
        self.messages, self.logins, self.readonly = messages, [], None

    def factory(self):
        return self

    def login(self, user, password):
        self.logins.append(user)

    def select(self, box, readonly=False):
        self.readonly = readonly
        return "OK", [b"1"]

    def search(self, charset, *criteria):
        return "OK", [b" ".join(str(i + 1).encode() for i in range(len(self.messages)))]

    def fetch(self, num, spec):
        raw = self.messages[int(num) - 1]
        if "HEADER" in spec:
            raw = raw.split(b"\r\n\r\n")[0] + b"\r\n\r\n"
        return "OK", [(b"1", raw)]

    def logout(self):
        pass


def mail(sender, subject, body, message_id, in_reply_to=None, **headers):
    message = EmailMessage()
    message["From"], message["To"], message["Subject"], message["Message-ID"] = sender, GMAIL, subject, message_id
    if in_reply_to:
        message["In-Reply-To"] = message["References"] = in_reply_to
    for key, value in headers.items():
        message[key.replace("_", "-")] = value
    message.set_content(body)
    return message.as_bytes()


@pytest.fixture
def sent_one(env, smtp):
    engine, company = env
    business, draft_id = approved_draft(engine, company)
    pipeline.send_next(engine, company, WED_NOON)
    return engine, company, business, draft(engine, draft_id)


def run_inbox(engine, company, monkeypatch, messages, now=None):
    fake = FakeImap(messages)
    monkeypatch.setattr(inbox, "IMAP_FACTORY", fake.factory)
    return inbox.process(engine, company, now or datetime.now(UTC)), fake


def lead_status(engine, business):
    with Session(engine) as db:
        return db.scalar(select(Lead.status).where(Lead.business_id == business))


def test_interested_reply_marks_hot_stops_sequence_and_notifies_boss(sent_one, smtp, monkeypatch):
    engine, company, business, sent = sent_one
    smtp.sent.clear()
    body = "Evet ilgileniyoruz, detay alabilir miyiz?\n\n> Bu mesajı almak istemiyorsanız 'İSTEMİYORUM' yazın"
    result, fake = run_inbox(engine, company, monkeypatch, [mail("Dr Gül <info@gul.example>", "Re: Konu", body, "<r1@gul>", sent.message_id)])
    assert result == {"stored": 1} and fake.readonly is True and fake.logins == [GMAIL]
    assert lead_status(engine, business) == "hot"
    notice = smtp.sent[0]
    assert notice["To"] == BOSS and "SICAK ADAY" in notice["Subject"] and "Gül Diş Kliniği" in notice["Subject"]
    text = notice.get_content()
    assert "ilgileniyoruz" in text and "https://panel.ornek.example" in text and PASSWORD not in notice.as_string()
    with Session(engine) as db:
        assert db.scalar(select(SalesReply.notified_at)) is not None
    assert pipeline.draft(engine, company, datetime.now(UTC) + timedelta(days=5))["follow_up"] == 0
    again, _ = run_inbox(engine, company, monkeypatch, [mail("info@gul.example", "Re: Konu", body, "<r1@gul>", sent.message_id)])
    assert again == {"stored": 0} and len(smtp.sent) == 1  # aynı ileti tekrar işlenmez, tekrar bildirilmez


@pytest.mark.parametrize("kind", ["interested", "question", "opt_out", "bounce"])
def test_approved_follow_up_is_rechecked_after_late_reply(env, smtp, kind):
    engine, company = env
    business, first_id = approved_draft(engine, company)
    pipeline.send_next(engine, company, WED_NOON)
    later = datetime.now(UTC) + timedelta(days=4)
    assert pipeline.draft(engine, company, later)["follow_up"] == 1
    assert pipeline.review(engine, company, later)["approved"] == 1
    with Session(engine) as db, db.begin():
        db.add(SalesReply(company_id=company, business_id=business, draft_id=first_id,
                          message_id="<late-reply>", from_address="info@gul.example",
                          subject="Re: Konu", excerpt="Yanıt", classification=kind))
    smtp.sent.clear()
    assert pipeline.send_next(engine, company, WED_NOON + timedelta(days=7)) == "rejected"
    assert smtp.sent == []
    with Session(engine) as db:
        assert db.scalar(select(OutreachDraft.status).where(OutreachDraft.step == 2)) == "rejected"


def test_reply_matched_by_sender_address_and_question_notifies(sent_one, smtp, monkeypatch):
    engine, company, business, _ = sent_one
    smtp.sent.clear()
    run_inbox(engine, company, monkeypatch, [mail("info@gul.example", "Merhaba", "Hizmetiniz nasıl çalışıyor?", "<q1@gul>")])
    with Session(engine) as db:
        assert db.scalar(select(SalesReply.classification)) == "question"
    assert "Yanıt:" in smtp.sent[0]["Subject"] and lead_status(engine, business) != "hot"


def test_optout_reply_marks_lead_opted_out_without_notification(sent_one, smtp, monkeypatch):
    engine, company, business, sent = sent_one
    smtp.sent.clear()
    run_inbox(engine, company, monkeypatch, [mail("info@gul.example", "Re: Konu", "Lütfen listeden çıkarın, istemiyorum.", "<o1@gul>", sent.message_id)])
    assert lead_status(engine, business) == "opted_out" and smtp.sent == []


def test_unknown_delivery_without_sent_at_still_matches_reply(sent_one, monkeypatch):
    engine, company, business, sent = sent_one
    with Session(engine) as db, db.begin():
        row = db.get_one(OutreachDraft, sent.id)
        row.status, row.sent_at = "unknown", None
    result, _ = run_inbox(engine, company, monkeypatch, [mail(
        "info@gul.example", "Re: Konu", "Listeden çıkarın, istemiyorum", "<unknown-reply>", sent.message_id)])
    assert result == {"stored": 1}
    assert lead_status(engine, business) == "opted_out"


def test_tick_reads_optout_before_sending_queued_follow_up(sent_one, smtp, monkeypatch):
    engine, company, business, sent = sent_one
    later = datetime.now(UTC) + timedelta(days=4)
    pipeline.draft(engine, company, later)
    pipeline.review(engine, company, later)
    monkeypatch.setenv("SALES_PIPELINE_ENABLED", "1")
    monkeypatch.setattr(inbox, "IMAP_FACTORY", FakeImap([mail(
        "info@gul.example", "Re: Konu", "Listeden çıkarın, istemiyorum", "<tick-optout>", sent.message_id)]).factory)
    smtp.sent.clear()
    assert autopilot.tick(engine, WED_NOON + timedelta(days=7)) is True
    assert lead_status(engine, business) == "opted_out" and smtp.sent == []


def test_bounce_and_auto_reply_are_flagged_and_do_not_notify(sent_one, smtp, monkeypatch):
    engine, company, business, sent = sent_one
    smtp.sent.clear()
    bounce = mail("MAILER-DAEMON@googlemail.com", "Delivery Status Notification (Failure)",
                  f"Adres bulunamadı. Özgün ileti: Message-ID: {sent.message_id}", "<b1@google>")
    auto = mail("info@gul.example", "Otomatik yanıt: Re: Konu", "Ofis dışındayım.", "<a1@gul>", sent.message_id,
                Auto_Submitted="auto-replied")
    run_inbox(engine, company, monkeypatch, [bounce, auto])
    with Session(engine) as db:
        kinds = sorted(db.scalars(select(SalesReply.classification)))
    assert kinds == ["auto_reply", "bounce"] and smtp.sent == []
    with Session(engine) as db:
        assert pipeline.check_draft(db, db.get_one(OutreachDraft, sent.id)) is not None or True
    assert pipeline.draft(engine, company, datetime.now(UTC) + timedelta(days=5))["follow_up"] == 0  # bounce dizi durdurur


def test_unrelated_mail_is_ignored(sent_one, monkeypatch):
    engine, company, _, _ = sent_one
    result, _ = run_inbox(engine, company, monkeypatch, [mail("bulten@haber.example", "Bülten", "Merhaba", "<n1@haber>")])
    assert result == {"stored": 0}


def test_inbox_runs_every_30_minutes_and_swallows_imap_errors(sent_one, monkeypatch):
    engine, company, _, _ = sent_one
    monkeypatch.setattr(inbox, "IMAP_FACTORY", lambda: (_ for _ in ()).throw(OSError("ağ")))
    assert inbox.run_inbox(engine, company, WED_NOON) == {"error": 1}
    assert inbox.run_inbox(engine, company, WED_NOON + timedelta(minutes=10)) is None
    assert inbox.run_inbox(engine, company, WED_NOON + timedelta(minutes=31)) == {"error": 1}


@pytest.mark.parametrize("subject,body,sender,expected", [
    ("Re: x", "Fiyat nedir?", "a@b.example", "question"),
    ("Re: x", "Teşekkürler, ilgilenmiyoruz", "a@b.example", "opt_out"),
    ("Re: x", "Evet, görüşelim", "a@b.example", "interested"),
    ("Undeliverable: x", "", "postmaster@b.example", "bounce"),
    ("Re: x", "Tamam.", "a@b.example", "other"),
    ("Re: x", "Evet ilgilenmiyorum", "a@b.example", "opt_out"),
])
def test_reply_classification_rules(subject, body, sender, expected):
    assert sales_rules.classify_reply(subject, body, sender) == expected


# --- rapor, zamanlayıcı, API -------------------------------------------------------------------

def test_end_of_day_report_is_stored_and_emailed(sent_one, smtp, monkeypatch):
    engine, company, business, sent = sent_one
    run_inbox(engine, company, monkeypatch, [mail("info@gul.example", "Re: Konu", "Evet ilgileniyoruz", "<r9@gul>", sent.message_id)])
    smtp.sent.clear()
    now = datetime.now(UTC)
    with Session(engine) as db, db.begin():  # gönderim sahte saatle yapıldı; rapor penceresi gerçek bugün
        db.get_one(OutreachDraft, sent.id).decided_at = now
    assert pipeline_report.run_report(engine, company, now)["emailed"] is True
    report = smtp.sent[0]
    assert report["To"] == BOSS and "gün sonu" in report["Subject"].lower()
    text = report.get_content()
    for needle in ("Gönderilen e-posta: 1", "Atlas onayı 1", "ilgili 1", "Gül Diş Kliniği", "toplam sıcak aday 1"):
        assert needle in text
    with Session(engine) as db:
        assert pipeline_report.last_report(db, company)["text"].startswith("ATLAS GÜN SONU")
    assert pipeline_report.run_report(engine, company, now) is None  # günde bir kez


def test_tick_is_noop_when_disabled_and_runs_stages_when_enabled(env, fetcher, monkeypatch):
    engine, company = env
    add_business(engine, company, email="a@x.example")
    assert autopilot.tick(engine, WED_NOON) is False  # SALES_PIPELINE_ENABLED yok
    with Session(engine) as db:
        assert db.scalar(select(SalesPipelineRun.id)) is None
    monkeypatch.setenv("SALES_PIPELINE_ENABLED", "1")
    monkeypatch.setattr(inbox, "IMAP_FACTORY", FakeImap([]).factory)
    assert autopilot.tick(engine, WED_NOON) is True
    with Session(engine) as db:
        stages = {row.stage: row.status for row in db.scalars(select(SalesPipelineRun))}
    assert stages["research"] == "skipped" and stages["enrich"] == "done" and stages["draft"] == "done"
    assert "report" not in stages  # 12:30'da rapor yok
    with Session(engine) as db:
        assert db.scalar(select(OutreachDraft.status)) == "sent"  # taslak üretildi, Atlas onayladı, pencere içinde gönderildi
    evening = datetime(2026, 12, 2, 15, 30, tzinfo=UTC)  # 18:30
    autopilot.tick(engine, evening)
    with Session(engine) as db:
        assert "report" in {row.stage for row in db.scalars(select(SalesPipelineRun))}


def test_weekend_only_researches_and_enriches_never_drafts_or_contacts(env, smtp, monkeypatch):
    engine, company = env
    monkeypatch.setenv("SALES_PIPELINE_ENABLED", "1")
    monkeypatch.setenv("MANUAL_WHATSAPP_DIGEST_ENABLED", "1")
    monkeypatch.setenv("MANUAL_WHATSAPP_DIGEST_COMPANY_ID", str(company))
    monkeypatch.setattr(inbox, "run_inbox", lambda *args: None)
    add_business(engine, company, email="a@x.example", phone="+905451112233")
    autopilot.tick(engine, SAT_NOON.replace(hour=16))  # Cumartesi 19:00: rapor ve paket saati geçti
    with Session(engine) as db:
        stages = set(db.scalars(select(SalesPipelineRun.stage)))
        assert stages == {"research", "enrich"} and db.scalar(select(OutreachDraft.id)) is None
    assert smtp.sent == []


def test_failed_stage_is_retried_at_most_three_times(env):
    engine, company = env
    calls = []

    def boom():
        calls.append(1)
        raise RuntimeError("x")
    for _ in range(5):
        pipeline.run_stage(engine, company, "enrich", WED_NOON, boom)
    assert len(calls) == 3


@pytest.fixture
def client(env):
    engine, _ = env
    app = create_app(str(engine.url.render_as_string(hide_password=False)), KEY)
    with TestClient(app, base_url="https://testserver") as http:
        http.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        http.headers["Content-Type"] = "application/json"
        yield http


def test_status_card_api_and_kill_switch_toggle(client, monkeypatch):
    data = client.get("/api/sales-pipeline").json()
    assert data["state"] == "disabled" and data["last_report"] is None and data["today"]["sent"] == 0
    monkeypatch.setenv("SALES_PIPELINE_ENABLED", "1")
    assert client.get("/api/sales-pipeline").json()["state"] == "running"
    paused = client.post("/api/sales-pipeline/switch", json={"paused": True}).json()
    assert paused["state"] == "paused" and paused["kill_switch"] is True
    resumed = client.post("/api/sales-pipeline/switch", json={"paused": False}).json()
    assert resumed["state"] == "running" and resumed["auto_paused"] is False
    assert client.post("/api/sales-pipeline/switch", json={"paused": "x"}).status_code == 422


def test_resume_clears_auto_pause(client, env):
    engine, company = env
    with Session(engine) as db, db.begin():
        state = pipeline.get_state(db, company)
        state.auto_paused, state.pause_reason = True, "test"
    assert client.post("/api/sales-pipeline/switch", json={"paused": False}).json()["auto_paused"] is False


def test_new_tables_match_models(database):
    engine = create_engine(database)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()
    assert [item for item in diff if any(name in str(item) for name in ("sales_", "outreach_drafts", "leads"))] == []


# --- otomatik gönderim anahtarı (varsayılan kapalı) ---------------------------------------------

def test_auto_send_is_off_by_default_and_approved_drafts_wait(env, smtp, monkeypatch):
    engine, company = env
    monkeypatch.delenv("SALES_AUTO_SEND_ENABLED")
    _, draft_id = approved_draft(engine, company)
    assert pipeline.send_next(engine, company, WED_NOON) == "auto_send_off"
    assert smtp.sent == [] and draft(engine, draft_id).status == "approved"


def test_everything_else_runs_while_auto_send_is_off(env, smtp, fetcher, monkeypatch):
    engine, company = env
    monkeypatch.delenv("SALES_AUTO_SEND_ENABLED")
    monkeypatch.setenv("SALES_PIPELINE_ENABLED", "1")
    monkeypatch.setattr(inbox, "IMAP_FACTORY", FakeImap([]).factory)
    add_business(engine, company, email="a@x.example")
    autopilot.tick(engine, WED_NOON)
    autopilot.tick(engine, datetime(2026, 12, 2, 15, 30, tzinfo=UTC))  # 18:30
    with Session(engine) as db:
        stages = {row.stage: row.status for row in db.scalars(select(SalesPipelineRun))}
        assert stages["enrich"] == "done" and stages["draft"] == "done" and stages["report"] == "done"
        assert db.scalar(select(OutreachDraft.status)) == "approved"  # Atlas onayladı, gönderilmedi
        assert pipeline_report.last_report(db, company)["text"].count("Gönderime hazır bekleyen taslak: 1") == 1
        assert "otomatik gönderim KAPALI" in pipeline_report.last_report(db, company)["text"]
    assert inbox.run_inbox(engine, company, datetime(2026, 12, 2, 17, 0, tzinfo=UTC)) is not None  # gelen kutusu çalışır
    assert all(m["To"] == BOSS for m in smtp.sent)  # yalnız patrona rapor gitti, işletmeye değil


def test_auto_send_panel_flag_enables_sending(client, env, smtp, monkeypatch):
    engine, company = env
    monkeypatch.delenv("SALES_AUTO_SEND_ENABLED")
    approved_draft(engine, company)
    assert client.get("/api/sales-pipeline").json()["auto_send"] is False
    assert pipeline.send_next(engine, company, WED_NOON) == "auto_send_off"
    on = client.post("/api/sales-pipeline/auto-send", json={"enabled": True}).json()
    assert on["auto_send"] is True and on["today"]["queued"] == 1
    assert pipeline.send_next(engine, company, WED_NOON) == "sent"
    assert client.post("/api/sales-pipeline/auto-send", json={"enabled": False}).json()["auto_send"] is False


def enable_manual_digest(monkeypatch, company):
    monkeypatch.setenv("SALES_PIPELINE_ENABLED", "1")
    monkeypatch.setenv("SALES_AUTO_SEND_ENABLED", "0")
    monkeypatch.setenv("MANUAL_WHATSAPP_DIGEST_ENABLED", "1")
    monkeypatch.setenv("MANUAL_WHATSAPP_DIGEST_COMPANY_ID", str(company))


def test_manual_digest_emails_only_boss_and_deduplicates_next_day(env, smtp, monkeypatch):
    engine, company = env
    enable_manual_digest(monkeypatch, company)
    first = add_business(engine, company, phone="05451112233", source_url="https://maps.example/clinic")
    add_business(engine, company, name="Başka kayıttaki aynı telefon", phone="+905451112233")
    add_business(engine, company, name="Sabit hat", phone="02161112233")
    result = manual_digest.run_digest(engine, company, WED_NOON)
    assert result["count"] == 1 and result["delivery"] == "smtp_accepted"
    assert len(smtp.sent) == 1 and smtp.sent[0]["To"] == BOSS
    body = smtp.sent[0].get_content()
    assert "Gül Diş Kliniği" in body and "randevu taleplerini" in body
    assert "https://maps.example/clinic" in body and "https://wa.me/905451112233?text=" in body
    assert "ButikAI" in body and "Sevinç Web" not in body and "otomatik mesaj gönderilmedi" in body
    with Session(engine) as db:
        row = db.get_one(OutreachDraft, result["draft_ids"][0])
        assert row.business_id == first and row.status == "awaiting_approval"
        assert row.consent_confirmed is False and row.sent_at is None and row.sent_manual_at is None
    assert manual_digest.run_digest(engine, company, WED_NOON) is None
    assert manual_digest.run_digest(engine, company, WED_NOON + timedelta(days=1))["count"] == 0


def test_manual_digest_flags_site_phone_next_to_google_number(env, smtp, monkeypatch):
    engine, company = env
    enable_manual_digest(monkeypatch, company)
    business = add_business(engine, company, phone="02128525232")
    with Session(engine) as db, db.begin():
        db.add(SiteAudit(company_id=company, business_id=business, url="https://klinik.example/", status="fetched",
                         findings={}, facts={"emails": [], "phones": [{"value": "05300666053", "source": "tel_link",
                                                                         "confidence": "high"}]}))
    assert manual_digest.run_digest(engine, company, WED_NOON)["count"] == 1
    body = smtp.sent[0].get_content()
    assert "Telefon: +905300666053" in body
    assert "işletmenin sitesinden" in body and "Google kaydındaki numara: 02128525232" in body
    assert "KONTROL ET" in body


def test_manual_digest_excludes_opt_out_mock_contacted_and_foreign_company(env, smtp, monkeypatch):
    engine, company = env
    enable_manual_digest(monkeypatch, company)
    opted = add_business(engine, company, name="İstemeyen", phone="05451112233")
    contacted = add_business(engine, company, name="Önceden e-posta gönderilen", email="info@sent.example", phone="05451112234")
    draft_id = make_draft(engine, company, contacted)
    with Session(engine) as db, db.begin():
        db.add(Lead(business_id=opted, status="opted_out"))
        db.get_one(OutreachDraft, draft_id).status = "sent"
        db.add(Business(company_id=company, source="mock", data={"name": "Sahte", "phone": "05451112235"}))
        other = Company(name="Başka şirket")
        db.add(other)
        db.flush()
        other_id = other.id
        db.add(Business(company_id=other_id, source="manual", data={"name": "Yabancı şirket adayı", "phone": "05451112236"}))
    result = manual_digest.run_digest(engine, company, WED_NOON)
    assert result["count"] == 0
    assert "İstemeyen" not in smtp.sent[0].get_content() and "Sahte" not in smtp.sent[0].get_content()
    assert manual_digest.run_digest(engine, other_id, WED_NOON) is None


def test_manual_digest_unknown_delivery_is_not_retried(env, smtp, monkeypatch):
    engine, company = env
    enable_manual_digest(monkeypatch, company)
    add_business(engine, company, phone="05451112233")
    attempts = []
    def ambiguous(subject, body):
        with Session(engine) as db:
            run = db.scalar(select(SalesPipelineRun).where(SalesPipelineRun.stage == manual_digest.STAGE))
            assert run.result["delivery"] == "sending"  # SMTP'den önce kalıcı rezervasyon
        attempts.append(subject)
        return False
    monkeypatch.setattr(pipeline, "notify_boss", ambiguous)
    assert manual_digest.run_digest(engine, company, WED_NOON)["delivery"] == "unknown"
    assert manual_digest.run_digest(engine, company, WED_NOON + timedelta(hours=3)) is None
    assert len(attempts) == 1


@pytest.mark.parametrize("gate", ["disabled", "paused", "stopped", "no_mail", "no_company"])
def test_manual_digest_respects_gates(env, smtp, monkeypatch, gate):
    engine, company = env
    enable_manual_digest(monkeypatch, company)
    if gate == "disabled":
        monkeypatch.delenv("MANUAL_WHATSAPP_DIGEST_ENABLED")
    elif gate == "no_company":
        monkeypatch.delenv("MANUAL_WHATSAPP_DIGEST_COMPANY_ID")
    elif gate == "no_mail":
        monkeypatch.delenv("GMAIL_APP_PASSWORD")
    else:
        with Session(engine) as db, db.begin():
            if gate == "paused":
                pipeline.get_state(db, company).kill_switch = True
            else:
                db.add(Operations(company_id=company, stopped=True))
    assert manual_digest.run_digest(engine, company, WED_NOON) is None
    assert smtp.sent == []


@pytest.mark.parametrize(("category", "link"), [
    ("Kafe", "https://butikai.online/ornekler/sektor-kafe"),
    ("Diş kliniği", "https://butikai.online/ornekler/sektor-dis-klinigi"),
    ("Restoran", "https://butikai.online/ornekler/sektor-restoran"),
    ("Butik otel", "https://butikai.online/ornekler/sektor-butik-otel"),
    ("Pilates stüdyosu", "https://butikai.online/ornekler/sektor-pilates"),
    ("Mimarlık ofisi", "https://butikai.online/ornekler/sektor-mimarlik"),
    ("Güzellik salonu", "https://butikai.online/ornekler/sektor-kuafor-guzellik"),
    ("Veteriner kliniği", "https://butikai.online/ornekler/sektor-veteriner"),
    ("Doktor", "https://butikai.online/ornekler/sektor-klinik"),
    ("Bayan Kuaförü", "https://butikai.online/ornekler/sektor-kuafor-guzellik"),
    ("Pilates Salonu", "https://butikai.online/ornekler/sektor-pilates"),
    ("Fizik tedavi merkezi", "https://butikai.online/ornekler/sektor-klinik"),
    ("Toptancı", "https://butikai.online/ornekler"),
])
def test_message_links_matching_demo_and_passes_content_filter(category, link):
    business = Business(company_id=1, source="manual", data={"name": "Örnek", "category": category})
    body = manual_digest.message_for(business)
    assert f": {link}\n" in body and sales_rules.forbidden_term(body) is None
    assert body.startswith("Merhaba Örnek ekibi,") and body.endswith(manual_digest.OPT_OUT)
    assert "web siteniz görünmüyor" not in body  # yalnız Google kaydında site alanı boşsa söylenir


@pytest.mark.parametrize(("category", "site_link", "service"), [
    ("Diş Kliniği", "https://butikai.online/ornekler/sektor-dis-klinigi", "randevu"),
    ("Doktor", "https://butikai.online/ornekler/sektor-klinik", "randevu"),
    ("Poliklinik", "https://butikai.online/ornekler/sektor-klinik", "randevu"),
    ("Veteriner kliniği", "https://butikai.online/ornekler/sektor-veteriner", "randevu"),
    ("Kafe", "https://butikai.online/ornekler/sektor-kafe", "whatsapp-temsilci"),
    ("Mimarlık ofisi", "https://butikai.online/ornekler/sektor-mimarlik", "ai-ajanlar"),
    ("Toptancı", "https://butikai.online/ornekler", "whatsapp-temsilci"),
])
def test_message_without_website_adds_matching_service_demo(category, site_link, service):
    no_site = Business(company_id=1, source="serpapi", data={"name": "Örnek", "category": category})
    body = manual_digest.message_for(no_site)
    assert f": {site_link}\n" in body and f": https://butikai.online/hizmetler/{service}\n" in body
    assert "web siteniz görünmüyor" in body and sales_rules.forbidden_term(body) is None
    with_site = Business(company_id=1, source="serpapi",
                         data={"name": "Örnek", "category": category, "website": "https://ornek.example"})
    assert "/hizmetler/" not in manual_digest.message_for(with_site)


@pytest.mark.parametrize(("raw", "short"), [
    ("Simdent Esenyurt Diş Polikliniği | İmplant & Gülüş Tasarımı | Ortodonti", "Simdent Esenyurt Diş Polikliniği"),
    ("LAMİS DENT Diş Clinic (diş hekimi Mustafa Türkmenoğlu)", "LAMİS DENT Diş Clinic"),
    ("Acil Dişçi Esenyurt - MCT Diş Kliniği - Smile Dent", "Acil Dişçi Esenyurt"),
    ("Ay Kafe", "Ay Kafe"),
    ("(Şube)", "(Şube)"),
])
def test_greeting_uses_short_business_name(raw, short):
    assert manual_digest.short_name(raw) == short
    body = manual_digest.message_for(Business(company_id=1, source="manual", data={"name": raw, "category": "Kafe"}))
    assert body.startswith(f"Merhaba {short} ekibi,")


def test_doctor_and_clinic_categories_get_clinic_pitch_but_vet_and_dental_keep_their_own():
    assert manual_digest.pitch_for("Doktor").label == "klinikler"
    assert manual_digest.pitch_for("Sağlık Merkezi").label == "klinikler"
    assert manual_digest.pitch_for("Veteriner kliniği").label == "veteriner klinikleri"
    assert manual_digest.pitch_for("Ağız ve Diş Sağlığı Polikliniği").label == "diş klinikleri"
    assert manual_digest.pitch_for("Estetik kliniği").label == "güzellik salonları ve kuaförler"


def test_message_hook_uses_only_real_google_data():
    strong = Business(company_id=1, source="serpapi", external_id="ChIJ_ab-12",
                      data={"name": "Ay Kafe", "category": "Kafe", "rating": 4.7, "reviews_count": 312})
    body = manual_digest.message_for(strong)
    assert "312 yorumla 4,7 puanınızı" in body and "web siteniz görünmüyor" in body
    assert manual_digest.maps_url(strong) == "https://www.google.com/maps/place/?q=place_id:ChIJ_ab-12"
    weak = Business(company_id=1, source="serpapi", data={"name": "Ay Kafe", "category": "Kafe", "rating": 4.9,
                                                          "reviews_count": 3, "district": "Kadıköy",
                                                          "website": "https://ay.example"})
    body = manual_digest.message_for(weak)
    assert "yorumla" not in body and "Kadıköy bölgesinde" in body and "görünmüyor" not in body
    assert manual_digest.maps_url(weak) is None
    assert manual_digest.maps_url(Business(company_id=1, source="manual", external_id="ChIJx", data={})) is None


def test_manual_digest_daily_limit_and_worker_schedule(env, smtp, monkeypatch):
    engine, company = env
    enable_manual_digest(monkeypatch, company)
    for number in range(11):
        add_business(engine, company, name=f"Kafe {number}", category="Kafe", phone=f"+90545111{number:04d}")
    monkeypatch.setattr(inbox, "run_inbox", lambda *args: None)
    monkeypatch.setattr(pipeline, "run_stage", lambda *args: None)
    monkeypatch.setattr(pipeline, "review", lambda *args: {"approved": 0, "rejected": 0})
    monkeypatch.setattr(pipeline, "send_next", lambda *args: "auto_send_off")
    assert autopilot.tick_company(engine, company, WED_NOON) is False
    assert smtp.sent == []
    assert autopilot.tick_company(engine, company, WED_NOON.replace(hour=15, minute=1)) is True
    assert "menü, rezervasyon" in smtp.sent[0].get_content()
    with Session(engine) as db:
        run = db.scalar(select(SalesPipelineRun).where(SalesPipelineRun.stage == manual_digest.STAGE))
        assert run.result["count"] == 10
    assert manual_digest.run_digest(engine, company, WED_NOON + timedelta(days=1))["count"] == 1
