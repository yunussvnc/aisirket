"""Onaylı dış iletişim (aşama 1) testleri. Gerçek ağ YOK: SMTP istemcisi sahtedir (`outreach.SMTP_FACTORY`)."""

import importlib.util
import logging
import smtplib
from datetime import UTC, datetime, timedelta
from email import message_from_bytes, policy
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend import outreach, tools
from backend.agents import effective_tools
from backend.api import create_app
from backend.models import AgentProfile, Base, Business, Company, Employee, Lead, OutreachDraft, SiteAudit, User
from backend.security import hash_password
from backend.seed import seed
from backend.site_texts import OPT_OUT_LINE, SENDER_PLACEHOLDER
from test_workforce import KEY

PASSWORD = "app-pass-secret-xyz1"
GMAIL = "sirket@gmail.example"


class FakeSmtp:
    """Sahte SMTP istemcisi; bağlantı, giriş ve gönderim aşamalarında hata verebilir."""

    def __init__(self, fail_login=None, fail_send=None):
        self.fail_login, self.fail_send = fail_login, fail_send
        self.logins: list[tuple[str, str]] = []
        self.sent: list = []
        self.created = 0

    def factory(self):
        self.created += 1
        return self

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def login(self, user, password):
        if self.fail_login:
            raise self.fail_login
        self.logins.append((user, password))

    def send_message(self, message):
        if self.fail_send:
            raise self.fail_send
        self.sent.append(message)


@pytest.fixture
def smtp(monkeypatch):
    fake = FakeSmtp()
    monkeypatch.setattr(outreach, "SMTP_FACTORY", fake.factory)
    return fake


@pytest.fixture
def configured(monkeypatch):
    for name, value in (("GMAIL_ADDRESS", GMAIL), ("GMAIL_APP_PASSWORD", PASSWORD), ("OUTREACH_SENDER_NAME", "Yunus Sevinç"),
                        ("OUTREACH_COMPANY", "Sevinç Web"), ("OUTREACH_PHONE", "0532 000 00 00")):
        monkeypatch.setenv(name, value)
    monkeypatch.delenv("OUTREACH_DAILY_LIMIT", raising=False)


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for name in ("GMAIL_ADDRESS", "GMAIL_APP_PASSWORD", "OUTREACH_SENDER_NAME", "OUTREACH_COMPANY", "OUTREACH_PHONE",
                 "OUTREACH_DAILY_LIMIT"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def env(database, smtp):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        partner = Company(name="Başka Şirket")
        db.add(partner)
        db.flush()
        db.add(User(company_id=partner.id, username="other", password_hash=hash_password("other test password")))
    app = create_app(database, KEY)
    with TestClient(app, base_url="https://testserver") as client, TestClient(app, base_url="https://testserver") as other:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        other.post("/api/session", json={"username": "other", "password": "other test password"}).raise_for_status()
        client.headers["Content-Type"] = other.headers["Content-Type"] = "application/json"  # panel fetch'leri gibi
        yield engine, client, other
    engine.dispose()


def company_id(engine, name="AI Company OS"):
    with Session(engine) as db:
        return db.scalar(select(Company.id).where(Company.name == name))


def add_business(engine, name="Gül Berber", company=None, **data):
    with Session(engine) as db, db.begin():
        business = Business(company_id=company or company_id(engine), source="manual", data={"name": name, **data})
        db.add(business)
        db.flush()
        return business.id


def employee_id(engine, name="Selin"):
    with Session(engine) as db:
        return db.scalar(select(Employee.id).where(Employee.name == name))


def draft_via_tool(engine, business_id, channel="email", body="Merhaba, sitenizi inceledik.", name="Selin", **extra):
    """Aracı gerçek yolla (precheck + apply) çalıştırır: (ret_kodu | None, sonuç)."""
    with Session(engine) as db, db.begin():
        emp = db.scalar(select(Employee).where(Employee.name == name))
        tool = tools.REGISTRY["crm.draft_outreach"]
        parsed, error = tools.check_args(tool, {"business_id": business_id, "channel": channel, "body": body, **extra})
        assert error is None and parsed is not None, error
        code = tools.precheck_outreach(db, emp.company_id, parsed)
        if code is not None:
            return code, None
        return None, tools.apply(db, tools.Context(emp.company_id, emp.id, None, None), tool, parsed, None)


def only_draft(engine, **filters):
    with Session(engine) as db:
        rows = list(db.scalars(select(OutreachDraft).filter_by(**filters).order_by(OutreachDraft.id)))
        assert len(rows) == 1, rows
        db.expunge_all()
        return rows[0]


def approved_email(engine, client, **business):
    business_id = add_business(engine, email="musteri@ornek.example", **business)
    code, result = draft_via_tool(engine, business_id)
    assert code is None and result.status == "done", result
    draft = only_draft(engine, business_id=business_id)
    client.post(f"/api/outreach/{draft.id}/approve").raise_for_status()
    return draft.id, business_id


# --- alıcı doğrulama ---------------------------------------------------------------------------

@pytest.mark.parametrize("raw,expected", [
    ("0532 123 45 67", "+905321234567"), ("532 123 45 67", "+905321234567"), ("905321234567", "+905321234567"),
    ("+90 (532) 123-45-67", "+905321234567"), ("0090 532 123 45 67", "+905321234567"), ("+44 7700 900123", "+447700900123"),
    ("0212 123 45 67", None), ("12345", None), ("abc", None), ("", None), ("+9053212345678901234", None),
    ("0532 123 45 6x", None), ("++905321234567", None), (None, None), (5321234567, None),
])
def test_normalize_phone(raw, expected):
    assert outreach.normalize_phone(raw) == expected


@pytest.mark.parametrize("raw,ok", [
    ("a@ornek.com", True), ("ad.soyad+etiket@alt.ornek.com.tr", True), ("a@ornek", False), ("a b@ornek.com", False),
    ("a@ornek.com\nBcc: x@y.com", False), ("<a@ornek.com>", False), ("", False), (None, False), ("a@@ornek.com", False),
])
def test_valid_email(raw, ok):
    assert (outreach.valid_email(raw) is not None) is ok


# --- çalışan aracı -----------------------------------------------------------------------------

def test_tool_registry_and_permissions(env):
    engine, client, _ = env
    client.get("/api/workforce/agents")  # ajan profillerini oluşturur
    tool = tools.REGISTRY["crm.draft_outreach"]
    assert tool.access == "write" and tool.provider == "internal" and tool.implemented and tool.executes
    with Session(engine) as db:
        for name, allowed in (("Selin", True), ("Arda", False), ("Atlas", False), ("Mert", False), ("Deniz", False)):
            profile = db.scalar(select(AgentProfile).join(Employee, Employee.id == AgentProfile.employee_id)
                                .where(Employee.name == name))
            assert profile is not None, name
            assert ("crm.draft_outreach" in effective_tools(db, profile)) is allowed, name


def test_model_cannot_give_address_or_number(env):
    tool = tools.REGISTRY["crm.draft_outreach"]
    base = {"business_id": 1, "channel": "email", "body": "Merhaba"}
    assert tools.validate_args(tool, base) is not None
    for extra in ({"to": "x@y.com"}, {"recipient": "x@y.com"}, {"phone": "+905321234567"}, {"email": "x@y.com"}):
        assert tools.validate_args(tool, {**base, **extra}) is None, extra
    assert tools.validate_args(tool, {**base, "channel": "sms"}) is None
    assert tools.validate_args(tool, {**base, "body": "x" * 1501}) is None
    assert tools.validate_args(tool, {**base, "body": "x" * 1500}) is not None
    assert tools.validate_args(tool, {"channel": "email", "body": "x"}) is None  # hedef yok
    assert tools.validate_args(tool, {**base, "lead_id": 2}) is None  # ikisi birden


def test_draft_uses_recorded_contact_and_adds_sender_and_opt_out(env, configured):
    engine, _, _ = env
    business_id = add_business(engine, email="musteri@ornek.example", phone="0532 123 45 67")
    code, result = draft_via_tool(engine, business_id, subject="Web sitesi hakkında")
    assert code is None and result.status == "done" and "Gönderilmedi" in result.summary
    row = only_draft(engine, business_id=business_id)
    assert row.status == "awaiting_approval" and row.recipient == "musteri@ornek.example" and row.channel == "email"
    assert row.redesign_id is None and row.lead_id is not None and row.created_by == f"employee:{employee_id(engine)}"
    assert row.subject == "Web sitesi hakkında"
    assert row.body.startswith("Merhaba, sitenizi inceledik.") and "Yunus Sevinç\nSevinç Web\n0532 000 00 00" in row.body
    assert row.body.endswith(OPT_OUT_LINE) and not row.sent_at and not row.message_id
    code, _ = draft_via_tool(engine, business_id, channel="whatsapp")
    assert code is None
    assert only_draft(engine, business_id=business_id, channel="whatsapp").recipient == "+905321234567"
    assert smtp_untouched(engine)


def smtp_untouched(engine):
    with Session(engine) as db:
        return all(row.sent_at is None and row.status == "awaiting_approval" for row in db.scalars(select(OutreachDraft)))


def test_draft_without_sender_env_uses_placeholder(env):
    engine, _, _ = env
    business_id = add_business(engine, email="musteri@ornek.example")
    assert draft_via_tool(engine, business_id)[0] is None
    assert SENDER_PLACEHOLDER in only_draft(engine, business_id=business_id).body


def test_tool_denials_no_contact_opted_out_duplicate_not_found(env):
    engine, _, other = env
    nothing = add_business(engine, "İletişimsiz")
    assert draft_via_tool(engine, nothing)[0] == "no_contact"
    assert draft_via_tool(engine, nothing, channel="whatsapp")[0] == "no_contact"
    bad = add_business(engine, "Bozuk", email="not-an-email", phone="123")
    assert draft_via_tool(engine, bad)[0] == "no_contact" and draft_via_tool(engine, bad, channel="whatsapp")[0] == "no_contact"
    landline = add_business(engine, "Sabit", phone="0212 123 45 67")
    assert draft_via_tool(engine, landline, channel="whatsapp")[0] == "no_contact"
    out = add_business(engine, "Çıkmış", email="cikmis@ornek.example")
    with Session(engine) as db, db.begin():
        db.add(Lead(business_id=out, status="opted_out"))
    assert draft_via_tool(engine, out)[0] == "opted_out"
    ok = add_business(engine, "Açık", email="acik@ornek.example", phone="05321234567")
    assert draft_via_tool(engine, ok)[0] is None
    assert draft_via_tool(engine, ok)[0] == "duplicate"
    assert draft_via_tool(engine, ok, channel="whatsapp")[0] is None  # başka kanal ayrı
    assert draft_via_tool(engine, ok, channel="whatsapp")[0] == "duplicate"
    assert draft_via_tool(engine, 99999)[0] == "not_found"
    foreign = add_business(engine, "Yabancı", company=company_id(engine, "Başka Şirket"), email="y@ornek.example")
    assert draft_via_tool(engine, foreign)[0] == "not_found"
    for code in ("no_contact", "opted_out", "duplicate"):
        assert tools.reason(code) != tools.reason("request_failed")
    with Session(engine) as db:
        assert len(list(db.scalars(select(OutreachDraft)))) == 2  # yalnız "Açık" için iki kanal


def test_duplicate_released_after_rejection_and_apply_also_enforces_rules(env):
    engine, client, _ = env
    business_id = add_business(engine, email="a@ornek.example")
    assert draft_via_tool(engine, business_id)[0] is None
    draft = only_draft(engine, business_id=business_id)
    client.post(f"/api/outreach/{draft.id}/reject", json={"note": "gerek yok"}).raise_for_status()
    assert draft_via_tool(engine, business_id)[0] is None  # reddedilen taslak yenisini engellemez
    with Session(engine) as db, db.begin():  # apply yolu da kuralları yeniden uygular (yarış güvenliği)
        emp = db.scalar(select(Employee).where(Employee.name == "Selin"))
        parsed = tools.OutreachArgs(business_id=business_id, channel="email", body="Merhaba")
        again = tools.apply(db, tools.Context(emp.company_id, emp.id, None, None), tools.REGISTRY["crm.draft_outreach"], parsed, None)
        assert again.status == "failed" and again.error_code == "duplicate"


def test_employee_prompt_guidance():
    from backend.llm_gateway import DATA_RULE
    assert "crm.draft_outreach" in DATA_RULE and "uydurma" in DATA_RULE and "kibar" in DATA_RULE


# --- onay akışı ve API -------------------------------------------------------------------------

def test_endpoints_require_session(env):
    _, client, _ = env
    anonymous = TestClient(client.app, base_url="https://testserver")
    for method, path in [("get", "/api/outreach"), ("patch", "/api/outreach/1"), ("post", "/api/outreach/1/approve"),
                         ("post", "/api/outreach/1/reject"), ("post", "/api/outreach/1/send"),
                         ("post", "/api/outreach/1/mark-sent")]:
        assert getattr(anonymous, method)(path).status_code == 401, path


def test_approval_flow_edit_reject_and_isolation(env, configured):
    engine, client, other = env
    business_id = add_business(engine, "Kafe Nar", email="nar@ornek.example")
    draft_via_tool(engine, business_id, subject="Merhaba Nar")
    listing = client.get("/api/outreach").json()
    assert listing["channels"]["email"]["configured"] is True and len(listing["items"]) == 1
    item = listing["items"][0]
    assert item["business_name"] == "Kafe Nar" and item["recipient"] == "nar@ornek.example" and item["status"] == "awaiting_approval"
    assert client.get("/api/outreach?status=approved").json()["items"] == []
    # Başka şirket göremez, değiştiremez.
    assert other.get("/api/outreach").json()["items"] == []
    for path, method in [(f"/api/outreach/{item['id']}/approve", "post"), (f"/api/outreach/{item['id']}/send", "post"),
                         (f"/api/outreach/{item['id']}/reject", "post"), (f"/api/outreach/{item['id']}", "patch")]:
        assert getattr(other, method)(path, json={"body": "x"} if method == "patch" else None).status_code in (404, 422), path
    # Düzenleme: çıkış satırı silinemez; alıcı alanı kabul edilmez.
    edited = client.patch(f"/api/outreach/{item['id']}", json={"subject": "Yeni konu", "body": "Yeni gövde"}).json()
    assert edited["subject"] == "Yeni konu" and edited["body"].startswith("Yeni gövde") and OPT_OUT_LINE in edited["body"]
    assert client.patch(f"/api/outreach/{item['id']}", json={"recipient": "x@y.com"}).status_code == 422
    # Gönderim onaydan önce reddedilir.
    assert client.post(f"/api/outreach/{item['id']}/send").status_code == 409
    approved = client.post(f"/api/outreach/{item['id']}/approve").json()
    assert approved["status"] == "approved" and approved["approved_by"] == "patron" and approved["decided_at"]
    assert client.patch(f"/api/outreach/{item['id']}", json={"body": "geç"}).status_code == 409  # onaydan sonra düzenlenmez
    assert client.post(f"/api/outreach/{item['id']}/approve").status_code == 409
    rejected = client.post(f"/api/outreach/{item['id']}/reject", json={"note": "vazgeçtim"}).json()
    assert rejected["status"] == "rejected" and rejected["decision_note"] == "vazgeçtim"
    assert client.post(f"/api/outreach/{item['id']}/send").status_code == 409
    assert client.post("/api/outreach/9999/approve").status_code == 404


# --- e-posta gönderimi -------------------------------------------------------------------------

def test_send_success_message_headers_and_idempotency(env, smtp, configured):
    engine, client, _ = env
    draft_id, _ = approved_email(engine, client)
    first = client.post(f"/api/outreach/{draft_id}/send")
    assert first.status_code == 200 and first.json()["status"] == "sent" and first.json()["sent_at"]
    assert first.json()["message_id"].startswith("<") and smtp.logins == [(GMAIL, PASSWORD)]
    assert len(smtp.sent) == 1
    mail = message_from_bytes(smtp.sent[0].as_bytes(), policy=policy.default)
    assert mail["To"] == "musteri@ornek.example" and GMAIL in mail["From"] and "Yunus Sevinç" in mail["From"]
    assert mail["Message-ID"] == first.json()["message_id"]
    assert mail["List-Unsubscribe"] == f"<mailto:{GMAIL}?subject=%C3%87IKI%C5%9E>"
    assert mail.get_content_type() == "text/plain" and mail.get_content_charset() == "utf-8"
    text = mail.get_content()
    assert "Yunus Sevinç" in text and OPT_OUT_LINE in text and "Sevinç Web" in text
    # Tekrar gönderim: idempotent, ağa çıkılmaz.
    again = client.post(f"/api/outreach/{draft_id}/send")
    assert again.status_code == 200 and again.json()["status"] == "sent" and len(smtp.sent) == 1 and smtp.created == 1
    assert only_draft(engine, id=draft_id).message_id == first.json()["message_id"]


def test_legacy_approval_without_approver_requires_reconfirm(env, smtp, configured):
    engine, client, _ = env
    draft_id, _ = approved_email(engine, client)
    with Session(engine) as db, db.begin():  # eski akış: alıcı gösterilmeden onay, approved_by boş
        db.get_one(OutreachDraft, draft_id).approved_by = None
    view = client.get("/api/outreach").json()
    row = next(item for item in (view["items"] if isinstance(view, dict) else view) if item["id"] == draft_id)
    assert row["needs_reconfirm"] is True
    refused = client.post(f"/api/outreach/{draft_id}/send")
    assert refused.status_code == 409 and refused.json()["code"] == "reconfirm" and smtp.sent == []
    client.post(f"/api/outreach/{draft_id}/approve").raise_for_status()  # alıcı görülerek yeniden onay
    assert client.post(f"/api/outreach/{draft_id}/send").json()["status"] == "sent" and len(smtp.sent) == 1


def test_migration_validators_match_application():
    spec = importlib.util.spec_from_file_location("m0021", Path(__file__).parents[1] / "migrations/versions/0021_outreach_send.py")
    assert spec is not None and spec.loader is not None
    migration = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(migration)
    for raw in ("0532 123 45 67", "532 123 45 67", "905321234567", "+44 7700 900123", "0212 123 45 67", "abc", "",
                "info@ornek.com", "a@b", " x@y.co ", "bad mail@ornek.com", None, 5):
        assert migration.normalize_phone(raw) == outreach.normalize_phone(raw)
        assert migration.valid_email(raw) == outreach.valid_email(raw)


def test_site_email_preference_uses_domain_boundary():
    assert outreach.same_site("info@ornek.com", "ornek.com") and outreach.same_site("a@mail.ornek.com", "ornek.com")
    assert not outreach.same_site("a@kotuornek.com", "ornek.com") and not outreach.same_site("a@ornek.com", "")


def test_send_refused_when_unconfigured_or_sender_missing(env, smtp, monkeypatch):
    engine, client, _ = env
    draft_id, _ = approved_email(engine, client)
    listing = client.get("/api/outreach").json()["channels"]["email"]
    assert listing["configured"] is False and "yapılandırılmadı" in listing["note"]
    refused = client.post(f"/api/outreach/{draft_id}/send")
    assert refused.status_code == 409 and refused.json()["code"] == "not_configured" and smtp.created == 0
    monkeypatch.setenv("GMAIL_ADDRESS", GMAIL)
    assert client.post(f"/api/outreach/{draft_id}/send").json()["code"] == "not_configured"  # şifre yok
    monkeypatch.setenv("GMAIL_APP_PASSWORD", PASSWORD)
    missing = client.post(f"/api/outreach/{draft_id}/send")
    assert missing.status_code == 409 and missing.json()["code"] == "sender_missing" and smtp.created == 0
    monkeypatch.setenv("OUTREACH_SENDER_NAME", "Yunus")
    assert client.post(f"/api/outreach/{draft_id}/send").json()["code"] == "sender_missing"  # şirket yok
    assert only_draft(engine, id=draft_id).status == "approved"  # ret durumu bozmaz
    monkeypatch.setenv("OUTREACH_COMPANY", "Sevinç Web")
    assert client.post(f"/api/outreach/{draft_id}/send").json()["status"] == "sent"
    assert "Sevinç Web" in smtp.sent[0].get_content() and SENDER_PLACEHOLDER not in smtp.sent[0].get_content()


def test_daily_limit(env, smtp, configured, monkeypatch):
    engine, client, _ = env
    monkeypatch.setenv("OUTREACH_DAILY_LIMIT", "2")
    ids = []
    for index in range(3):
        business_id = add_business(engine, f"İşletme {index}", email=f"m{index}@ornek.example")
        draft_via_tool(engine, business_id)
        draft_id = only_draft(engine, business_id=business_id).id
        client.post(f"/api/outreach/{draft_id}/approve").raise_for_status()
        ids.append(draft_id)
    assert [client.post(f"/api/outreach/{i}/send").status_code for i in ids] == [200, 200, 409]
    assert len(smtp.sent) == 2
    assert client.post(f"/api/outreach/{ids[2]}/send").json()["code"] == "daily_limit"
    assert client.get("/api/outreach").json()["sent_today"] == 2
    monkeypatch.setenv("OUTREACH_DAILY_LIMIT", "3")
    assert client.post(f"/api/outreach/{ids[2]}/send").json()["status"] == "sent"


def test_smtp_auth_failure_marks_failed_and_never_leaks_password(env, smtp, configured, caplog):
    engine, client, _ = env
    smtp.fail_login = smtplib.SMTPAuthenticationError(535, f"bad credentials {PASSWORD}".encode())
    draft_id, _ = approved_email(engine, client)
    with caplog.at_level(logging.DEBUG):
        response = client.post(f"/api/outreach/{draft_id}/send")
    assert response.status_code == 200 and response.json()["status"] == "failed" and response.json()["error_code"] == "smtp_auth"
    assert smtp.sent == []
    everything = response.text + client.get("/api/outreach").text + caplog.text + repr(only_draft(engine, id=draft_id).__dict__)
    assert PASSWORD not in everything
    again = client.post(f"/api/outreach/{draft_id}/send")  # failed terminaldir; otomatik tekrar yok
    assert again.status_code == 409 and smtp.created == 1


def test_ambiguous_send_failure_is_unknown_and_not_retried(env, smtp, configured):
    engine, client, _ = env
    smtp.fail_send = TimeoutError(f"timed out {PASSWORD}")
    draft_id, _ = approved_email(engine, client)
    response = client.post(f"/api/outreach/{draft_id}/send")
    assert response.json()["status"] == "unknown" and response.json()["error_code"] == "smtp_timeout"
    smtp.fail_send = None
    retry = client.post(f"/api/outreach/{draft_id}/send")
    assert retry.status_code == 409 and retry.json()["code"] == "unknown" and smtp.sent == [] and PASSWORD not in retry.text
    assert client.post(f"/api/outreach/{draft_id}/approve").status_code == 409


def test_connection_and_refusal_errors_are_failed(env, smtp, configured):
    engine, client, _ = env
    smtp.fail_login = smtplib.SMTPServerDisconnected("closed")
    draft_id, _ = approved_email(engine, client)
    assert client.post(f"/api/outreach/{draft_id}/send").json()["error_code"] == "smtp_connect"
    smtp.fail_login = None
    smtp.fail_send = smtplib.SMTPRecipientsRefused({"x@y.com": (550, b"no")})
    second, _ = approved_email(engine, client, name="İkinci")
    assert client.post(f"/api/outreach/{second}/send").json()["error_code"] == "smtp_refused"


def test_crash_leaves_sending_which_becomes_unknown(env, smtp, configured):
    engine, client, _ = env
    draft_id, _ = approved_email(engine, client)
    with Session(engine) as db, db.begin():
        row = db.get_one(OutreachDraft, draft_id)
        row.status, row.sending_at = "sending", datetime.now(UTC)
    blocked = client.post(f"/api/outreach/{draft_id}/send")
    assert blocked.status_code == 409 and blocked.json()["code"] == "sending" and smtp.created == 0
    with Session(engine) as db, db.begin():
        db.get_one(OutreachDraft, draft_id).sending_at = datetime.now(UTC) - timedelta(minutes=30)
    listed = client.get("/api/outreach").json()["items"][0]
    assert listed["status"] == "unknown" and listed["error_code"] == "crash_unknown"
    assert client.post(f"/api/outreach/{draft_id}/send").json()["code"] == "unknown" and smtp.created == 0


def test_opt_out_blocks_pending_and_approved_and_send(env, smtp, configured):
    engine, client, _ = env
    draft_id, business_id = approved_email(engine, client)
    lead_id = only_draft(engine, id=draft_id).lead_id
    client.post(f"/api/leads/{lead_id}/opt-out").raise_for_status()
    assert only_draft(engine, id=draft_id).status == "rejected"
    assert draft_via_tool(engine, business_id)[0] == "opted_out"
    assert client.post(f"/api/outreach/{draft_id}/send").status_code == 409 and smtp.created == 0
    # Yarış: onaydan sonra, taslak durumuna dokunmadan çıkış kaydedilirse gönderim reddedilir.
    other_id, other_business = approved_email(engine, client, name="Yarış")
    with Session(engine) as db, db.begin():
        db.get_one(Lead, only_draft(engine, id=other_id).lead_id).status = "opted_out"
    refused = client.post(f"/api/outreach/{other_id}/send")
    assert refused.status_code == 409 and refused.json()["code"] == "opted_out" and smtp.created == 0
    assert only_draft(engine, id=other_id).status == "approved"


def test_whatsapp_cannot_be_sent_by_smtp(env, smtp, configured):
    engine, client, _ = env
    business_id = add_business(engine, phone="0532 123 45 67")
    draft_via_tool(engine, business_id, channel="whatsapp")
    draft_id = only_draft(engine, business_id=business_id).id
    client.post(f"/api/outreach/{draft_id}/approve").raise_for_status()
    assert client.post(f"/api/outreach/{draft_id}/send").status_code == 409 and smtp.created == 0


# --- WhatsApp ----------------------------------------------------------------------------------

def test_whatsapp_link_and_manual_mark(env, configured):
    engine, client, other = env
    business_id = add_business(engine, "Salon Gül", phone="0532 123 45 67")
    assert draft_via_tool(engine, business_id, channel="whatsapp", body="Merhaba! Çay & kahve? 100% iyi.")[0] is None
    draft = only_draft(engine, business_id=business_id)
    assert draft.subject == "" and draft.recipient == "+905321234567"
    pending = client.get("/api/outreach").json()["items"][0]
    assert pending["whatsapp_url"] is None  # onaydan önce bağlantı yok
    assert client.post(f"/api/outreach/{draft.id}/mark-sent").status_code == 409
    approved = client.post(f"/api/outreach/{draft.id}/approve").json()
    url = urlsplit(approved["whatsapp_url"])
    assert (url.scheme, url.netloc, url.path) == ("https", "wa.me", "/905321234567")
    assert parse_qs(url.query)["text"] == [approved["body"]] and "%26" in url.query and " " not in url.query
    assert "Yunus Sevinç" in approved["body"] and OPT_OUT_LINE in approved["body"]
    assert other.post(f"/api/outreach/{draft.id}/mark-sent").status_code == 404
    done = client.post(f"/api/outreach/{draft.id}/mark-sent").json()
    assert done["status"] == "sent_manual" and done["sent_manual_at"] and done["whatsapp_url"] is None
    assert client.post(f"/api/outreach/{draft.id}/mark-sent").json()["status"] == "sent_manual"  # idempotent


def test_mark_sent_is_whatsapp_only_and_blocked_for_opted_out(env, configured):
    engine, client, _ = env
    email_id, _ = approved_email(engine, client)
    assert client.post(f"/api/outreach/{email_id}/mark-sent").status_code == 409
    business_id = add_business(engine, "Çıkacak", phone="05329998877")
    draft_via_tool(engine, business_id, channel="whatsapp")
    draft = only_draft(engine, business_id=business_id)
    client.post(f"/api/outreach/{draft.id}/approve").raise_for_status()
    with Session(engine) as db, db.begin():
        db.get_one(Lead, draft.lead_id).status = "opted_out"
    assert client.post(f"/api/outreach/{draft.id}/mark-sent").json()["code"] == "opted_out"


# --- mevcut akışlar ve şema --------------------------------------------------------------------

def test_new_statuses_and_nullable_redesign_match_models(database):
    engine = create_engine(database)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()
    assert [item for item in diff if "outreach_drafts" in str(item)] == []
    assert OutreachDraft.redesign_id.nullable is True


def test_database_rejects_unknown_status(env):
    from sqlalchemy.exc import IntegrityError
    engine, _, _ = env
    business_id = add_business(engine, email="a@ornek.example")
    with pytest.raises(IntegrityError), Session(engine) as db, db.begin():
        db.add(OutreachDraft(company_id=company_id(engine), business_id=business_id, channel="email", subject="x", body="y",
                             source="PATRON", opt_out_line="z", status="delivered"))


# --- inceleme düzeltmeleri ---------------------------------------------------------------------

def add_audit(engine, business_id, emails=(), phones=()):
    with Session(engine) as db, db.begin():
        db.add(SiteAudit(company_id=company_id(engine), business_id=business_id, url="https://berber.example/", status="fetched",
                         findings={}, facts={"emails": list(emails), "phones": list(phones)}))


def fact(value, confidence="high"):
    return {"value": value, "source": "mailto_link", "confidence": confidence}


def test_site_facts_fallback_prefers_high_confidence_and_site_domain(env):
    engine, client, _ = env
    business_id = add_business(engine, "Siteli", website="https://www.berber.example/")
    add_audit(engine, business_id,
              emails=[fact("ucuncu@baska.example"), fact("zayif@berber.example", "medium"), fact("info@berber.example")],
              phones=[fact("0212 123 45 67"), fact("0532 111 22 33", "medium"), fact("0533 222 33 44")])
    assert draft_via_tool(engine, business_id)[0] is None
    draft = only_draft(engine, business_id=business_id, channel="email")
    assert draft.recipient == "info@berber.example" and draft.recipient_source == "site"
    assert draft_via_tool(engine, business_id, channel="whatsapp")[0] is None
    wa = only_draft(engine, business_id=business_id, channel="whatsapp")
    assert wa.recipient == "+905332223344" and wa.recipient_source == "site"
    shown = client.get("/api/outreach").json()["items"]
    assert {item["recipient_source"] for item in shown} == {"site"}
    weak = add_business(engine, "Zayıf")
    add_audit(engine, weak, emails=[fact("zayif@ornek.example", "medium"), "duz@ornek.example"])
    assert draft_via_tool(engine, weak)[0] == "no_contact"  # yalnız güveni yüksek olgular
    recorded = add_business(engine, "Kayıtlı", email="kayit@ornek.example")
    add_audit(engine, recorded, emails=[fact("site@ornek.example")])
    draft_via_tool(engine, recorded)
    assert only_draft(engine, business_id=recorded).recipient_source == "kayıt"


def test_resolve_unknown_and_failed(env, smtp, configured):
    engine, client, other = env
    smtp.fail_send = TimeoutError("zaman aşımı")
    sent_id, business_id = approved_email(engine, client)
    assert client.post(f"/api/outreach/{sent_id}/send").json()["status"] == "unknown"
    assert draft_via_tool(engine, business_id)[0] == "duplicate"  # unknown açık sayılır; çözülünce engel kalkar
    assert other.post(f"/api/outreach/{sent_id}/resolve", json={"outcome": "sent"}).status_code == 404
    assert client.post(f"/api/outreach/{sent_id}/resolve", json={"outcome": "retry"}).status_code == 409
    resolved = client.post(f"/api/outreach/{sent_id}/resolve", json={"outcome": "sent"}).json()
    assert resolved["status"] == "sent" and resolved["sent_at"] and resolved["error_code"] is None
    assert client.post(f"/api/outreach/{sent_id}/resolve", json={"outcome": "sent"}).status_code == 409
    assert draft_via_tool(engine, business_id)[0] is None
    unsent_id, _ = approved_email(engine, client, name="Gönderilmemiş")
    assert client.post(f"/api/outreach/{unsent_id}/send").json()["status"] == "unknown"
    assert client.post(f"/api/outreach/{unsent_id}/resolve", json={"outcome": "not_sent"}).json()["status"] == "rejected"
    smtp.fail_send, smtp.fail_login = None, smtplib.SMTPAuthenticationError(535, b"x")
    retry_id, _ = approved_email(engine, client, name="Tekrar")
    assert client.post(f"/api/outreach/{retry_id}/send").json()["error_code"] == "smtp_auth"
    smtp.fail_login = None
    assert client.post(f"/api/outreach/{retry_id}/resolve", json={"outcome": "sent"}).status_code == 409
    assert client.post(f"/api/outreach/{retry_id}/resolve", json={"outcome": "retry"}).json()["status"] == "approved"
    assert client.post(f"/api/outreach/{retry_id}/send").json()["status"] == "sent"
    smtp.fail_send = smtplib.SMTPRecipientsRefused({"x@y.com": (550, b"no")})
    refused_id, _ = approved_email(engine, client, name="Reddedilen")
    assert client.post(f"/api/outreach/{refused_id}/send").json()["error_code"] == "smtp_refused"
    assert client.post(f"/api/outreach/{refused_id}/resolve", json={"outcome": "retry"}).status_code == 409
    assert client.post(f"/api/outreach/{refused_id}/resolve", json={"outcome": "not_sent"}).json()["status"] == "rejected"
    assert client.post(f"/api/outreach/{refused_id}/resolve", json={"outcome": "bogus"}).status_code == 422


def test_state_changing_endpoints_require_json_and_same_site(env, smtp, configured):
    engine, client, _ = env
    draft_id, _ = approved_email(engine, client)
    for action in ("send", "reject", "mark-sent", "approve", "resolve"):
        plain = client.post(f"/api/outreach/{draft_id}/{action}", headers={"Content-Type": "text/plain"}, content="{}")
        assert plain.status_code == 415, action
        cross = client.post(f"/api/outreach/{draft_id}/{action}", headers={"Sec-Fetch-Site": "cross-site"}, json={})
        assert cross.status_code == 403, action
    assert client.patch(f"/api/outreach/{draft_id}", headers={"Sec-Fetch-Site": "cross-site"}, json={"body": "x"}).status_code == 403
    assert smtp.created == 0 and only_draft(engine, id=draft_id).status == "approved"
    ok = client.post(f"/api/outreach/{draft_id}/send", headers={"Sec-Fetch-Site": "same-origin"})
    assert ok.json()["status"] == "sent"


def test_sent_body_is_stored_signed(env, smtp, configured, monkeypatch):
    engine, client, _ = env
    business_id = add_business(engine, email="a@ornek.example")
    monkeypatch.delenv("OUTREACH_SENDER_NAME")
    draft_via_tool(engine, business_id)  # imza yer tutucuyla
    draft = only_draft(engine, business_id=business_id)
    client.post(f"/api/outreach/{draft.id}/approve").raise_for_status()
    assert SENDER_PLACEHOLDER in only_draft(engine, id=draft.id).body
    monkeypatch.setenv("OUTREACH_SENDER_NAME", "Yunus Sevinç")
    assert client.post(f"/api/outreach/{draft.id}/send").json()["status"] == "sent"
    stored = only_draft(engine, id=draft.id).body
    assert SENDER_PLACEHOLDER not in stored and "Yunus Sevinç" in stored and stored == smtp.sent[0].get_content().rstrip("\n")


def test_compose_body_never_truncates_opt_out(monkeypatch):
    monkeypatch.setenv("OUTREACH_SENDER_NAME", "A" * 500)
    monkeypatch.setenv("OUTREACH_COMPANY", "B" * 500)
    text = outreach.compose_body("x" * 9000)
    assert len(text) <= outreach.MAX_STORED_BODY and text.endswith(OPT_OUT_LINE)
    assert "A" * 100 in text and "A" * 400 not in text  # imza 300 karakterle sınırlı


def test_daily_window_uses_istanbul_day():
    start = outreach.start_of_day()
    assert start.utcoffset() == timedelta(hours=3) and (start.hour, start.minute) == (0, 0)


def test_site_outreach_fills_recipient_and_business(env):
    from backend import site_service
    from backend.models import SiteRedesign
    engine, client, _ = env
    business_id = add_business(engine, "Siteden", email="siteden@ornek.example", phone="0532 123 45 67")
    with Session(engine) as db, db.begin():
        audit = SiteAudit(company_id=company_id(engine), business_id=business_id, url="https://x.example/", status="fetched",
                          score=50, findings={"items": []}, facts={})
        db.add(audit)
        db.flush()
        redesign = SiteRedesign(company_id=audit.company_id, audit_id=audit.id, business_id=business_id, template="t",
                                html="<p>x</p>", report_html="<p>r</p>", status="approved")
        db.add(redesign)
        db.flush()
        draft = site_service.create_outreach(db, redesign, "whatsapp", True)
        assert (draft.business_id, draft.recipient, draft.recipient_source, draft.created_by) == (
            business_id, "+905321234567", "kayıt", "patron")
    items = client.get("/api/outreach").json()["items"]
    assert items[0]["legacy_no_recipient"] is False and items[0]["business_name"] == "Siteden"
