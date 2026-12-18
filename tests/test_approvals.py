"""Onaylar toplama API'si: kategoriler, insan-okur açıklamalar, sırada bekleyenler ve şirket izolasyonu."""

from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend.api import create_app
from backend.models import (
    Business,
    Company,
    Employee,
    Goal,
    GoalRun,
    Lead,
    Meeting,
    MeetingDecision,
    OutreachDraft,
    Proposal,
    SocialPost,
    ToolCall,
)
from backend.seed import seed

KEY = "approvals-test-key-" * 3
PASSWORD = "approvals test password"


@pytest.fixture
def env(database, monkeypatch):
    monkeypatch.delenv("OUTREACH_DAILY_LIMIT", raising=False)
    monkeypatch.delenv("SALES_AUTO_SEND_ENABLED", raising=False)
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", PASSWORD)
    app = create_app(database, KEY)
    with TestClient(app, base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": PASSWORD}).raise_for_status()
        yield engine, client
    engine.dispose()


def category(data, key):
    return next(row for row in data["categories"] if row["key"] == key)


def test_empty_approvals_lists_all_categories(env):
    _, client = env
    data = client.get("/api/approvals").json()
    assert data["total"] == 0
    assert [row["key"] for row in data["categories"]] == [
        "email", "whatsapp", "report", "proposal", "social", "tool", "decision"]
    assert all(row["pending"] == 0 and row["items"] == [] and row["queued"] == [] for row in data["categories"])
    assert all(row["description"] for row in data["categories"])


def test_approvals_require_session(database):
    app = create_app(database, KEY)
    with TestClient(app, base_url="https://testserver") as client:
        assert client.get("/api/approvals").status_code == 401


def test_categories_aggregate_pending_and_queued_items(env):
    engine, client = env
    now = datetime.now(UTC)
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company))
        other = Company(name="Başka Şirket")
        db.add(other)
        db.flush()
        atlas = db.scalar(select(Employee).where(Employee.company_id == company.id, Employee.department_id.is_(None)))
        assert atlas is not None

        business = Business(company_id=company.id, source="serpapi", data={
            "name": "LAMİS DENT Diş Clinic", "city": "İstanbul", "category": "Diş Kliniği"})
        foreign_business = Business(company_id=other.id, source="serpapi", data={"name": "Yabancı İşletme"})
        db.add_all([business, foreign_business])
        db.flush()
        lead = Lead(business_id=business.id, status="awaiting_approval")
        foreign_lead = Lead(business_id=foreign_business.id, status="awaiting_approval")
        db.add_all([lead, foreign_lead])
        db.flush()
        db.add_all([
            Proposal(lead_id=lead.id, scope="LAMİS DENT için dijital menü. Kapsam: mobil menü ve QR kod.", price_kurus=500_000),
            Proposal(lead_id=foreign_lead.id, scope="Yabancı teklif", price_kurus=999_000),
        ])

        sent_manual = OutreachDraft(
            company_id=company.id, business_id=business.id, lead_id=lead.id, channel="whatsapp", subject="",
            body="İlk mesaj", source="PIPELINE", opt_out_line="opt", status="sent_manual",
            recipient="+905551112233", recipient_source="kayıt", created_by="manual_digest", step=1)
        db.add(sent_manual)
        db.flush()
        db.add_all([
            OutreachDraft(
                company_id=company.id, business_id=business.id, lead_id=lead.id, channel="whatsapp", subject="",
                body="Merhaba, geçen mesajımızı hatırlatmak istedik.", source="PIPELINE", opt_out_line="opt",
                status="awaiting_approval", recipient="+905551112233", recipient_source="kayıt",
                created_by="manual_digest", step=2, follow_up_of=sent_manual.id),
            OutreachDraft(
                company_id=company.id, business_id=business.id, lead_id=lead.id, channel="email",
                subject="Randevu ve müşteri takibi", body="Merhaba, kısa bir not.", source="PIPELINE",
                opt_out_line="opt", status="awaiting_approval", recipient="info@lamis.example",
                recipient_source="site", created_by="pipeline"),
            OutreachDraft(
                company_id=company.id, business_id=business.id, lead_id=lead.id, channel="email",
                subject="Atlas onaylı konu", body="Atlas onayladı.", source="PIPELINE", opt_out_line="opt",
                status="approved", approved_by="atlas", recipient="info@lamis.example",
                recipient_source="site", created_by="pipeline", sending_at=now),
            OutreachDraft(
                company_id=company.id, business_id=business.id, lead_id=lead.id, channel="email",
                subject="Patron onaylı konu", body="Patron onayladı.", source="PIPELINE", opt_out_line="opt",
                status="approved", approved_by="patron", recipient="info@lamis.example",
                recipient_source="site", created_by="pipeline"),
            OutreachDraft(
                company_id=company.id, business_id=business.id, lead_id=lead.id, channel="email",
                subject="Belirsiz konu", body="Sonuç belirsiz.", source="PIPELINE", opt_out_line="opt",
                status="unknown", error_code="crash_unknown", recipient="info@lamis.example",
                recipient_source="site", created_by="pipeline"),
            OutreachDraft(
                company_id=company.id, business_id=business.id, lead_id=lead.id, channel="email",
                subject="Reddedilen", body="Reddedildi.", source="PIPELINE", opt_out_line="opt",
                status="rejected", recipient="info@lamis.example", recipient_source="site", created_by="pipeline"),
        ])

        goal = Goal(company_id=company.id, instruction="Günlük potansiyel müşteri araştırması yap ve raporla.")
        db.add(goal)
        db.flush()
        goal_id = goal.id
        db.add(GoalRun(goal_id=goal.id, company_id=company.id, status="awaiting_approval",
                       plan_source="GEMINI", final_report="## Özet\n**3 aday** bulundu.\n\n- Öneri: ilk temas"))
        queue_goal = Goal(company_id=company.id, instruction="Toplantı kuyruğu")
        db.add(queue_goal)
        db.flush()
        meeting = Meeting(company_id=company.id, queue_goal_id=queue_goal.id, topic="Haftalık değerlendirme",
                          agenda=["Bütçe"], status="concluded", created_by="patron")
        db.add(meeting)
        db.flush()
        db.add(MeetingDecision(meeting_id=meeting.id, kind="approval_required", content="Bütçe artırılsın mı?",
                               requires_patron=True))
        db.add(ToolCall(company_id=company.id, goal_id=goal.id, employee_id=atlas.id, tool="web.search",
                        access="read", status="awaiting_approval", arguments={"query": "kafe"}, source="AGENT"))
        db.add_all([
            SocialPost(company_id=company.id, account_id="17840000000000001", caption="Yeni içerik açıklaması",
                       media_type="IMAGE", status="draft", scheduled_at=now + timedelta(days=1)),
            SocialPost(company_id=company.id, account_id="17840000000000001", caption="Atlas onayladı",
                       media_type="IMAGE", status="draft", approved_at=now, scheduled_at=now + timedelta(days=2)),
        ])

    data = client.get("/api/approvals").json()
    # Karar bekleyen: 2 e-posta + 1 WhatsApp + 1 rapor + 1 teklif + 1 sosyal + 1 araç + 1 karar = 8
    assert data["total"] == 8
    assert category(data, "email")["pending"] == 2
    assert category(data, "whatsapp")["pending"] == 1
    assert category(data, "report")["pending"] == 1
    assert category(data, "proposal")["pending"] == 1
    assert category(data, "social")["pending"] == 1
    assert category(data, "tool")["pending"] == 1
    assert category(data, "decision")["pending"] == 1

    email = category(data, "email")
    assert len(email["queued"]) == 2
    pending_email = next(item for item in email["items"] if item["status"] == "awaiting_approval")
    assert pending_email["title"] == "LAMİS DENT Diş Clinic adresine e-posta"
    assert pending_email["subject"] == "Randevu ve müşteri takibi"
    assert pending_email["to"] == "info@lamis.example"
    assert "Gönder" in pending_email["effect"]
    assert pending_email["actions"] == ["approve", "reject", "edit"]
    assert "Atlas satış hattı" in pending_email["meta"]
    unknown = next(item for item in email["items"] if item["status"] == "unknown")
    assert "belirsiz" in unknown["title"].lower()
    assert unknown["actions"] == ["resolve_sent", "resolve_not_sent"]
    auto = next(item for item in email["queued"] if item["queued_kind"] == "auto")
    assert "Onay gerekmiyor" in auto["effect"] and auto["actions"] == ["reject"]
    manual = next(item for item in email["queued"] if item["queued_kind"] == "manual")
    assert manual["actions"] == ["send", "reject"] and "Gönder" in manual["effect"]
    assert all(item["subject"] != "Reddedilen" for item in email["items"] + email["queued"])

    whatsapp = category(data, "whatsapp")
    wa = whatsapp["items"][0]
    assert wa["title"] == "LAMİS DENT Diş Clinic için WhatsApp mesajı"
    assert "2. dokunuş · hatırlatma" in wa["meta"] and "Atlas günlük paketi" in wa["meta"]
    assert "kendi telefonundan" in wa["effect"]
    assert "doğrulanmadı" in wa["note"]
    assert wa["actions"] == ["approve", "reject", "edit"]
    assert wa["body"] == "Merhaba, geçen mesajımızı hatırlatmak istedik."
    assert wa["recipient"] == "+905551112233"
    assert whatsapp["queued"] == []

    report = category(data, "report")["items"][0]
    assert report["title"] == "Günlük müşteri araştırması raporu"
    assert report["reference"] == f"#{goal_id}"
    assert "3 aday" in report["summary"] and "##" not in report["summary"]
    assert "Özet" in report["body"]
    assert "Dışarıya mesaj gönderilmez" in report["effect"]
    assert report["actions"] == ["approve", "reject"]

    proposal = category(data, "proposal")["items"][0]
    assert proposal["title"] == "LAMİS DENT Diş Clinic için teklif"
    assert proposal["price_text"] == "5.000 ₺"
    assert "Nitelikli" in proposal["effect"]
    assert all("Yabancı" not in str(item) for item in category(data, "proposal")["items"])

    social = category(data, "social")["items"][0]
    assert social["title"] == "Instagram gönderisi onayı"
    assert "planlanan saatte yayımlanır" in social["effect"]
    assert social["actions"] == ["approve", "cancel"]
    assert category(data, "social")["pending"] == 1  # Atlas'ın onayladığı taslak onay beklemez

    tool = category(data, "tool")["items"][0]
    assert tool["title"].endswith("web.search aracı")
    assert "hiçbir mesaj" in tool["effect"]
    assert '"query": "kafe"' in tool["body"]

    decision = category(data, "decision")["items"][0]
    assert decision["title"] == "Toplantı kararı onayı"
    assert decision["body"] == "Bütçe artırılsın mı?"
    assert "Haftalık değerlendirme" in decision["meta"]
    assert "geri alınamaz" in decision["effect"]


def test_approving_whatsapp_moves_item_to_ready_queue(env):
    engine, client = env
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company))
        business = Business(company_id=company.id, source="serpapi", data={"name": "Noorzad Diş", "city": "İstanbul"})
        db.add(business)
        db.flush()
        draft = OutreachDraft(
            company_id=company.id, business_id=business.id, channel="whatsapp", subject="",
            body="Merhaba, kısa bir mesaj.", source="PIPELINE", opt_out_line="opt", status="awaiting_approval",
            recipient="+905551112244", recipient_source="kayıt", created_by="manual_digest", step=1)
        db.add(draft)
        db.flush()
        draft_id = draft.id

    before = client.get("/api/approvals").json()
    assert category(before, "whatsapp")["pending"] == 1 and category(before, "whatsapp")["queued"] == []

    client.post(f"/api/outreach/{draft_id}/approve", json={}).raise_for_status()

    after = client.get("/api/approvals").json()
    whatsapp = category(after, "whatsapp")
    assert whatsapp["pending"] == 0 and len(whatsapp["queued"]) == 1
    ready = whatsapp["queued"][0]
    assert ready["actions"] == ["open_whatsapp", "mark_sent", "reject"]
    assert ready["whatsapp_url"].startswith("https://wa.me/905551112244")
    assert "Gönderdim" in ready["effect"]
    assert after["total"] == 0
