"""Faz 11 API, araç ve uçtan uca testleri. Gerçek ağ yoktur: çekici sahte çözümleyici ve MockTransport ile çalışır."""

import io
import json
import zipfile

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend import site_service, site_texts, tools
from backend.agents import HUMAN_ONLY, PermissionDenied, effective_tools, require_human
from backend.api import create_app
from backend.demo import demo_csp
from backend.models import AgentProfile, Company, Employee, Lead, OutreachDraft, SiteAudit, SiteRedesign, ToolCall, User
from backend.security import hash_password
from backend.seed import seed
from backend.site_fetch import Politeness, SiteFetcher
from test_tools import ask, calls_of, one_call, start
from test_workforce import KEY
from site_fixtures import GOOD, POOR

DEMO_CSP = "sandbox; default-src 'none'; style-src 'unsafe-inline'"
PUBLIC_IP = "93.184.216.34"


class Web:
    """Sahte internet: ad → (IP, sayfa). İstekler kaydedilir."""

    def __init__(self):
        self.sites = {"kotusite.example": POOR, "iyisite.example": GOOD}
        self.addresses = {"kotusite.example": PUBLIC_IP, "iyisite.example": PUBLIC_IP, "ic.example": "10.0.0.7"}
        self.robots: dict[str, str] = {}
        self.requests: list[httpx.Request] = []

    def handler(self, request):
        self.requests.append(request)
        host = request.headers["host"]
        if request.url.path == "/robots.txt":
            return httpx.Response(200, text=self.robots[host]) if host in self.robots else httpx.Response(404)
        return httpx.Response(200, content=self.sites[host].encode(), headers={"content-type": "text/html; charset=utf-8"})

    def factory(self):
        return SiteFetcher(resolver=lambda host, port: [self.addresses[host]], transport=httpx.MockTransport(self.handler),
                           politeness=Politeness())

    def page_requests(self):
        return [r for r in self.requests if r.url.path != "/robots.txt"]


@pytest.fixture
def web(monkeypatch):
    fake = Web()
    monkeypatch.setattr(site_service, "FETCHER_FACTORY", fake.factory)
    return fake


@pytest.fixture
def env(database, web):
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
        yield engine, client, other
    engine.dispose()


def add_business(client, name="Kötü Berber", website="https://kotusite.example/", **extra):
    body = {"name": name, "category": "Berber", "city": "Mersin", **extra}
    if website:
        body["website"] = website
    client.post("/api/businesses", json=body).raise_for_status()
    return next(row["id"] for row in client.get("/api/businesses").json() if row["name"] == name)


def approve(client, redesign_id):
    client.patch(f"/api/site-redesigns/{redesign_id}/decision", json={"status": "approved"}).raise_for_status()


def pipeline(client, approved=False, **business):
    business_id = add_business(client, **business)
    audit = client.post(f"/api/businesses/{business_id}/site-audit").raise_for_status().json()
    redesign = client.post(f"/api/site-audits/{audit['id']}/redesign").raise_for_status().json()
    if approved:
        approve(client, redesign["id"])
    return business_id, audit, redesign


def test_endpoints_require_session(env):
    _, client, _ = env
    anonymous = TestClient(client.app, base_url="https://testserver")
    for method, path in [("post", "/api/businesses/1/site-audit"), ("get", "/api/site-audits"), ("get", "/api/site-audits/1"),
                         ("post", "/api/site-audits/1/redesign"), ("get", "/api/site-redesigns/1"),
                         ("get", "/api/site-redesigns/1/preview"), ("get", "/api/site-redesigns/1/report"),
                         ("get", "/api/site-redesigns/1/export.zip"), ("patch", "/api/site-redesigns/1/decision"),
                         ("post", "/api/site-redesigns/1/outreach-draft"), ("get", "/api/outreach-drafts"),
                         ("get", "/api/outreach-drafts/1"), ("patch", "/api/outreach-drafts/1/decision")]:
        assert getattr(anonymous, method)(path).status_code == 401, (method, path)


def test_audit_requires_a_website_url(env, web):
    _, client, _ = env
    business_id = add_business(client, "Sitesiz Kafe", website=None)
    assert client.post(f"/api/businesses/{business_id}/site-audit").status_code == 422
    assert client.post("/api/businesses/99999/site-audit").status_code == 404
    assert web.requests == []


def test_end_to_end_audit_redesign_report_outreach_manual_send(env, web):
    engine, client, _ = env
    business_id = add_business(client)
    response = client.post(f"/api/businesses/{business_id}/site-audit")
    assert response.status_code == 201
    audit = response.json()
    assert audit["status"] == "fetched" and audit["score"] == 19 and audit["reused"] is False and audit["source"] == "FETCH"
    assert audit["final_url"] == "https://kotusite.example/" and audit["page_bytes"] == len(POOR.encode())
    assert {item["id"] for item in audit["findings"]["items"]} >= {"viewport_missing", "contact_missing", "lang_missing"}
    assert audit["facts"]["phones"] == [] and audit["facts"]["business_names"][0]["source"] == "listing"
    assert [r.url.path for r in web.requests] == ["/robots.txt", "/"] and web.requests[1].url.host == PUBLIC_IP

    # 10 dakikadan yeni denetim yeniden kullanılır; ağa yeniden çıkılmaz.
    again = client.post(f"/api/businesses/{business_id}/site-audit")
    assert again.status_code == 200 and again.json()["id"] == audit["id"] and again.json()["reused"] is True
    assert len(web.requests) == 2
    assert [row["id"] for row in client.get(f"/api/site-audits?business_id={business_id}").json()] == [audit["id"]]
    assert "findings" not in client.get("/api/site-audits").json()[0]
    assert client.get(f"/api/site-audits/{audit['id']}").json()["facts"] == audit["facts"]

    redesign = client.post(f"/api/site-audits/{audit['id']}/redesign")
    assert redesign.status_code == 201
    redesign = redesign.json()
    assert redesign["status"] == "awaiting_approval" and redesign["template"] == "barber" and redesign["score_before"] == 19
    assert redesign["outcome"]["score_after"] > redesign["outcome"]["score_before"]
    rid = redesign["id"]

    preview = client.get(f"/api/site-redesigns/{rid}/preview")
    demo = client.get(f"/api/businesses/{business_id}/demo", params={"template": "barber"})
    assert preview.status_code == 200 and preview.headers["content-type"].startswith("text/html")
    assert preview.headers["content-security-policy"] == DEMO_CSP
    assert demo.headers["content-security-policy"] == demo_csp()
    assert 'allow-same-origin' not in demo.headers["content-security-policy"]
    assert preview.headers["cache-control"] == "private, no-store"
    assert "Kötü Berber" in preview.text and "[Bilgi eksik: telefon]" in preview.text and "<script>" not in preview.text.replace(
        '<script type="application/ld+json">', "")
    report = client.get(f"/api/site-redesigns/{rid}/report")
    assert report.headers["content-security-policy"] == DEMO_CSP
    assert "Web sitesi denetim ve yenileme raporu" in report.text and "viewport" in report.text.lower()
    assert "Yönetici özeti [MOCK]" in report.text
    archive = client.get(f"/api/site-redesigns/{rid}/export.zip")
    assert archive.headers["content-type"] == "application/zip"
    with zipfile.ZipFile(io.BytesIO(archive.content)) as files:
        assert sorted(files.namelist()) == ["bulgular.json", "index.html", "rapor.html"]
        assert files.read("index.html") == preview.content and files.read("rapor.html") == report.content
        exported = json.loads(files.read("bulgular.json"))
        assert exported["score"] == 19 and exported["redesign"]["id"] == rid

    # İletişim izni onaylanmadan taslak oluşmaz.
    path = f"/api/site-redesigns/{rid}/outreach-draft"
    assert client.post(path, json={"channel": "email", "consent_confirmed": True}).status_code == 409  # redesign henüz onaysız
    decided = client.patch(f"/api/site-redesigns/{rid}/decision", json={"status": "approved", "note": "Uygun"})
    assert decided.json()["status"] == "approved" and decided.json()["decision_note"] == "Uygun"
    assert client.post(path, json={"channel": "email"}).status_code == 409
    assert client.post(path, json={"channel": "sms", "consent_confirmed": True}).status_code == 422
    assert client.post(path, json={"channel": "email", "consent_confirmed": "yes"}).status_code == 422
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(OutreachDraft)) == 0
    draft = client.post(path, json={"channel": "email", "consent_confirmed": True})
    assert draft.status_code == 201
    draft = draft.json()
    assert draft["status"] == "awaiting_approval" and draft["source"] == "MOCK" and draft["consent_confirmed"] is True
    assert "İSTEMİYORUM" in draft["body"] and draft["opt_out_line"] in draft["body"]
    assert "[Gönderen:" in draft["body"] and len(draft["subject"]) <= 200
    assert "ücret" not in draft["body"].lower() and "indirim" not in draft["body"].lower()
    assert "patron onayıyla" in draft["sending"]
    did = draft["id"]
    # Gönderildi işareti onaydan önce verilemez.
    assert client.patch(f"/api/outreach-drafts/{did}/decision", json={"status": "sent_manual"}).status_code == 409
    approved = client.patch(f"/api/outreach-drafts/{did}/decision", json={"status": "approved"})
    assert approved.status_code == 200 and approved.json()["status"] == "approved" and approved.json()["decided_at"]
    assert client.patch(f"/api/outreach-drafts/{did}/decision", json={"status": "approved"}).status_code == 409
    sent = client.patch(f"/api/outreach-drafts/{did}/decision", json={"status": "sent_manual"})
    assert sent.json()["status"] == "sent_manual" and sent.json()["sent_manual_at"]
    assert client.patch(f"/api/outreach-drafts/{did}/decision", json={"status": "rejected"}).status_code == 409
    assert client.get(f"/api/outreach-drafts/{did}").json()["status"] == "sent_manual"
    assert [row["id"] for row in client.get(f"/api/outreach-drafts?redesign_id={rid}").json()] == [did]
    assert client.patch(f"/api/site-redesigns/{rid}/decision", json={"status": "rejected"}).status_code == 409
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Lead)) == 1  # aday izlenebilsin diye oluşturuldu
    assert len(web.requests) == 2  # tüm hat boyunca tek denetim çekimi


def test_good_site_audit_and_template_from_listing_category(env):
    _, client, _ = env
    _, audit, redesign = pipeline(client, name="İyi Berber", website="https://iyisite.example/")
    assert audit["score"] == 100 and redesign["outcome"]["fixed"] == []
    assert redesign["template"] == "barber"


def test_tenant_isolation_and_cross_tenant_404(env):
    _, client, other = env
    business_id, audit, redesign = pipeline(client, approved=True)
    draft = client.post(f"/api/site-redesigns/{redesign['id']}/outreach-draft",
                        json={"channel": "whatsapp", "consent_confirmed": True}).json()
    rid, did = redesign["id"], draft["id"]
    assert other.post(f"/api/businesses/{business_id}/site-audit").status_code == 404
    assert other.get("/api/site-audits").json() == [] and other.get(f"/api/site-audits?business_id={business_id}").json() == []
    assert other.get(f"/api/site-audits/{audit['id']}").status_code == 404
    assert other.post(f"/api/site-audits/{audit['id']}/redesign").status_code == 404
    for suffix in ("", "/preview", "/report", "/export.zip"):
        assert other.get(f"/api/site-redesigns/{rid}{suffix}").status_code == 404, suffix
    assert other.patch(f"/api/site-redesigns/{rid}/decision", json={"status": "approved"}).status_code == 404
    assert other.post(f"/api/site-redesigns/{rid}/outreach-draft", json={"channel": "email", "consent_confirmed": True}).status_code == 404
    assert other.get("/api/outreach-drafts").json() == [] and other.get(f"/api/outreach-drafts/{did}").status_code == 404
    assert other.patch(f"/api/outreach-drafts/{did}/decision", json={"status": "approved"}).status_code == 404
    assert client.get(f"/api/outreach-drafts/{did}").json()["status"] == "awaiting_approval"


def test_opted_out_lead_blocks_outreach_and_closes_open_drafts(env):
    engine, client, _ = env
    business_id, _, redesign = pipeline(client, approved=True)
    path = f"/api/site-redesigns/{redesign['id']}/outreach-draft"
    first = client.post(path, json={"channel": "email", "consent_confirmed": True}).json()
    approved = client.post(path, json={"channel": "whatsapp", "consent_confirmed": True}).json()
    client.patch(f"/api/outreach-drafts/{approved['id']}/decision", json={"status": "approved"}).raise_for_status()
    lead_id = client.post(f"/api/leads/{business_id}").json()["id"]
    assert lead_id == first["lead_id"]  # aynı aday kaydı
    client.post(f"/api/leads/{lead_id}/opt-out").raise_for_status()
    # Çıkış talebi bekleyen ve onaylı taslakları kapatır; yenisi ve gönderildi işareti engellenir.
    assert client.get(f"/api/outreach-drafts/{first['id']}").json()["status"] == "rejected"
    assert client.get(f"/api/outreach-drafts/{approved['id']}").json()["status"] == "rejected"
    assert client.post(path, json={"channel": "email", "consent_confirmed": True}).status_code == 409
    assert client.patch(f"/api/outreach-drafts/{approved['id']}/decision", json={"status": "sent_manual"}).status_code == 409
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(OutreachDraft)) == 2


def test_opt_out_between_creation_and_approval_blocks_approval(env):
    engine, client, _ = env
    business_id, _, redesign = pipeline(client, approved=True)
    draft = client.post(f"/api/site-redesigns/{redesign['id']}/outreach-draft",
                        json={"channel": "email", "consent_confirmed": True}).json()
    with Session(engine) as db, db.begin():  # çıkış, taslak durumuna dokunmadan kaydedilmiş olsun (yarış)
        db.get_one(Lead, draft["lead_id"]).status = "opted_out"
    assert client.patch(f"/api/outreach-drafts/{draft['id']}/decision", json={"status": "approved"}).status_code == 409
    assert client.patch(f"/api/outreach-drafts/{draft['id']}/decision", json={"status": "rejected"}).status_code == 200


def test_rejected_redesign_cannot_get_outreach(env):
    _, client, _ = env
    _, _, redesign = pipeline(client)
    client.patch(f"/api/site-redesigns/{redesign['id']}/decision", json={"status": "rejected"}).raise_for_status()
    response = client.post(f"/api/site-redesigns/{redesign['id']}/outreach-draft", json={"channel": "email", "consent_confirmed": True})
    assert response.status_code == 409


def test_agents_can_never_decide(env):
    engine, client, _ = env
    for action in ("outreach:decide", "redesigns:decide"):
        assert action in HUMAN_ONLY
        with pytest.raises(PermissionDenied):
            require_human("agent", action)
        require_human("patron", action)
    client.get("/api/workforce/agents").raise_for_status()
    with Session(engine) as db, db.begin():  # profile elle verilse bile etkin araçlara girmez
        for profile in db.scalars(select(AgentProfile)):
            profile.tools = [*profile.tools, "outreach:decide", "redesigns:decide"]
    with Session(engine) as db:
        for profile in db.scalars(select(AgentProfile)):
            assert not {"outreach:decide", "redesigns:decide"} & set(effective_tools(db, profile))
    assert not [tool for tool in tools.REGISTRY if "decide" in tool or tool.startswith(("outreach", "email.", "whatsapp."))
                and tools.REGISTRY[tool].executes]


def test_unfetchable_audits_are_recorded_and_block_redesign(env, web):
    engine, client, _ = env
    web.robots["kotusite.example"] = "User-agent: *\nDisallow: /\n"
    business_id = add_business(client)
    audit = client.post(f"/api/businesses/{business_id}/site-audit").json()
    assert audit["status"] == "robots_blocked" and audit["error_code"] == "robots_disallow" and audit["score"] is None
    assert "robots.txt" in audit["error_message"] and audit["findings"] == {} and audit["facts"] == {}
    assert [r.url.path for r in web.requests] == ["/robots.txt"]
    assert client.post(f"/api/site-audits/{audit['id']}/redesign").status_code == 409

    ssrf = add_business(client, "SSRF Dükkanı", website="http://127.0.0.1:8080/admin")
    blocked = client.post(f"/api/businesses/{ssrf}/site-audit").json()
    assert blocked["status"] == "blocked_url" and blocked["error_code"] == "invalid_url"
    inner = add_business(client, "İç Ağ Dükkanı", website="https://ic.example/")
    blocked = client.post(f"/api/businesses/{inner}/site-audit").json()
    assert blocked["status"] == "blocked_url" and blocked["error_code"] == "private_address"
    assert all(r.headers["host"] == "kotusite.example" for r in web.requests)  # iç ağa hiç istek gitmedi
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(SiteRedesign)) == 0


def test_migration_models_match(database):
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext

    from backend.models import Base

    engine = create_engine(database)
    with engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), Base.metadata)
    engine.dispose()
    assert [item for item in diff if "site_audits" in str(item) or "site_redesigns" in str(item)
            or "outreach_drafts" in str(item)] == []


# --- ajan araçları -------------------------------------------------------------------------------

def test_audit_tool_runs_fetch_counts_toward_limit_and_reuses(env, web):
    engine, client, _ = env
    business_id = add_business(client)
    goal = start(client, engine, ask(("web.audit_site", {"business_id": business_id})))
    row = one_call(engine, goal)
    assert row.status == "done" and row.source == "FETCH" and row.tool == "web.audit_site"
    summary = json.loads(row.result_summary)
    assert summary["puan_100_yuksek_iyi"] == 19 and summary["kayitlar"][0]["id"] == "viewport_missing"
    assert "Yalnız statik HTML" in summary["sinirlama"] and "Firecrawl" not in row.result_summary
    assert [r.url.path for r in web.requests] == ["/robots.txt", "/"]
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(SiteAudit)) == 1
    second = start(client, engine, ask(("web.audit_site", {"business_id": business_id})))
    assert one_call(engine, second).status == "done" and len(web.requests) == 2  # 10 dk içinde yeniden kullanıldı
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(SiteAudit)) == 1


def test_audit_tool_respects_goal_tool_limit(env):
    engine, client, _ = env
    business_id = add_business(client)
    provider = ask(*[("web.audit_site", {"business_id": business_id})] * 3)
    goal = start(client, engine, provider, max_tool_calls=1)
    statuses = [status for _, status, _ in calls_of(engine, goal)]
    assert statuses.count("done") == 1 and "denied" in statuses


def test_no_url_audit_request_is_denied_without_consuming_tool_limit(env):
    engine, client, _ = env
    no_url = add_business(client, "Sitesiz Salon", website=None)
    with_url = add_business(client)
    provider = ask(("web.audit_site", {"business_id": no_url}), ("web.audit_site", {"business_id": with_url}))
    goal = start(client, engine, provider, max_tool_calls=1)
    rows = calls_of(engine, goal)
    assert ("web.audit_site", "denied", "no_url") in rows and ("web.audit_site", "done", None) in rows
    with Session(engine) as db:
        denied = db.scalar(select(ToolCall).where(ToolCall.goal_id == goal, ToolCall.status == "denied"))
        assert denied.task_id is None and "web adresi yok" in denied.result_summary


def test_audit_tool_scope_and_failures(env):
    engine, client, other = env
    foreign = add_business(other, "Başkasının İşletmesi")
    assert calls_of(engine, start(client, engine, ask(("web.audit_site", {"business_id": foreign})))) == [
        ("web.audit_site", "denied", "not_found")]  # ön kontrol: iş kuyruğa girmez
    no_url = add_business(client, "Sitesiz Salon", website=None)
    assert calls_of(engine, start(client, engine, ask(("web.audit_site", {"business_id": no_url})))) == [
        ("web.audit_site", "denied", "no_url")]
    assert calls_of(engine, start(client, engine, ask(("web.audit_site", {"business_id": "x"})))) == [
        ("web.audit_site", "denied", "invalid_arguments")]
    inner = add_business(client, "İç Ağ Salonu", website="https://ic.example/")
    goal = start(client, engine, ask(("web.audit_site", {"business_id": inner})))
    assert calls_of(engine, goal) == [("web.audit_site", "failed", "private_address")]
    assert "genel olmayan" in one_call(engine, goal).result_summary


def test_redesign_tool_is_limited_to_software_roles(env):
    engine, client, _ = env
    business_id = add_business(client)
    audit_id = client.post(f"/api/businesses/{business_id}/site-audit").json()["id"]
    # Satış (Arda) yalnız denetleyebilir; yenileme üretemez.
    sales = start(client, engine, ask(("site.generate_redesign", {"audit_id": audit_id})))
    assert calls_of(engine, sales) == [("site.generate_redesign", "denied", "not_permitted")]
    tech = start(client, engine, ask(("site.generate_redesign", {"audit_id": audit_id})), instruction="Web sitesi yazılım analizi yap")
    assert ("site.generate_redesign", "done", None) in calls_of(engine, tech)
    with Session(engine) as db:
        row = db.scalar(select(SiteRedesign))
        assert row is not None and row.status == "draft" and row.audit_id == audit_id
        assert db.scalar(select(func.count()).select_from(OutreachDraft)) == 0
    # Patron taslağı onaylayabilir; ajan taslağı da API'den görünür.
    assert client.get(f"/api/site-redesigns/{row.id}").json()["status"] == "draft"
    assert client.patch(f"/api/site-redesigns/{row.id}/decision", json={"status": "approved"}).json()["status"] == "approved"
    client.get("/api/workforce/agents").raise_for_status()
    with Session(engine) as db:
        for name in ("Arda", "Mert", "Ada", "Emre", "Selin"):
            employee = db.scalar(select(Employee).where(Employee.name == name))
            tools_of = effective_tools(db, db.get_one(AgentProfile, employee.id))
            assert ("web.audit_site" in tools_of) == (name in ("Arda", "Mert", "Ada", "Emre"))
            assert ("site.generate_redesign" in tools_of) == (name in ("Mert", "Ada", "Emre"))


def test_registry_describes_the_audit_tool_honestly(env):
    _, client, _ = env
    rows = {row["id"]: row for row in client.get("/api/workforce/tools").json()}
    assert rows["web.audit_site"]["access"] == "read" and rows["web.audit_site"]["executes"] is True
    assert rows["web.audit_site"]["integration"]["status"] == "internal_fetcher" and "Firecrawl değil" in rows["web.audit_site"]["title"]
    assert rows["site.generate_redesign"]["access"] == "write" and rows["site.generate_redesign"]["requires_approval"]


def test_model_text_reaches_report_and_drafts_but_never_the_generated_site(env, monkeypatch):
    _, client, _ = env
    marker = "MODELMETNI-BENZERSIZ"
    def provider(system, user):
        if system == site_texts.SUMMARY_SYSTEM:
            return json.dumps({"summary": f"{marker} ozet", "risks": []}), "evren"
        return json.dumps({"subject": f"{marker} konu", "body": f"{marker} govde"}), "evren"

    monkeypatch.setattr(site_service, "TEXT_PROVIDER", provider)
    _, _, redesign = pipeline(client, approved=True)
    rid = redesign["id"]
    assert marker not in client.get(f"/api/site-redesigns/{rid}/preview").text
    report = client.get(f"/api/site-redesigns/{rid}/report").text
    assert "Yönetici özeti [EVREN]" in report and f"{marker} ozet" in report
    draft = client.post(f"/api/site-redesigns/{rid}/outreach-draft", json={"channel": "email", "consent_confirmed": True}).json()
    assert draft["source"] == "EVREN" and marker in draft["body"] and "İSTEMİYORUM" in draft["body"]
    with zipfile.ZipFile(io.BytesIO(client.get(f"/api/site-redesigns/{rid}/export.zip").content)) as files:
        assert marker.encode() not in files.read("index.html")


def test_failed_audits_are_not_reused_and_network_runs_outside_the_transaction(env, web, monkeypatch):
    engine, client, _ = env
    business_id = add_business(client)
    calls = {"count": 0}
    original = web.handler

    def flaky(request):
        if request.url.path != "/robots.txt":
            calls["count"] += 1
            if calls["count"] == 1:
                return httpx.Response(503)
        return original(request)

    monkeypatch.setattr(web, "handler", flaky)
    first = client.post(f"/api/businesses/{business_id}/site-audit").json()
    assert first["status"] == "failed" and first["error_code"] == "http_error"
    second = client.post(f"/api/businesses/{business_id}/site-audit")
    assert second.status_code == 201 and second.json()["status"] == "fetched" and second.json()["id"] != first["id"]

    # Ağ çağrısı sırasında bu işletme için danışma kilidi/açık işlem tutulmaz.
    other_business = add_business(client, "Kilit Berber", website="https://iyisite.example/")
    observed = []
    real_fetch = SiteFetcher.fetch

    def probing(self, url):
        with Session(engine) as probe:
            probe.execute(site_service.text("SELECT pg_advisory_xact_lock(:ns, :id)"),
                          {"ns": site_service.ADVISORY_NS, "id": other_business})  # kilitliyse burada takılırdı
            observed.append(probe.execute(site_service.text(
                "SELECT count(*) FROM pg_stat_activity WHERE state = 'idle in transaction' AND datname = current_database()")).scalar())
        return real_fetch(self, url)

    monkeypatch.setattr(SiteFetcher, "fetch", probing)
    assert client.post(f"/api/businesses/{other_business}/site-audit").status_code == 201
    assert observed == [0]


def test_concurrent_lead_insert_is_handled(env, monkeypatch):
    engine, client, _ = env
    _, _, redesign = pipeline(client, approved=True)
    real_scalar = Session.scalar
    state = {"hidden": True}

    def hide_lead_once(self, statement, *args, **kwargs):
        if state["hidden"] and "FROM leads" in str(statement) and "business_id" in str(statement):
            state["hidden"] = False
            with Session(engine) as db, db.begin():  # başka bir istek aday kaydını araya sokar
                from backend.models import Business
                db.add(Lead(business_id=db.scalar(select(Business.id).limit(1))))
            return None
        return real_scalar(self, statement, *args, **kwargs)

    monkeypatch.setattr(Session, "scalar", hide_lead_once)
    response = client.post(f"/api/site-redesigns/{redesign['id']}/outreach-draft", json={"channel": "email", "consent_confirmed": True})
    assert response.status_code == 201
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Lead)) == 1


def test_outreach_requires_approved_redesign(env):
    _, client, _ = env
    _, _, redesign = pipeline(client)
    path = f"/api/site-redesigns/{redesign['id']}/outreach-draft"
    assert client.post(path, json={"channel": "email", "consent_confirmed": True}).status_code == 409
    approve(client, redesign["id"])
    assert client.post(path, json={"channel": "email", "consent_confirmed": True}).status_code == 201
