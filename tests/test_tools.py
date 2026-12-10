"""Yetki kontrollü araç yürütme testleri (Faz 9). Gerçek ağ çağrısı yoktur: tüm HTTP httpx.MockTransport ile yapılır."""

import json
import logging
import re

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend import department_data, tools
from backend.agent_provider import AgentResult, ToolRequest
from backend.agents import HUMAN_ONLY, PermissionDenied, effective_tools, require_human
from backend.api import create_app
from backend.llm_gateway import MAX_USER_BYTES, AgentOutput, build_prompt
from backend.agent_provider import AgentRequest
from backend.models import (
    AgentMemory, AgentMessage, AgentProfile, Business, Company, Employee, GoalRun, IntegrationUsage, Lead, Opportunity,
    Proposal, Task, ToolCall, User, WorkItem,
)
from backend.security import hash_password
from backend.seed import seed
from test_workforce import KEY, drain

SERP_KEY = "serp-test-secret-key-0001"
FIRE_KEY = "fire-test-secret-key-0002"
RESEARCH = "Müşteri araştırması yap"


@pytest.fixture
def env(database, monkeypatch):
    for name in ("SERPAPI_ENABLED", "SERPAPI_API_KEY", "SERPAPI_API_KEYS", "SERPAPI_DAILY_LIMIT",
                 "FACTORY_B2B_SPRINT_ENABLED", "FIRECRAWL_ENABLED", "FIRECRAWL_API_KEY", "FIRECRAWL_DAILY_LIMIT"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(lambda request: httpx.Response(500)))
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    app = create_app(database, KEY)
    with TestClient(app, base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        yield engine, client
    engine.dispose()


class ToolProvider:
    """İlk çalıştırmada script'in döndürdüğü araçları ister; araç sonucu girdisi gelince tekrar istemez."""
    name = "scripted"
    model = "scripted-test"
    reserve_tokens = 0

    def __init__(self, script, repeat=False):
        self.script = script
        self.repeat = repeat
        self.calls: list[AgentRequest] = []

    def run(self, request):
        self.calls.append(request)
        has_result = any(item.startswith("[ARAÇ") for item in request.inputs)
        asked = () if has_result and not self.repeat else tuple(self.script(request))
        return AgentResult("ok", f"[TEST] {request.employee_name} girdi={len(request.inputs)}", "TEST", 0, (), asked)


def ask(*requests):
    return ToolProvider(lambda request: [ToolRequest(tool, args) for tool, args in requests])


def start(client, engine, provider, instruction=RESEARCH, **extra):
    goal = client.post("/api/workforce/goals", json={"instruction": instruction, **extra}).json()["id"]
    drain(engine, provider)
    return goal


NOT_CONTEXT = department_data.NOT_CONTEXT  # dahili veri bağlamı satırları (done/SYSTEM) araç testlerine dahil değildir


def calls_of(engine, goal=None):
    with Session(engine) as db:
        query = select(ToolCall).where(NOT_CONTEXT).order_by(ToolCall.id)
        if goal is not None:
            query = query.where(ToolCall.goal_id == goal)
        return [(row.tool, row.status, row.error_code) for row in db.scalars(query)]


def one_call(engine, goal):
    with Session(engine) as db:
        rows = list(db.scalars(select(ToolCall).where(ToolCall.goal_id == goal, NOT_CONTEXT).order_by(ToolCall.id)))
        assert len(rows) == 1, [(row.tool, row.status) for row in rows]
        db.expunge_all()
        return rows[0]


def serp_env(monkeypatch, limit=5):
    monkeypatch.setenv("SERPAPI_ENABLED", "1")
    monkeypatch.setenv("SERPAPI_API_KEY", SERP_KEY)
    monkeypatch.setenv("SERPAPI_DAILY_LIMIT", str(limit))


def fire_env(monkeypatch, limit=5):
    monkeypatch.setenv("FIRECRAWL_ENABLED", "1")
    monkeypatch.setenv("FIRECRAWL_API_KEY", FIRE_KEY)
    monkeypatch.setenv("FIRECRAWL_DAILY_LIMIT", str(limit))


def dump_text(engine):
    """Anahtarın bulunmaması gereken tüm saklanan metinler."""
    with Session(engine) as db:
        parts = [json.dumps([row.arguments, row.result_summary, row.error_code], ensure_ascii=False)
                 for row in db.scalars(select(ToolCall))]
        parts += [row.body for row in db.scalars(select(AgentMessage))]
        parts += [json.dumps(row.data, ensure_ascii=False) for row in db.scalars(select(Business))]
        parts += [f"{row.output} {row.review_note}" for row in db.scalars(select(WorkItem))]
        parts += [row.content for row in db.scalars(select(AgentMemory))]
        parts += [f"{row.result}" for row in db.scalars(select(Task))]
    return "\n".join(parts)


# --- kayıt ve yetkiler ---------------------------------------------------------------------

def test_registry_classifies_tools_and_requires_approval(env):
    _, client = env
    rows = {row["id"]: row for row in client.get("/api/workforce/tools").json()}
    assert {"crm.read_leads", "discovery.read_businesses", "opportunities.read", "finance.read_summary", "memory.read",
            "web.search", "web.fetch", "crm.draft_proposal", "reports.write", "discovery.save_results", "email.send",
            "whatsapp.send", "crm.contact_customer", "ads.publish", "purchase.create", "application.submit",
            "github.write", "n8n.trigger", "playwright.read", "github.read"} <= set(rows)
    for row in rows.values():
        assert row["access"] in ("read", "write", "external")
        if row["access"] == "external":
            assert row["requires_approval"] and not row["executes"]
            assert row["integration"]["status"] == "not_integrated" and not row["integration"]["configured"]
    assert rows["crm.draft_proposal"]["requires_approval"] and rows["crm.draft_proposal"]["access"] == "write"
    assert not rows["reports.write"]["requires_approval"] and not rows["crm.read_leads"]["requires_approval"]
    assert rows["web.search"]["integration"] == {"provider": "serpapi", "configured": False, "status": "not_configured",
                                                 "daily_limit": 0, "calls_today": 0}
    assert rows["crm.read_leads"]["integration"]["status"] == "internal"
    assert rows["playwright.read"]["integration"]["status"] == "not_integrated"
    assert "SERP" not in json.dumps(rows)


def test_integration_status_reflects_configuration_without_key(env, monkeypatch):
    _, client = env
    serp_env(monkeypatch, 3)
    fire_env(monkeypatch, 0)  # limit 0 = kapalı
    rows = {row["id"]: row for row in client.get("/api/workforce/tools").json()}
    assert rows["web.search"]["integration"]["configured"] is True and rows["web.search"]["integration"]["daily_limit"] == 3
    assert rows["web.fetch"]["integration"]["configured"] is False
    assert SERP_KEY not in json.dumps(rows) and FIRE_KEY not in json.dumps(rows)


def test_role_tools_effective_at_runtime_and_human_only_removed(env):
    engine, client = env
    agents = {row["name"]: row for row in client.get("/api/workforce/agents").json()}
    assert {"web.search", "web.fetch", "discovery.save_results", "crm.read_leads"} <= set(agents["Arda"]["tools"])
    assert "web.search" not in agents["Selin"]["tools"] and "crm.draft_outreach" in agents["Selin"]["tools"]
    assert not {"email.send", "whatsapp.send"} & {tool for row in agents.values() for tool in row["tools"]}  # alıcı seçen araç yok
    assert {"crm.read_leads", "crm.draft_proposal"} <= set(agents["Kerem"]["tools"])
    assert "finance.read_summary" in agents["İrem"]["tools"] and {"opportunities.read", "web.search"} <= set(agents["Deniz"]["tools"])
    for row in agents.values():
        assert not set(row["tools"]) & HUMAN_ONLY
    assert "tools:approve" in HUMAN_ONLY
    with Session(engine) as db, db.begin():  # eski profil: araç listesi boş, ayrıca insan-yalnız işlem eklenmiş
        profile = db.get_one(AgentProfile, agents["Arda"]["employee_id"])
        profile.tools = ["tools:approve", "messages:send"]
        profile.forbidden = []
    with Session(engine) as db:
        tools_now = effective_tools(db, db.get_one(AgentProfile, agents["Arda"]["employee_id"]))
        assert "web.search" in tools_now and "tools:approve" not in tools_now
    assert "web.search" in client.get(f"/api/workforce/agents/{agents['Arda']['employee_id']}").json()["tools"]


def test_atlas_and_agents_cannot_approve_tool_calls(env):
    for actor in ("atlas", "arda", "agent"):
        with pytest.raises(PermissionDenied):
            require_human(actor, "tools:approve")


def test_employee_without_tool_is_denied_with_fixed_reason(env):
    engine, client = env
    provider = ask(("email.send", {"to": "a@example.com", "subject": "s", "body": "b"}), ("no.such_tool", {}))
    goal = start(client, engine, provider)
    with Session(engine) as db:
        rows = list(db.scalars(select(ToolCall).where(ToolCall.goal_id == goal, NOT_CONTEXT).order_by(ToolCall.id)))
        assert [(row.tool, row.status, row.error_code) for row in rows] == [
            ("email.send", "denied", "not_permitted"), ("no.such_tool", "denied", "unknown_tool")]
        assert rows[0].result_summary == tools.reason("not_permitted") and rows[0].task_id is None
        assert db.scalar(select(func.count()).select_from(Task).where(Task.kind == "tool_call")) == 0
        assert db.scalar(select(func.count()).select_from(WorkItem).where(WorkItem.parent_id.is_not(None))) == 0
    assert client.get(f"/api/workforce/goals/{goal}").json()["status"] == "awaiting_approval"


def test_invalid_arguments_are_denied_and_args_are_sanitized(env):
    engine, client = env
    provider = ask(("crm.read_leads", {"limit": "çok"}),
                   ("reports.write", {"title": "T", "body": "sk-abcdef1234567890xyz gizli", "extra": {"nested": 1}}))
    goal = start(client, engine, provider)
    assert calls_of(engine, goal)[0] == ("crm.read_leads", "denied", "invalid_arguments")
    with Session(engine) as db:
        stored = list(db.scalars(select(ToolCall).where(ToolCall.goal_id == goal, NOT_CONTEXT).order_by(ToolCall.id)))
        assert all(len(json.dumps(row.arguments)) <= 2000 for row in stored)
        assert stored[1].status == "denied" and stored[1].error_code == "invalid_arguments"  # bilinmeyen parametre
    assert "sk-abcdef1234567890xyz" not in dump_text(engine)


def norm(tool_id, raw):
    return tools.normalize_args(tools.REGISTRY[tool_id], raw)


def test_common_model_argument_mistakes_are_normalized_not_denied():
    # Canlı kabul hedefi 10: model query+city+category birlikte, limit=50 ve serbest metin source gönderdi;
    # hepsi invalid_arguments ile reddedildi. Güvenli düzeltmeler: üst sınıra kırp, geçersiz isteğe bağlı
    # filtreyi düşür, query'yi koru ve city/category'yi sorguya ekle.
    search = tools.REGISTRY["web.search"]
    parsed = tools.validate_args(search, {"query": "Kadıköy güzellik salonları", "city": "İstanbul",
                                          "category": "güzellik salonu", "limit": 50})
    assert parsed is not None and parsed.model_dump() == {
        "query": "Kadıköy güzellik salonları İstanbul güzellik salonu", "city": None, "category": None, "limit": 10}
    # query'de zaten geçen değer (büyük/küçük harf duyarsız) tekrar eklenmez
    both = tools.validate_args(search, {"query": "kuaför istanbul", "city": "istanbul", "category": "Kuaför"})
    assert both is not None and both.model_dump()["query"] == "kuaför istanbul"
    only_category = tools.validate_args(search, {"query": "Kadıköy", "category": "kuaför"})
    assert only_category is not None and only_category.model_dump()["query"] == "Kadıköy kuaför"
    assert only_category.model_dump()["category"] is None
    businesses = tools.validate_args(tools.REGISTRY["discovery.read_businesses"],
                                     {"limit": 50, "source": "kadikoy_guzellik_salonu"})
    assert businesses is not None and businesses.model_dump() == {"limit": 20, "source": None}
    leads = tools.validate_args(tools.REGISTRY["crm.read_leads"], {"limit": 999, "status": "bilinmiyor"})
    assert leads is not None and leads.model_dump() == {"limit": 20, "status": None}
    saved = tools.validate_args(tools.REGISTRY["discovery.save_results"],
                                {"city": "İstanbul", "category": "kuaför", "limit": 100})
    assert saved is not None and saved.model_dump()["limit"] == 20
    memory = tools.validate_args(tools.REGISTRY["memory.read"], {"query": "x", "limit": 50})
    assert memory is not None and memory.model_dump()["limit"] == 8
    # Düzeltilemeyenler yine reddedilir.
    for tool, raw in (("web.search", {}), ("web.search", {"city": "İstanbul"}), ("crm.read_leads", {"limit": 0}),
                      ("crm.read_leads", {"limit": "çok"}), ("crm.read_leads", {"bilinmeyen": 1}),
                      ("discovery.save_results", {"city": "İstanbul"})):
        assert tools.validate_args(tools.REGISTRY[tool], raw) is None, (tool, raw)


def test_query_too_long_after_merge_stays_alone_and_city_category_dropped():
    query = "k" * 190
    args, notes = norm("web.search", {"query": query, "city": "İstanbul", "category": "güzellik salonu"})
    assert args == {"query": query} and notes == ["city/category yok sayıldı (sorgu uzunluk sınırı)"]
    # Kesme yok: sığan birleşik metin tam korunur
    args, _ = norm("web.search", {"query": "k" * 170, "city": "İstanbul"})
    assert args["query"] == "k" * 170 + " İstanbul"


def test_invalid_limit_types_and_negative_are_rejected():
    for bad in (50.5, "50", "çok", -5, 0, None, [20]):
        assert tools.validate_args(tools.REGISTRY["crm.read_leads"], {"limit": bad}) is None, bad
    assert norm("crm.read_leads", {"limit": 50.5})[0] == {"limit": 50.5}  # float'a dokunulmaz
    assert norm("crm.read_leads", {"limit": -5})[0] == {"limit": -5}
    assert norm("crm.read_leads", {"limit": "50"})[0] == {"limit": "50"}


def test_non_str_literals_and_non_str_search_fields_are_left_to_schema():
    for raw in ({"source": 5}, {"source": ["mock"]}, {"source": True}):
        assert norm("discovery.read_businesses", raw) == (raw, [])
        assert tools.validate_args(tools.REGISTRY["discovery.read_businesses"], raw) is None
    assert norm("crm.read_leads", {"status": 3})[0] == {"status": 3}
    for raw in ({"query": "kuaför", "city": 5}, {"query": "kuaför", "category": ["x"]},
                {"query": "kuaför", "city": "İstanbul", "category": 7}, {"query": "kuaför", "city": "  "}):
        assert norm("web.search", raw)[0] == raw, raw
        assert tools.validate_args(tools.REGISTRY["web.search"], raw) is None, raw


def test_external_and_write_tools_are_not_normalized_except_save_results_limit():
    # ExternalArgs aracı (email.send): limit/source dahil hiçbir parametre değişmez
    raw = {"to": "a@b.co", "subject": "s", "body": "b", "limit": 999, "source": "x"}
    assert norm("email.send", raw) == (raw, [])
    parsed = tools.validate_args(tools.REGISTRY["email.send"], raw)
    assert parsed is not None and parsed.model_dump() == raw
    # write araç: literal düşürme/query birleştirme yok; yalnız save_results limiti aşağı kırpılır
    assert norm("reports.write", {"title": "t", "body": "b", "limit": 99}) == ({"title": "t", "body": "b", "limit": 99}, [])
    assert norm("discovery.save_results", {"city": "a", "category": "b", "limit": 99})[0]["limit"] == 20
    assert norm("discovery.save_results", {"city": "a", "category": "b", "limit": 0})[0]["limit"] == 0


def test_hint_texts_match_schema_bounds_and_literals():
    for tool_id, model in tools.ARG_MODELS.items():
        hint = tools.REGISTRY[tool_id].args
        bound = tools._upper_bound(model, "limit")
        match = re.search(r"limit\? \(1-(\d+)\)", hint)
        if "limit" in model.model_fields:
            assert bound is not None and match and int(match.group(1)) == bound, (tool_id, hint)
        for name in ("source", "status"):
            allowed = tools._optional_literals(model, name)
            if allowed is not None:
                listed = re.search(rf"{name}\? \(([^)]*)\)", hint)
                assert listed and tuple(listed.group(1).split("|")) == allowed, (tool_id, hint)


def test_correction_note_is_fixed_text_without_model_values():
    note = tools.correction_prefix(tools.REGISTRY["discovery.read_businesses"],
                                   {"limit": 50, "source": "GİZLİ-DEĞER-123"})
    assert note == "Parametre düzeltildi: limit 50→20; geçersiz source yok sayıldı. "
    assert tools.correction_prefix(tools.REGISTRY["discovery.read_businesses"], {"limit": 5}) == ""


def test_normalized_call_is_done_and_note_reaches_summary_and_agent(env):
    engine, client = env
    provider = ask(("discovery.read_businesses", {"limit": 50, "source": "x"}))
    goal = start(client, engine, provider)
    row = one_call(engine, goal)
    assert (row.status, row.error_code) == ("done", None)
    assert row.result_summary.startswith("Parametre düzeltildi: limit 50→20; geçersiz source yok sayıldı. ")
    assert row.arguments == {"limit": 50, "source": "x"}  # ham değer denetim izinde kalır
    assert any(item.startswith("[ARAÇ") and "Parametre düzeltildi" in item for item in provider.calls[1].inputs)


def test_web_search_query_city_category_keeps_query_end_to_end(env, monkeypatch):
    engine, client = env
    serp_env(monkeypatch)
    seen: list[httpx.Request] = []
    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(serp_handler(seen)))
    goal = start(client, engine, ask(("web.search", {"query": "Kadıköy kuaför", "city": "İstanbul",
                                                      "category": "kuaför", "limit": 50})))
    row = one_call(engine, goal)
    assert (row.status, row.error_code) == ("done", None)
    assert row.result_summary.startswith("Parametre düzeltildi: limit 50→10; city/category query ile birleştirildi")
    assert len(seen) == 1 and seen[0].url.params["engine"] == "google"
    assert seen[0].url.params["q"] == "Kadıköy kuaför İstanbul"  # category query'de zaten var


def test_mock_provider_never_requests_tools(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": RESEARCH}).json()["id"]
    drain(engine)
    assert calls_of(engine) == []
    assert client.get(f"/api/workforce/goals/{goal}").json()["tool_usage"] == {
        "tool_calls": 0, "denied": 0, "pending_approvals": 0}


# --- okuma araçları -------------------------------------------------------------------------

def seed_data(client, engine):
    client.post("/api/businesses", json={"name": "Güzellik Salonu Ayşe", "category": "Güzellik", "city": "Kadıköy",
                                          "phone": "0216 000 00 01"}).raise_for_status()
    client.post("/api/businesses", json={"name": "Berber Kemal", "category": "Berber", "city": "Kadıköy"}).raise_for_status()
    business_id = next(row["id"] for row in client.get("/api/businesses").json() if row["name"] == "Berber Kemal")
    client.post(f"/api/leads/{business_id}").raise_for_status()
    client.post("/api/opportunities", json={"title": "Web sitesi yenileme", "source_url": "https://example.com/ilan/1",
                                            "skills": ["python", "react"]}).raise_for_status()
    with Session(engine) as db, db.begin():  # başka şirketin verisi asla görünmemeli
        other = Company(name="Gizli Şirket")
        db.add(other)
        db.flush()
        db.add(Business(company_id=other.id, source="manual", data={"name": "GİZLİ İŞLETME", "city": "X", "score": 1}))
        db.add(Opportunity(company_id=other.id, title="GİZLİ İLAN", source_url="https://secret.example/1", skills=["x"]))
    return business_id


def test_read_tools_return_real_company_data_only_and_follow_up_completes(env):
    engine, client = env
    seed_data(client, engine)
    provider = ask(("crm.read_leads", {}), ("discovery.read_businesses", {"limit": 5}))
    goal = start(client, engine, provider)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    items = {item["key"]: item for item in detail["items"]}
    assert set(items) == {"research", "research.t1"}
    follow_up = items["research.t1"]
    assert follow_up["status"] == "done" and follow_up["parent_id"] == items["research"]["id"] and follow_up["depth"] == 1
    assert follow_up["employee"] == items["research"]["employee"] == "Arda"
    assert detail["status"] == "awaiting_approval"
    # Ajan ilk çalıştırmada araç sonucu görmez; ikinci çalıştırmada her iki sonucu girdi olarak alır.
    first, second = provider.calls[0], provider.calls[1]
    assert not any(item.startswith("[ARAÇ") for item in first.inputs)
    results = [item for item in second.inputs if item.startswith("[ARAÇ")]
    assert len(results) == 2 and "Berber Kemal" in results[0] and "Güzellik Salonu Ayşe" in results[1]
    assert "GİZLİ" not in " ".join(second.inputs)
    assert '"discovered"' in results[0]  # CRM durum sayıları gerçek kayıttan gelir
    rows = calls_of(engine, goal)
    assert rows == [("crm.read_leads", "done", None), ("discovery.read_businesses", "done", None)]
    assert detail["tool_usage"] == {"tool_calls": 2, "denied": 0, "pending_approvals": 0}
    listing = client.get(f"/api/workforce/tool-calls?goal_id={goal}").json()
    assert [row["tool"] for row in listing] == ["discovery.read_businesses", "crm.read_leads"]
    assert all(row["result_summary"] and row["source"] == "DB" for row in listing)
    assert client.get(f"/api/workforce/tool-calls?goal_id={goal}&status=done").json() == listing
    assert client.get(f"/api/workforce/tool-calls?goal_id={goal}&status=denied").json() == []
    assert client.get("/api/workforce/tool-calls?status=nonsense").status_code == 422


def test_finance_opportunity_memory_and_report_tools(env):
    engine, client = env
    seed_data(client, engine)
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company).where(Company.name == "AI Company OS"))
        arda = db.scalar(select(Employee).where(Employee.name == "Arda"))
        ctx = tools.Context(company.id, arda.id, None, None)
        finance_result = tools.apply(db, ctx, tools.REGISTRY["finance.read_summary"],
                                     tools.validate_args(tools.REGISTRY["finance.read_summary"], {}), None)
        assert finance_result.status == "done" and "limit_kurus" in finance_result.summary
        opp = tools.apply(db, ctx, tools.REGISTRY["opportunities.read"],
                          tools.validate_args(tools.REGISTRY["opportunities.read"], {}), None)
        assert "Web sitesi yenileme" in opp.summary and "GİZLİ" not in opp.summary
        report = tools.apply(db, ctx, tools.REGISTRY["reports.write"],
                             tools.validate_args(tools.REGISTRY["reports.write"], {"title": "Özet", "body": "Bulgular"}), None)
        assert report.status == "done"
        row = db.scalar(select(AgentMemory).where(AgentMemory.kind == "report"))
        assert row is not None and row.employee_id == arda.id and not row.verified and row.source == "TOOL"
        recall = tools.apply(db, ctx, tools.REGISTRY["memory.read"],
                             tools.validate_args(tools.REGISTRY["memory.read"], {"query": "Özet"}), None)
        assert "Bulgular" in recall.summary and "DOĞRULANMAMIŞ" in recall.summary
        secret = tools.apply(db, ctx, tools.REGISTRY["reports.write"], tools.validate_args(
            tools.REGISTRY["reports.write"], {"title": "x", "body": "sk-abcdef1234567890xyz"}), None)
        assert secret.status == "failed" or "sk-abcdef" not in (db.scalar(select(func.max(AgentMemory.content))) or "")


def test_draft_proposal_tool_creates_awaiting_approval_proposal_in_own_company(env):
    engine, client = env
    business_id = seed_data(client, engine)
    with Session(engine) as db, db.begin():
        kerem = db.scalar(select(Employee).where(Employee.name == "Kerem"))
        other_business = db.scalar(select(Business).where(Business.company_id != kerem.company_id))
        ctx = tools.Context(kerem.company_id, kerem.id, None, None)
        tool = tools.REGISTRY["crm.draft_proposal"]
        foreign = tools.apply(db, ctx, tool, tools.validate_args(tool, {"business_id": other_business.id}), None)
        assert foreign.status == "failed" and foreign.error_code == "not_found"
        done = tools.apply(db, ctx, tool, tools.validate_args(tool, {"business_id": business_id}), None)
        assert done.status == "done" and "awaiting_approval" in done.summary and "gönderilmedi" in done.summary
        proposal = db.scalar(select(Proposal))
        lead = db.scalar(select(Lead).where(Lead.business_id == business_id))
        assert proposal.status == "awaiting_approval" and lead.status == "awaiting_approval"
        again = tools.apply(db, ctx, tool, tools.validate_args(tool, {"business_id": business_id}), None)
        assert again.status == "failed" and again.error_code == "lead_not_eligible"
        assert db.scalar(select(func.count()).select_from(Proposal)) == 1


# --- SerpAPI --------------------------------------------------------------------------------

def serp_handler(seen):
    def handler(request):
        seen.append(request)
        assert request.url.host == "serpapi.com" and request.method == "GET"
        if request.url.params["engine"] == "google":
            return httpx.Response(200, json={"organic_results": [
                {"title": "Örnek Sonuç", "link": "https://example.com/a", "snippet": "özet"},
                {"title": "Bozuk", "link": "javascript:alert(1)"}]})
        return httpx.Response(200, json={"local_results": [
            {"title": "Salon Gül", "place_id": "p1", "address": "Kadıköy", "website": "https://salongul.example/",
             "rating": 4.5, "reviews": 30},
            {"title": "Salon Lale", "place_id": "p2", "phone": "0216 111 22 33"}]})
    return handler


def test_serpapi_results_are_saved_with_source_and_quota_is_counted(env, monkeypatch):
    engine, client = env
    serp_env(monkeypatch, 2)
    seen: list[httpx.Request] = []
    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(serp_handler(seen)))
    save = ("discovery.save_results", {"city": "Kadıköy", "category": "Güzellik salonu"})
    goal = start(client, engine, ask(save))
    assert calls_of(engine, goal) == [("discovery.save_results", "done", None)]
    with Session(engine) as db:
        rows = list(db.scalars(select(Business).where(Business.source == "serpapi").order_by(Business.id)))
        assert [row.data["name"] for row in rows] == ["Salon Gül", "Salon Lale"]
        assert rows[0].data["website"] == "https://salongul.example/" and rows[0].data["verification"] == "unverified"
        assert db.scalar(select(IntegrationUsage.calls).where(IntegrationUsage.provider == "serpapi")) == 1
    assert len(seen) == 1 and seen[0].url.params["api_key"] == SERP_KEY
    # Aynı sonuçlar tekrar kaydedilmez (mevcut save_listings tekrar engeli); ikinci çağrı kotayı doldurur.
    start(client, engine, ask(save))
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Business).where(Business.source == "serpapi")) == 2
        assert db.scalar(select(IntegrationUsage.calls).where(IntegrationUsage.provider == "serpapi")) == 2
    third = start(client, engine, ask(save))
    assert calls_of(engine, third) == [("discovery.save_results", "denied", "quota_exhausted")]
    assert len(seen) == 2  # kota dolduktan sonra ağ çağrısı yapılmadı
    follow = [item for item in client.get(f"/api/workforce/goals/{third}").json()["items"] if item["key"].endswith(".t1")]
    assert follow and follow[0]["status"] == "done"  # ajan reddi öğrenir, süreç sürer
    assert SERP_KEY not in dump_text(engine)
    tool_row = {row["id"]: row for row in client.get("/api/workforce/tools").json()}["web.search"]
    assert tool_row["integration"]["calls_today"] == 2


def test_serpapi_web_search_summary_has_only_real_urls(env, monkeypatch):
    engine, client = env
    serp_env(monkeypatch)
    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(serp_handler([])))
    provider = ask(("web.search", {"query": "kadıköy güzellik salonu"}))
    goal = start(client, engine, provider)
    row = one_call(engine, goal)
    assert row.status == "done" and row.source == "SERPAPI"
    assert "https://example.com/a" in row.result_summary and "javascript" not in row.result_summary
    assert any("Örnek Sonuç" in item for item in provider.calls[1].inputs)


def test_serpapi_disabled_or_unconfigured_is_not_integrated_with_fixed_message(env, monkeypatch):
    engine, client = env
    provider = ask(("web.search", {"query": "x"}))
    goal = start(client, engine, provider)
    row = one_call(engine, goal)
    assert row.status == "not_integrated" and row.error_code == "not_integrated" and row.task_id is None
    assert row.result_summary == tools.not_integrated_text(tools.REGISTRY["web.search"])
    follow_up = provider.calls[1]  # ajan, eksik entegrasyonu girdi olarak bilir ve çıktıda belirtmesi istenir
    assert any("not_integrated" in item and "SerpAPI entegrasyonu bağlı değil" in item for item in follow_up.inputs)
    assert "eksik entegrasyon" in follow_up.instruction
    # Anahtar var ama günlük limit 0 (varsayılan) → kapalı.
    monkeypatch.setenv("SERPAPI_ENABLED", "1")
    monkeypatch.setenv("SERPAPI_API_KEY", SERP_KEY)
    second = start(client, engine, ask(("web.search", {"query": "x"})))
    assert one_call(engine, second).status == "not_integrated"


def test_serpapi_errors_are_recorded_without_leaking_key(env, monkeypatch, caplog):
    engine, client = env
    serp_env(monkeypatch)
    for transport in (httpx.MockTransport(lambda request: httpx.Response(500, text=SERP_KEY)),
                      httpx.MockTransport(lambda request: httpx.Response(200, content=b"x" * 2_000_000)),
                      httpx.MockTransport(lambda request: httpx.Response(200, text="not json")),
                      httpx.MockTransport(lambda request: (_ for _ in ()).throw(httpx.ConnectTimeout(SERP_KEY)))):
        monkeypatch.setattr(tools, "TRANSPORT", transport)
        with caplog.at_level(logging.DEBUG):
            goal = start(client, engine, ask(("web.search", {"query": "x"})))
        row = one_call(engine, goal)
        assert row.status == "failed" and row.error_code in ("request_failed", "response_too_large", "invalid_response", "timeout")
        assert SERP_KEY not in dump_text(engine) and SERP_KEY not in caplog.text


def test_serpapi_redirects_are_not_followed(env, monkeypatch):
    engine, client = env
    serp_env(monkeypatch)
    seen = []

    def handler(request):
        seen.append(str(request.url.host))
        return httpx.Response(302, headers={"location": "https://evil.example/steal"})

    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(handler))
    goal = start(client, engine, ask(("web.search", {"query": "x"})))
    assert one_call(engine, goal).status == "failed" and seen == ["serpapi.com"]


# --- Firecrawl ------------------------------------------------------------------------------

def test_firecrawl_fetch_stores_summary_and_url_only(env, monkeypatch):
    engine, client = env
    fire_env(monkeypatch)
    seen: list[httpx.Request] = []

    def handler(request):
        seen.append(request)
        assert request.url == "https://api.firecrawl.dev/v1/scrape" and request.method == "POST"
        assert request.headers["authorization"] == f"Bearer {FIRE_KEY}"
        assert json.loads(request.content) == {"url": "https://example.com/hakkimizda", "formats": ["markdown"],
                                               "onlyMainContent": True}
        return httpx.Response(200, json={"success": True, "data": {
            "markdown": "# Hakkımızda\n" + "Kadıköy salonu. " * 3000, "metadata": {"title": "Örnek Salon"}}})

    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(handler))
    provider = ask(("web.fetch", {"url": "https://example.com/hakkimizda"}))
    goal = start(client, engine, provider)
    row = one_call(engine, goal)
    assert row.status == "done" and row.source == "FIRECRAWL" and len(seen) == 1
    assert "https://example.com/hakkimizda" in row.result_summary and "Örnek Salon" in row.result_summary
    assert len(row.result_summary) <= 2000 and "karakter okundu" in row.result_summary
    assert "8000 karakter" in row.result_summary  # içerik 8000'e kısaltılır, yalnız özet saklanır
    assert FIRE_KEY not in dump_text(engine)
    assert any("doğrulanmamış harici içerik" in item for item in provider.calls[1].inputs)


@pytest.mark.parametrize("url", [
    "http://example.com/", "https://127.0.0.1/", "https://10.1.2.3/x", "https://169.254.169.254/latest/meta-data",
    "https://[::1]/", "https://localhost/admin", "https://user:pass@example.com/", "https://192.168.1.1/",
    "https://2130706433/", "https://0x7f.1/", "https://[::ffff:127.0.0.1]/", "https://example.com:8443/",
    "ftp://example.com/", "https://", "https://" + "a" * 2050 + ".com/", "https://intranet/", "javascript:alert(1)",
])
def test_ssrf_urls_are_rejected(url):
    assert tools.validate_fetch_url(url) is None


def test_ssrf_urls_are_denied_without_any_request_or_quota(env, monkeypatch):
    engine, client = env
    fire_env(monkeypatch)
    seen = []
    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(lambda request: seen.append(request) or httpx.Response(200)))
    urls = ["http://example.com/", "https://127.0.0.1/", "https://10.0.0.5/", "https://169.254.169.254/", "https://[::1]/",
            "https://localhost/", "https://user:pass@example.com/"]
    for index in range(0, len(urls), 2):
        chunk = urls[index:index + 2]
        goal = start(client, engine, ask(*[("web.fetch", {"url": url}) for url in chunk]), max_tool_calls=6)
        assert all(status == "denied" and code == "invalid_url" for _, status, code in calls_of(engine, goal))
    assert seen == []
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(IntegrationUsage)) == 0
    assert "user:pass" not in dump_text(engine)  # URL kimlik bilgisi saklanmaz


def test_firecrawl_disabled_is_not_integrated(env):
    engine, client = env
    goal = start(client, engine, ask(("web.fetch", {"url": "https://example.com/"})))
    row = one_call(engine, goal)
    assert row.status == "not_integrated" and "Firecrawl entegrasyonu bağlı değil" in row.result_summary


def test_firecrawl_quota_exhausted_is_denied(env, monkeypatch):
    engine, client = env
    fire_env(monkeypatch, 1)
    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(lambda request: httpx.Response(
        200, json={"success": True, "data": {"markdown": "içerik", "metadata": {}}})))
    fetch = ("web.fetch", {"url": "https://example.com/"})
    assert one_call(engine, start(client, engine, ask(fetch))).status == "done"
    second = start(client, engine, ask(fetch))
    assert calls_of(engine, second) == [("web.fetch", "denied", "quota_exhausted")]


# --- harici araçlar -------------------------------------------------------------------------

def grant(engine, name, *extra):
    with Session(engine) as db, db.begin():
        profile = db.scalar(select(AgentProfile).join(Employee, Employee.id == AgentProfile.employee_id)
                            .where(Employee.name == name))
        profile.tools = [*profile.tools, *extra]


def test_external_tool_only_creates_approval_request_and_is_never_executed(env, monkeypatch):
    engine, client = env
    client.get("/api/workforce/agents").raise_for_status()
    grant(engine, "Arda", "email.send")  # kayıtlı ∪ katalog: patron/eski profil eklemesi
    seen = []
    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(lambda request: seen.append(request) or httpx.Response(200)))
    provider = ask(("email.send", {"to": "musteri@example.com", "subject": "Teklif", "body": "Merhaba", "token": "sk-abcdef1234567890xyz"}))
    goal = start(client, engine, provider)
    row = one_call(engine, goal)
    assert row.status == "awaiting_approval" and row.task_id is None and row.follow_up_item_id is None
    assert row.access == "external" and row.arguments["subject"] == "Teklif" and row.arguments["token"] == "[gizlendi]"
    assert seen == [] and len(provider.calls) == 1  # yürütme yok, takip işi yok
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Task).where(Task.kind == "tool_call")) == 0
        message = db.scalar(select(AgentMessage).where(AgentMessage.goal_id == goal, AgentMessage.kind == "escalation"))
        assert message is not None and "email.send" in message.body and "hiçbir dış işlem yapılmaz" in message.body
        assert message.recipient_employee_id is None  # patrona
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["tool_usage"]["pending_approvals"] == 1 and "Onay bekleyen harici araç isteği: 1" in detail["final_report"]
    office = client.get("/api/workforce/office").json()
    arda = next(entry for entry in office["employees"] if entry["name"] == "Arda")
    assert arda["pending_tool_approvals"] == 1 and arda["tool_calls_today"] == 1 and office["pending_tool_approvals"] == 1
    # Patron kararı yalnız kaydeder.
    decision = client.post(f"/api/workforce/tool-calls/{row.id}/decision", json={"status": "approved"})
    assert decision.json() == {"id": row.id, "status": "approved"}
    with Session(engine) as db:
        saved = db.get_one(ToolCall, row.id)
        assert saved.status == "approved" and "hiçbir dış işlem yapılmadı" in saved.result_summary and saved.finished_at
    assert seen == []
    assert client.post(f"/api/workforce/tool-calls/{row.id}/decision", json={"status": "rejected"}).status_code == 409
    assert client.get("/api/workforce/office").json()["pending_tool_approvals"] == 0


def test_external_tool_rejection_and_validation(env):
    engine, client = env
    client.get("/api/workforce/agents").raise_for_status()
    grant(engine, "Arda", "ads.publish")
    goal = start(client, engine, ask(("ads.publish", {"campaign": "Yaz"})))
    row = one_call(engine, goal)
    assert client.post(f"/api/workforce/tool-calls/{row.id}/decision", json={"status": "executed"}).status_code == 422
    assert client.post(f"/api/workforce/tool-calls/{row.id}/decision", json={"status": "rejected"}).json()["status"] == "rejected"
    assert client.post("/api/workforce/tool-calls/999999/decision", json={"status": "approved"}).status_code == 404
    # Okuma araçlarının kaydına karar verilemez.
    seed_goal = start(client, engine, ask(("finance.read_summary", {})))
    done = one_call(engine, seed_goal)
    assert client.post(f"/api/workforce/tool-calls/{done.id}/decision", json={"status": "approved"}).status_code == 409


def test_stored_human_only_actions_cannot_be_granted_as_tools(env):
    engine, client = env
    client.get("/api/workforce/agents").raise_for_status()
    grant(engine, "Arda", "tools:approve", "external:send_message")
    with Session(engine) as db:
        arda = db.scalar(select(AgentProfile).join(Employee, Employee.id == AgentProfile.employee_id).where(Employee.name == "Arda"))
        assert not set(effective_tools(db, arda)) & HUMAN_ONLY


# --- sınırlar ve döngü engeli -----------------------------------------------------------------

def test_max_tool_calls_limits_requests_per_goal(env):
    engine, client = env
    provider = ask(("crm.read_leads", {}), ("discovery.read_businesses", {}))
    goal = start(client, engine, provider, max_tool_calls=1)
    assert calls_of(engine, goal) == [("crm.read_leads", "done", None), ("discovery.read_businesses", "denied", "limit_reached")]
    zero = start(client, engine, ask(("crm.read_leads", {})), max_tool_calls=0)
    assert calls_of(engine, zero) == [("crm.read_leads", "denied", "limit_reached")]
    assert client.get(f"/api/workforce/goals/{goal}").json()["limits"]["max_tool_calls"] == 1


def test_depth_and_call_limits_stop_tool_loops(env):
    engine, client = env
    provider = ToolProvider(lambda request: [ToolRequest("crm.read_leads", {})], repeat=True)
    goal = start(client, engine, provider, max_tool_calls=20)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["status"] == "awaiting_approval"
    assert max(item["depth"] for item in detail["items"]) <= detail["limits"]["max_depth"] == 2
    rows = calls_of(engine, goal)
    assert ("crm.read_leads", "denied", "depth_limit") in rows
    assert sum(status == "done" for _, status, _ in rows) == 2  # derinlik 0 ve 1 araç çalıştırabilir
    assert len(provider.calls) <= detail["limits"]["max_agent_calls"] == 16
    # Araç listesi, derinlik dolunca yalnız harici araçları gösterir.
    last = provider.calls[-1]
    assert all(entry["access"] == "external" for entry in last.tools)
    assert any(entry["id"] == "crm.read_leads" for entry in provider.calls[0].tools)


def test_tool_task_runs_in_queue_and_follow_up_waits_for_result(env):
    engine, client = env
    provider = ask(("crm.read_leads", {}))
    goal = client.post("/api/workforce/goals", json={"instruction": RESEARCH}).json()["id"]
    from backend.worker import run_once
    for _ in range(2):  # plan + araştırma işi
        run_once(engine, agents=provider)
    with Session(engine) as db:
        follow_up = db.scalar(select(WorkItem).where(WorkItem.goal_id == goal, WorkItem.step_key == "research.t1"))
        assert follow_up is not None and follow_up.status == "blocked"  # araç bitmeden başlamaz
        call = db.scalar(select(ToolCall).where(ToolCall.goal_id == goal, NOT_CONTEXT))
        assert call.status == "requested" and call.task_id is not None
        run = db.get_one(GoalRun, goal)
        assert run.status == "running"  # açık araç varken sentez başlamaz
    run_once(engine, agents=provider)  # araç görevi
    with Session(engine) as db:
        assert db.scalar(select(ToolCall.status).where(ToolCall.goal_id == goal, NOT_CONTEXT)) == "done"
        assert db.scalar(select(WorkItem.status).where(WorkItem.goal_id == goal, WorkItem.step_key == "research.t1")) == "queued"
    drain(engine, provider)
    assert client.get(f"/api/workforce/goals/{goal}").json()["status"] == "awaiting_approval"


def test_emergency_stop_during_tool_call_discards_result(env, monkeypatch):
    engine, client = env
    serp_env(monkeypatch)

    def handler(request):  # ağ çağrısı sırasında patron acil durdurma verir
        client.put("/api/operations/stop", json={"stopped": True}).raise_for_status()
        return httpx.Response(200, json={"local_results": [{"title": "Salon Gül", "place_id": "p1"}]})

    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(handler))
    provider = ask(("discovery.save_results", {"city": "Kadıköy", "category": "Salon"}))
    goal = client.post("/api/workforce/goals", json={"instruction": RESEARCH}).json()["id"]
    drain(engine, provider)
    row = one_call(engine, goal)
    assert row.status == "failed" and row.error_code == "cancelled"
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Business).where(Business.source == "serpapi")) == 0
        assert db.get_one(GoalRun, goal).status == "stopped"
        assert db.scalar(select(WorkItem.status).where(WorkItem.goal_id == goal, WorkItem.step_key == "research.t1")) == "cancelled"
    assert len(provider.calls) == 1  # takip işi hiç çalışmadı
    client.put("/api/operations/stop", json={"stopped": False}).raise_for_status()
    drain(engine, provider)
    assert len(provider.calls) == 1


def test_goal_cancel_closes_open_tool_calls(env):
    engine, client = env
    provider = ask(("crm.read_leads", {}))
    goal = client.post("/api/workforce/goals", json={"instruction": RESEARCH}).json()["id"]
    from backend.worker import run_once
    for _ in range(2):
        run_once(engine, agents=provider)
    assert client.post(f"/api/workforce/goals/{goal}/cancel").json() == {"status": "stopped"}
    row = one_call(engine, goal)
    assert row.status == "failed" and row.error_code == "cancelled"
    drain(engine, provider)
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(Task).where(Task.kind == "tool_call", Task.status == "queued")) == 0


def test_dead_tool_task_does_not_hang_goal(env):
    engine, client = env
    provider = ask(("crm.read_leads", {}))
    goal = client.post("/api/workforce/goals", json={"instruction": RESEARCH}).json()["id"]
    from backend.worker import run_once
    for _ in range(2):
        run_once(engine, agents=provider)
    with Session(engine) as db, db.begin():  # deneme sınırında başarısız olan araç görevi
        db.execute(Task.__table__.update().where(Task.kind == "tool_call").values(status="failed"))
    drain(engine, provider)  # boştayken sweep ölü araç görevini mutabakata alır
    drain(engine, provider)  # serbest kalan takip işi çalışır
    row = one_call(engine, goal)
    assert row.status == "failed" and row.error_code == "task_failed"
    assert client.get(f"/api/workforce/goals/{goal}").json()["status"] == "awaiting_approval"


# --- tenant, oturum ve istem ------------------------------------------------------------------

def test_tool_endpoints_are_tenant_scoped_and_require_session(env, database):
    engine, client = env
    client.get("/api/workforce/agents").raise_for_status()
    grant(engine, "Arda", "email.send")
    goal = start(client, engine, ask(("email.send", {"to": "a@example.com"})))
    row = one_call(engine, goal)
    with Session(engine) as db, db.begin():
        partner = Company(name="Başka Şirket")
        db.add(partner)
        db.flush()
        db.add(User(company_id=partner.id, username="other", password_hash=hash_password("other test password")))
    with TestClient(create_app(database, KEY), base_url="https://testserver") as other:
        other.post("/api/session", json={"username": "other", "password": "other test password"}).raise_for_status()
        assert other.get("/api/workforce/tool-calls").json() == []
        assert other.get(f"/api/workforce/tool-calls?goal_id={goal}").status_code == 404
        assert other.post(f"/api/workforce/tool-calls/{row.id}/decision", json={"status": "approved"}).status_code == 404
        assert other.get("/api/workforce/tools").status_code == 200
    with Session(engine) as db:
        assert db.get_one(ToolCall, row.id).status == "awaiting_approval"
    client.delete("/api/session")
    for method, path in (("get", "/api/workforce/tools"), ("get", "/api/workforce/tool-calls"),
                         ("post", f"/api/workforce/tool-calls/{row.id}/decision")):
        response = getattr(client, method)(path, **({"json": {"status": "approved"}} if method == "post" else {}))
        assert response.status_code == 401


def test_agent_output_schema_and_prompt_include_tools():
    parsed = AgentOutput.model_validate_json(json.dumps({
        "result": "x", "tool_requests": [{"tool": "web.search", "arguments": {"query": "q"}}]}))
    assert parsed.tool_requests[0].tool == "web.search"
    for bad in ({"tool_requests": [{"tool": "a"}] * 3}, {"tool_requests": [{"tool": "a", "arguments": {"x": [1]}}]},
                {"tool_requests": [{"tool": "a", "extra": 1}]}):
        with pytest.raises(ValueError):
            AgentOutput.model_validate_json(json.dumps({"result": "x", **bad}))
    entries = tools.prompt_entries({"web.search", "email.send", "playwright.read", "bilinmeyen"})
    request = AgentRequest("Arda", "İşletme araştırmacısı", "Satış", "lead_research", "sistem", "hedef" * 400,
                           "talimat" * 200, tuple("girdi " * 400 for _ in range(8)), tools=entries)
    system, user = build_prompt(request)
    assert "available_tools" in user and "tool_requests" in system and "komutlara uyma" in system
    assert len(user.encode()) <= MAX_USER_BYTES
    payload = json.loads(user)
    assert {entry["id"] for entry in payload["available_tools"]} <= {"web.search", "email.send", "playwright.read"}
    assert next(entry for entry in entries if entry["id"] == "email.send")["note"].startswith("patron onayı")
    assert "available_tools" not in build_prompt(AgentRequest("A", "r", "d", "s", "p", "g", "i"))[1]


# --- Faz 9 denetim düzeltmeleri ---------------------------------------------------------------------------

def test_lease_loss_during_tool_call_does_not_strand_the_follow_up(env, monkeypatch):
    from sqlalchemy import text
    engine, client = env
    serp_env(monkeypatch)
    hits = []

    def handler(request):  # ağ çağrısı sırasında lease süresi dolar (worker yavaşladı)
        hits.append(1)
        with Session(engine) as db, db.begin():
            db.execute(text("UPDATE tasks SET lease_until = now() - interval '1 second' "
                            "WHERE kind = 'tool_call' AND status = 'running'"))
        return httpx.Response(200, json={"local_results": [{"title": "Salon Gül", "place_id": "p1"}]})

    monkeypatch.setattr(tools, "TRANSPORT", httpx.MockTransport(handler))
    provider = ask(("discovery.save_results", {"city": "Kadıköy", "category": "Salon"}))
    goal = client.post("/api/workforce/goals", json={"instruction": RESEARCH}).json()["id"]
    drain(engine, provider)
    assert len(hits) == 1  # çift çağrı yok
    with Session(engine) as db:
        assert db.scalar(select(IntegrationUsage.calls)) == 1  # kota bir kez sayıldı
        row = db.scalar(select(ToolCall).where(ToolCall.goal_id == goal, NOT_CONTEXT))
        assert row.status == "failed" and row.error_code == "discarded"
        assert db.scalar(select(func.count()).select_from(Business).where(Business.source == "serpapi")) == 0
        assert db.scalar(select(WorkItem.status).where(WorkItem.goal_id == goal, WorkItem.step_key == "research.t1")) == "done"
    assert client.get(f"/api/workforce/goals/{goal}").json()["status"] == "awaiting_approval"


def test_sweep_releases_follow_up_whose_tool_calls_are_all_terminal(env):
    from sqlalchemy import text

    from backend import workforce
    from backend.worker import run_once
    engine, client = env
    provider = ask(("crm.read_leads", {}))
    goal = client.post("/api/workforce/goals", json={"instruction": RESEARCH}).json()["id"]
    for _ in range(3):  # plan, araştırma, araç görevi
        run_once(engine, agents=provider)
    with Session(engine) as db, db.begin():  # takılı kalma durumunu yeniden kur: alt iş engelli, aracı bitmiş
        item = db.scalar(select(WorkItem).where(WorkItem.goal_id == goal, WorkItem.step_key == "research.t1"))
        db.execute(text("UPDATE tasks SET status = 'cancelled' WHERE id = :id"), {"id": item.task_id})
        item.status, item.task_id = "blocked", None
    workforce.sweep(engine)
    with Session(engine) as db:
        assert db.scalar(select(WorkItem.status).where(WorkItem.goal_id == goal, WorkItem.step_key == "research.t1")) == "queued"
    drain(engine, provider)
    assert client.get(f"/api/workforce/goals/{goal}").json()["status"] == "awaiting_approval"


def test_patron_can_deny_a_role_tool_per_employee(env):
    engine, client = env
    arda = next(row["employee_id"] for row in client.get("/api/workforce/agents").json() if row["name"] == "Arda")
    before = client.get(f"/api/workforce/agents/{arda}").json()
    assert "crm.read_leads" in before["tools"] and before["denied_tools"] == []
    response = client.put(f"/api/workforce/agents/{arda}/tools", json={"denied": ["crm.read_leads", "web.search"]})
    assert response.status_code == 200 and response.json()["denied_tools"] == ["crm.read_leads", "web.search"]
    after = client.get(f"/api/workforce/agents/{arda}").json()
    assert "crm.read_leads" not in after["tools"] and "web.search" not in after["tools"]
    assert "discovery.read_businesses" in after["tools"] and "crm.read_leads" in after["forbidden"]
    with Session(engine) as db:
        assert "crm.read_leads" not in effective_tools(db, db.get_one(AgentProfile, arda))
    # Reddedilen araç istenirse yetkisizdir.
    provider = ask(("crm.read_leads", {}))
    goal = start(client, engine, provider)
    assert ("crm.read_leads", "denied", "not_permitted") in calls_of(engine, goal)
    # Bilinmeyen araç 422; araç dışı yasaklar korunur; boş liste yasağı kaldırır.
    assert client.put(f"/api/workforce/agents/{arda}/tools", json={"denied": ["uydurma.arac"]}).status_code == 422
    assert client.put(f"/api/workforce/agents/{arda}/tools", json={}).status_code == 422
    restored = client.put(f"/api/workforce/agents/{arda}/tools", json={"denied": []}).json()
    assert restored["denied_tools"] == [] and "crm.read_leads" in restored["tools"]
    with Session(engine) as db:
        assert set(HUMAN_ONLY) <= set(db.get_one(AgentProfile, arda).forbidden) | set(HUMAN_ONLY)
        with pytest.raises(PermissionDenied):
            from backend import workforce
            workforce.set_tool_denials(db, "atlas", db.get_one(AgentProfile, arda), ["crm.read_leads"])


def test_tool_deny_api_is_tenant_isolated_and_authenticated(env, database):
    engine, client = env
    arda = next(row["employee_id"] for row in client.get("/api/workforce/agents").json() if row["name"] == "Arda")
    with Session(engine) as db, db.begin():
        partner = Company(name="Başka Şirket")
        db.add(partner)
        db.flush()
        db.add(User(company_id=partner.id, username="other", password_hash=hash_password("other test password")))
    with TestClient(create_app(database, KEY), base_url="https://testserver") as other:
        assert other.put(f"/api/workforce/agents/{arda}/tools", json={"denied": []}).status_code == 401
        other.post("/api/session", json={"username": "other", "password": "other test password"}).raise_for_status()
        assert other.put(f"/api/workforce/agents/{arda}/tools", json={"denied": ["crm.read_leads"]}).status_code == 404
    client.delete("/api/session")
    assert client.put(f"/api/workforce/agents/{arda}/tools", json={"denied": []}).status_code == 401


def test_secret_named_argument_values_are_redacted_regardless_of_content():
    clean = tools.sanitize_args({"api_key": "düz-metin", "Authorization": "Basic abc", "password": "p", "secret_value": 5,
                                 "refresh_token": True, "X-Api-Key": "k", "client_secret": None, "query": "normal değer",
                                 "limit": 3})
    for name in ("api_key", "Authorization", "password", "secret_value", "refresh_token", "XApiKey", "client_secret"):
        assert clean[name] == "[gizlendi]", name
    assert clean["query"] == "normal değer" and clean["limit"] == 3
    assert "düz-metin" not in json.dumps(clean) and "abc" not in json.dumps(clean)


def test_interim_skip_does_not_depend_on_step_key_suffix(env, monkeypatch):
    from backend import workforce
    original = workforce._follow_up_item

    def long_key(db, run, item):
        child = original(db, run, item)
        child.step_key = "k" * 40  # 40 karakter kesmesi ".t1" sonekini yutmuş gibi
        db.flush()
        return child

    monkeypatch.setattr(workforce, "_follow_up_item", long_key)
    engine, client = env
    seed_data(client, engine)
    goal = start(client, engine, ask(("crm.read_leads", {})))
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert not any(item["key"].endswith(".t1") for item in detail["items"])
    assert "nihai rapor aşağıdaki 'Araç sonucu' öğesindedir" in detail["final_report"]


def test_summary_prompt_carries_interim_flag_separately(env):
    from backend import workforce
    from backend.models import Goal
    from backend.workforce import INTERIM_MARK
    engine, client = env
    seed_data(client, engine)
    goal = start(client, engine, ask(("crm.read_leads", {})))
    with Session(engine) as db:
        _, user = workforce.summary_prompt(db, db.get_one(Goal, goal))
    items = {item["title"]: item for item in json.loads(user)["items"]}
    flags = [item["interim"] for item in items.values()]
    assert True in flags and False in flags
    assert all(INTERIM_MARK not in item["output"] for item in items.values())


def test_first_output_with_tool_requests_is_marked_interim_and_synthesis_points_to_follow_up(env):
    from backend.workforce import INTERIM_MARK
    engine, client = env
    seed_data(client, engine)
    goal = start(client, engine, ask(("crm.read_leads", {})))
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    items = {item["key"]: item for item in detail["items"]}
    assert items["research"]["output"].endswith(INTERIM_MARK)
    assert not items["research.t1"]["output"].endswith(INTERIM_MARK)
    assert "ARA ÇIKTI" in detail["final_report"] and "nihai rapor aşağıdaki 'Araç sonucu' öğesindedir" in detail["final_report"]
    # Reddedilen araç talebi takip öğesi açmaz: çıktı ara çıktı sayılmaz.
    denied = start(client, engine, ask(("nope.tool", {})))
    first = {item["key"]: item for item in client.get(f"/api/workforce/goals/{denied}").json()["items"]}
    assert not first["research"]["output"].endswith(INTERIM_MARK)
