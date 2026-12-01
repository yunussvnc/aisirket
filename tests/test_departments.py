"""Departman veri bağlamı (Faz 3) testleri: gerçek kayıtlara dayalı çıktı, yetki, sınır, kiracı yalıtımı. Ağ yok."""

import json
import re

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend import department_data, tools
from backend.agent_provider import AgentRequest, MemoryLine
from backend.agents import effective_tools
from backend.api import create_app
from backend.llm_gateway import MAX_USER_BYTES, GatewayAgentProvider, LlmGateway, build_prompt, parse_ai_config
from backend.models import (
    AgentProfile, Budget, Business, Company, ConversationMessage, Employee, FinanceEntry, Lead, Opportunity, ToolCall,
)
from backend.seed import seed
from test_llm_gateway import KEY, completion, set_budget, values
from test_workforce import SCENARIO, drain, employee_id

GOAL = ("Kadıköy müşteri araştırma, web sitesi, kampanya, teklif, fiyat, destek talebi ve freelance ilan planı hazırla")
STAFF = ("Bora", "Kerem", "İrem", "Ayşe", "Elif")  # pasif çalışanlar yalnız açık patron isteğiyle etkinleşir


@pytest.fixture
def env(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    with TestClient(create_app(database, KEY), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        yield engine, client
    engine.dispose()


def activate(client, *names):
    for name in names:
        client.put(f"/api/workforce/agents/{employee_id(client, name)}/active", json={"active": True}).raise_for_status()


def company_id(engine):
    with Session(engine) as db:
        return db.scalar(select(Company.id).where(Company.name == "AI Company OS"))


def seed_records(engine):
    """Gerçek kayıtlar: 3 işletme (+ aday), opt-out bir işletme, 1 fırsat, 2 konuşma mesajı, finans."""
    company = company_id(engine)
    names = {}
    with Session(engine) as db, db.begin():
        specs = [("Salon Gül", "Kadıköy", "Güzellik salonu", 90, "https://salongul.example", "no_https"),
                 ("Kuaför Elmas", "Kadıköy", "Kuaför", 70, "", "no_website"),
                 ("Kafe Nar", "Moda", "Kafe", 40, "https://kafenar.example", "slow_mobile")]
        for (name, city, category, score, website, code), phone in zip(specs, ("0532 123 45 67", "0216 345 67 89", ""), strict=True):
            business = Business(company_id=company, source="manual", data={
                "name": name, "city": city, "category": category, "score": score, "website": website, "phone": phone,
                "findings": [{"code": code, "evidence": f"{name} bulgu kanıtı"}]})
            db.add(business)
            db.flush()
            db.add(Lead(business_id=business.id, status="discovered"))
            names[name] = business.id
        quiet = Business(company_id=company, source="manual", data={"name": "Vazgeçen Dükkan", "city": "Kadıköy",
                                                                    "category": "Dükkan", "score": 99})
        db.add(quiet)
        db.flush()
        out = Lead(business_id=quiet.id, status="opted_out")
        db.add(out)
        db.flush()
        lead_ids = list(db.scalars(select(Lead.id).where(Lead.business_id.in_(names.values())).order_by(Lead.id)))
        db.add(ConversationMessage(lead_id=lead_ids[0], body="Fiyat bilgisi alabilir miyim? ayse@ornek.com 0532 123 45 67",
                                   state="received"))
        db.add(ConversationMessage(lead_id=lead_ids[1], body="Randevu için dönüş bekliyorum", state="received"))
        db.add(ConversationMessage(lead_id=out.id, body="Bana yazmayın", state="received"))
        db.add(Opportunity(company_id=company, title="Freelance restoran QR menü projesi",
                           source_url="https://ilan.example/qr-menu", skills=["React", "QR"]))
        db.add(Budget(company_id=company, limit_kurus=500_000))
        db.add(FinanceEntry(company_id=company, reference="gider-1", amount_kurus=12_500, kind="expense"))
    return names


def run_goal(engine, client, instruction=GOAL, **extra):
    activate(client, *STAFF)
    goal = client.post("/api/workforce/goals", json={"instruction": instruction, **extra}).json()["id"]
    drain(engine)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    return {item["key"]: item for item in detail["items"]}, detail


def line_of(output, tool_id):
    return next((line for line in output.splitlines() if f"[VERİ · {tool_id}]" in line), None)


def test_six_departments_ground_outputs_in_real_records(env):
    engine, client = env
    names = seed_records(engine)
    items, detail = run_goal(engine, client)
    assert set(items) >= {"research", "tech", "campaign", "proposal", "pricing", "support", "freelance"}
    assert all(item["status"] == "done" and item["output"].startswith("[MOCK]") for item in items.values())
    assert detail["status"] == "awaiting_approval"
    # Satış: gerçek işletmeler puan sırasıyla, opt-out olan hariç.
    research = items["research"]["output"]
    top = line_of(research, "discovery.read_businesses")
    listed = [re.sub(r"^id \d+ ", "", part.split(" (")[0]) for part in top.split("puana göre ilk 3: ")[1].split("; ")]
    assert listed == ["Salon Gül", "Kuaför Elmas", "Kafe Nar"] and "Vazgeçen" not in research
    assert "Kadıköy, Güzellik salonu, puan 90, kaynak manual" in top
    assert "CRM'de 4 aday (durumlar: discovered=3, opted_out=1)" in line_of(research, "crm.read_leads") and "Kullanılan kayıtlı veri:" in research
    # Yazılım: web adresleri ve bulgular.
    tech = line_of(items["tech"]["output"], "discovery.read_businesses")
    assert "web https://salongul.example" in tech and "web yok" in tech and "no_https: Salon Gül bulgu kanıtı" in tech
    # Pazarlama (kampanya + teklif): işletmeler ve katalog.
    assert "Kafe Nar" in items["campaign"]["output"] and "Dijital menü (menu) asgari 5,000.00 TL" in items["campaign"]["output"]
    proposal = items["proposal"]["output"]
    assert "CRM'de 4 aday" in proposal and "Kurumsal web sitesi (site) asgari 9,000.00 TL" in proposal
    # Finans: katalog fiyatları, finans özeti ve bugünkü AI kullanımı.
    pricing = items["pricing"]["output"]
    assert "Teknik SEO iyileştirmesi (seo) asgari 3,500.00 TL" in pricing and "limit 5,000.00 TL" in pricing
    assert "harcanan 125.00 TL" in pricing and "[VERİ · finance.api_usage]" in pricing
    # Müşteri hizmetleri: gerçek mesaj sayıları; kişisel veri gizli; opt-out hariç.
    support = line_of(items["support"]["output"], "support.read_conversations")
    assert "2 adayla 2 mesaj" in support and "Bana yazmayın" not in support
    assert "ayse@ornek.com" not in support and "532 123" not in support and "[gizlendi]" in support
    # Freelance: gerçek fırsat.
    assert "Freelance restoran QR menü projesi" in items["freelance"]["output"]
    # Hiçbir çıktı kayıtsız işletme adı içermez.
    allowed = set(names) | {"Salon Gül", "Kuaför Elmas", "Kafe Nar"}
    for item in items.values():
        data = line_of(item["output"], "discovery.read_businesses")
        if data:
            body = data.split(": ", 1)[1] if "puana göre" not in data else data.split("puana göre ilk 3: ")[1]
            assert {re.sub(r"^id \d+ ", "", part.split(" (")[0]) for part in body.split("; ")} <= allowed
    # Bağlam çekimleri done/SYSTEM kaydı olarak yazılır ve araç sınırına sayılmaz.
    with Session(engine) as db:
        rows = list(db.scalars(select(ToolCall).where(ToolCall.goal_id == detail["id"])))
        assert rows and all(row.source == "SYSTEM" and row.status == "done" and row.arguments == {"context": True} for row in rows)
        assert {row.tool for row in rows} >= {"crm.read_leads", "discovery.read_businesses", "sales.read_catalog",
                                              "finance.read_summary", "finance.api_usage", "support.read_conversations",
                                              "opportunities.read"}
    assert detail["tool_usage"]["tool_calls"] == 0 and client.get("/api/workforce/tool-calls").json() == []
    assert len(client.get("/api/workforce/tool-calls?context=true").json()) == len(rows)


def test_empty_company_states_absence_explicitly_and_never_invents(env):
    engine, client = env
    items, _ = run_goal(engine, client)
    assert "CRM'de kayıt yok" in items["research"]["output"]
    assert "Keşfedilmiş işletme kaydı yok" in items["research"]["output"] and "Kullanılan kayıtlı veri: 0 kayıt" in items["research"]["output"]
    assert "Keşfedilmiş işletme kaydı yok" in items["tech"]["output"]
    assert "Müşteri görüşmesi kaydı yok" in items["support"]["output"]
    assert "İş fırsatı kaydı yok" in items["freelance"]["output"]
    assert "Finans kaydı yok" in items["pricing"]["output"] and "AI/API kullanımı kaydı yok" in items["pricing"]["output"] \
        or "AI/API kullanımı" in items["pricing"]["output"]
    assert "Dijital menü (menu) asgari 5,000.00 TL" in items["pricing"]["output"]  # katalog gerçek ve sabit
    for item in items.values():
        assert not re.search(r"Salon|Kuaför|Kafe", item["output"])


def test_denied_tool_gives_no_data_and_is_recorded(env):
    engine, client = env
    seed_records(engine)
    arda = employee_id(client, "Arda")
    assert client.put(f"/api/workforce/agents/{arda}/tools", json={"denied": ["discovery.read_businesses"]}).status_code == 200
    items, detail = run_goal(engine, client, "Müşteri araştırması yap")
    research = items["research"]["output"]
    assert "[VERİ · discovery.read_businesses]" not in research and "puana göre" not in research
    assert "CRM'de 4 aday" in research  # izinli kaynak yine verilir
    with Session(engine) as db:
        rows = {(row.tool, row.status, row.error_code) for row in db.scalars(select(ToolCall).where(ToolCall.goal_id == detail["id"]))}
        assert ("discovery.read_businesses", "denied", "not_permitted") in rows and ("crm.read_leads", "done", None) in rows
        assert not any(tool == "discovery.read_businesses" and status == "done" for tool, status, _ in rows)
        assert all(row.arguments == {"context": True} for row in db.scalars(select(ToolCall).where(ToolCall.goal_id == detail["id"])))
    # Reddedilen bağlam satırları da işaretle ayrılır: varsayılan listede, sayaçlarda ve hedef kullanımında yoktur.
    assert client.get("/api/workforce/tool-calls").json() == []
    assert any(row["status"] == "denied" for row in client.get("/api/workforce/tool-calls?context=true").json())
    assert detail["tool_usage"] == {"tool_calls": 0, "denied": 0, "pending_approvals": 0}
    assert all(row["tool_calls_today"] == 0 for row in client.get("/api/workforce/office").json()["employees"])


def test_context_is_bounded_and_marks_truncation(env):
    engine, client = env
    client.get("/api/workforce/agents")  # ajan profillerini oluşturur
    company = company_id(engine)
    with Session(engine) as db, db.begin():
        for index in range(60):
            business = Business(company_id=company, source="manual", data={
                "name": f"Uzun Adlı Örnek İşletme Numara {index} " + "x" * 40, "city": "Kadıköy", "category": "Kafe ve restoran",
                "score": index, "website": f"https://ornek{index}.example/" + "y" * 40, "phone": "0532 123 45 67",
                "findings": [{"code": "no_https", "evidence": "e" * 60}, {"code": "slow", "evidence": "f" * 60}]})
            db.add(business)
            db.flush()
            db.add(Lead(business_id=business.id))
        for index in range(30):
            db.add(Opportunity(company_id=company, title=f"Fırsat {index} " + "z" * 100,
                               source_url=f"https://ilan.example/{index}", skills=["a", "b"]))
    with Session(engine) as db:
        arda = db.scalar(select(Employee).where(Employee.name == "Arda"))
        profile = db.get_one(AgentProfile, arda.id)
        for skill in ("lead_research", "tech_analysis", "pricing", "support", "freelance_research", "campaign"):
            employee = arda if skill != "freelance_research" else db.scalar(select(Employee).where(Employee.name == "Deniz"))
            gathered = department_data.gather(db, employee, db.get_one(AgentProfile, employee.id), skill)
            assert sum(len(entry.summary) for entry in gathered.entries) <= department_data.MAX_CONTEXT_CHARS, (skill, [(e.tool, len(e.summary)) for e in gathered.entries])
        entries = department_data.gather(db, arda, profile, "lead_research").entries
        top = next(entry for entry in entries if entry.tool == "discovery.read_businesses")
        assert "60 işletme kayıtlı" in top.summary and "gösterildi" in top.summary and top.count == 60
        assert top.summary.index("Numara 59") < top.summary.index("Numara 58")  # puana göre sıralı
        assert "Numara 0 " not in top.summary  # düşük puanlılar sınırda dışarıda kalır
    items, _ = run_goal(engine, client, "Müşteri araştırması yap")
    assert len(items["research"]["output"]) <= 4000


def test_other_company_records_never_appear(env):
    engine, client = env
    seed_records(engine)
    with Session(engine) as db, db.begin():
        other = Company(name="Başka Şirket")
        db.add(other)
        db.flush()
        business = Business(company_id=other.id, source="manual", data={"name": "Gizli Rakip Ltd", "city": "Ankara",
                                                                        "category": "Kafe", "score": 100,
                                                                        "website": "https://gizli.example"})
        db.add(business)
        db.flush()
        lead = Lead(business_id=business.id)
        db.add(lead)
        db.flush()
        db.add(ConversationMessage(lead_id=lead.id, body="Gizli müşteri yazışması", state="received"))
        db.add(Opportunity(company_id=other.id, title="Gizli ilan", source_url="https://gizli.example/ilan", skills=["x"]))
        db.add(Budget(company_id=other.id, limit_kurus=999_999_999))
    items, detail = run_goal(engine, client)
    blob = json.dumps([item["output"] for item in items.values()], ensure_ascii=False) + (detail["final_report"] or "")
    for secret in ("Gizli Rakip", "Gizli müşteri", "Gizli ilan", "gizli.example", "9,999,999.99", "Ankara"):
        assert secret not in blob, secret
    assert "CRM'de 4 aday" in blob  # yalnız kendi şirketinin kayıtları


def test_gateway_payload_carries_company_data_within_byte_cap(env):
    engine, client = env
    set_budget(engine)
    seed_records(engine)
    seen = []

    def handler(request):
        seen.append(json.loads(request.content))
        return httpx.Response(200, json=completion(json.dumps(
            {"result": "Kayıtlı verilere dayalı taslak.", "data_gaps": [], "help_requests": []}), 800, 200))

    provider = GatewayAgentProvider(LlmGateway(parse_ai_config(values()), httpx.MockTransport(handler)))
    client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap"}).raise_for_status()
    drain(engine, provider)
    payloads = [json.loads(body["messages"][1]["content"]) for body in seen if "company_data" in body["messages"][1]["content"]]
    assert payloads, "company_data bulunamadı"
    data = payloads[0]["company_data"]
    assert {entry["tool"] for entry in data} == {"crm.read_leads", "discovery.read_businesses"}
    assert all(set(entry) == {"tool", "summary", "count"} and entry["summary"].startswith("[VERİ · ") for entry in data)
    assert "Salon Gül" in json.dumps(data, ensure_ascii=False)
    system = next(body["messages"][0]["content"] for body in seen if "company_data" in body["messages"][1]["content"])
    assert "company_data" in system and "kayıt yok" in system
    # Bayt sınırı: önce hafıza, sonra girdiler/veri kısalır; talimat korunur.
    huge = tuple({"tool": "discovery.read_businesses", "summary": "ş" * 900, "count": "20"} for _ in range(4))
    request = AgentRequest("A", "r", "Satış", "lead_research", "p", "g" * 3000, "KORUNAN TALİMAT " + "i" * 3000,
                           tuple("ğ" * 3000 for _ in range(12)),
                           memories=tuple(MemoryLine("[DOĞRULANMIŞ]", "business_rule", "m" * 250) for _ in range(8)),
                           data_context=huge)
    _, user = build_prompt(request)
    payload = json.loads(user)
    assert len(user.encode()) <= MAX_USER_BYTES and payload["instruction"].startswith("KORUNAN TALİMAT")
    assert "memories" not in payload or len(payload["memories"]) < 8
    small = AgentRequest("A", "r", "Satış", "lead_research", "p", "g", "i", memories=request.memories, data_context=huge[:1])
    kept = json.loads(build_prompt(small)[1])
    assert len(kept["company_data"]) == 1 and len(kept["memories"]) == 8  # sığıyorsa hepsi korunur
    assert "company_data" not in json.loads(build_prompt(AgentRequest("A", "r", "d", "s", "p", "g", "i"))[1])


def test_kadikoy_scenario_pricing_item_shows_real_catalog_prices(env):
    engine, client = env
    activate(client, "Elif", "İrem")
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO}).json()["id"]
    drain(engine)
    items = {item["key"]: item for item in client.get(f"/api/workforce/goals/{goal}").json()["items"]}
    pricing = items["pricing"]["output"]
    assert items["pricing"]["employee"] == "İrem" and pricing.startswith("[MOCK]")
    for price in ("5,000.00 TL", "9,000.00 TL", "3,500.00 TL"):
        assert price in pricing
    assert "Finans kaydı yok" in pricing and "Kullanılan kayıtlı veri:" in pricing
    assert "CRM'de kayıt yok" in items["research"]["output"]


def test_create_lead_draft_is_internal_scoped_and_external_actions_stay_approval_only(env):
    engine, client = env
    client.get("/api/workforce/agents")  # ajan profillerini oluşturur
    names = seed_records(engine)
    with Session(engine) as db, db.begin():
        other = Company(name="Başka Şirket")
        db.add(other)
        db.flush()
        foreign = Business(company_id=other.id, source="manual", data={"name": "Yabancı"})
        db.add(foreign)
        db.flush()
        foreign_id = foreign.id
        fresh = Business(company_id=company_id(engine), source="manual", data={"name": "Yeni Aday Kafe"})
        db.add(fresh)
        db.flush()
        fresh_id = fresh.id
        arda = db.scalar(select(Employee).where(Employee.name == "Arda"))
        ctx = tools.Context(arda.company_id, arda.id, None, None)
        tool = tools.REGISTRY["crm.create_lead_draft"]
        assert tool.access == "write" and tool.provider == "internal" and not tool.requires_approval
        done = tools.apply(db, ctx, tool, tools.LeadDraftArgs(business_id=fresh_id), None)
        assert done.status == "done" and "taslağı" in done.summary and "iletişim kurulmadı" in done.summary
        again = tools.apply(db, ctx, tool, tools.LeadDraftArgs(business_id=fresh_id), None)
        assert "zaten CRM'de" in again.summary
        assert db.scalar(select(Lead.id).where(Lead.business_id == fresh_id)) is not None
        assert len(list(db.scalars(select(Lead).where(Lead.business_id == fresh_id)))) == 1
        known = tools.apply(db, ctx, tool, tools.LeadDraftArgs(business_id=names["Salon Gül"]), None)
        assert "zaten CRM'de" in known.summary
        missing = tools.apply(db, ctx, tool, tools.LeadDraftArgs(business_id=foreign_id), None)  # başka şirketin işletmesi
        assert missing.status == "failed" and missing.error_code == "not_found"
        assert db.scalar(select(Lead.id).where(Lead.business_id == foreign_id)) is None
        kerem = db.scalar(select(Employee).where(Employee.name == "Kerem"))
        assert "crm.create_lead_draft" not in effective_tools(db, db.get_one(AgentProfile, kerem.id))
        assert "crm.create_lead_draft" in effective_tools(db, db.get_one(AgentProfile, arda.id))
    # Harici işlemler yalnız onay isteği oluşturur; hiçbiri doğrudan yürütülmez.
    for tool_id in ("email.send", "whatsapp.send", "crm.contact_customer", "ads.publish", "purchase.create",
                    "application.submit"):
        assert tools.REGISTRY[tool_id].requires_approval and not tools.REGISTRY[tool_id].executes
    assert tools.validate_args(tools.REGISTRY["crm.create_lead_draft"], {"business_id": 1, "x": 2}) is None


def test_opportunities_read_matches_given_skills_without_inventing_scores(env):
    engine, client = env
    seed_records(engine)
    with Session(engine) as db, db.begin():
        deniz = db.scalar(select(Employee).where(Employee.name == "Deniz"))
        ctx = tools.Context(deniz.company_id, deniz.id, None, None)
        tool = tools.REGISTRY["opportunities.read"]
        plain = tools.apply(db, ctx, tool, tools.OpportunityArgs(), None)
        assert "uyum" not in plain.summary
        matched = tools.apply(db, ctx, tool, tools.OpportunityArgs(skills="React, Python"), None)
        record = json.loads(matched.summary)["kayitlar"][0]
        assert record["uyum"]["puan"] == 50 and record["uyum"]["eksik"] == ["QR"]


def test_new_read_tools_return_real_internal_data(env):
    engine, client = env
    seed_records(engine)
    with Session(engine) as db, db.begin():
        arda = db.scalar(select(Employee).where(Employee.name == "Arda"))
        ctx = tools.Context(arda.company_id, arda.id, None, None)
        catalog = tools.apply(db, ctx, tools.REGISTRY["sales.read_catalog"], tools.NoArgs(), None)
        assert json.loads(catalog.summary)["kayit_sayisi"] == 3 and "Dijital menü" in catalog.summary
        usage = tools.apply(db, ctx, tools.REGISTRY["finance.api_usage"], tools.NoArgs(), None)
        assert "AI/API kullanımı" in usage.summary
        convo = tools.apply(db, ctx, tools.REGISTRY["support.read_conversations"], tools.LimitArgs(), None)
        assert "2 adayla 2 mesaj" in convo.summary and "Bana yazmayın" not in convo.summary
        assert all(tools.REGISTRY[tool_id].access == "read" and tools.REGISTRY[tool_id].provider == "internal"
                   for tool_id in ("sales.read_catalog", "finance.api_usage", "support.read_conversations"))


def test_agents_cannot_forge_the_context_marker():
    from backend import tools
    assert tools.sanitize_args({"context": True, "query": "x"}) == {"query": "x"}


def test_business_summary_carries_ids_and_web_only_when_allowed(env):
    from backend.llm_gateway import DATA_RULE
    engine, _ = env
    names = seed_records(engine)
    company = company_id(engine)
    with Session(engine) as db:
        plain, _ = department_data.businesses_summary(db, company, 2000, False)
        web, _ = department_data.businesses_summary(db, company, 2000, True)
    for name, business_id in names.items():
        assert f"id {business_id} {name} (" in plain
    assert "web https://" not in plain and "web https://salongul.example" in web
    assert "business_id" in DATA_RULE and "web.audit_site" in DATA_RULE


def test_business_summary_shows_phone_status_not_number(env):
    engine, _ = env
    names = seed_records(engine)
    company = company_id(engine)
    with Session(engine) as db:
        plain, _ = department_data.businesses_summary(db, company, 2000, False)
        withphone, _ = department_data.businesses_summary(db, company, 2000, False, True)
    assert "tel:" not in plain
    assert f"id {names['Salon Gül']} Salon Gül (" in withphone
    assert withphone.count("tel: cep") == 1 and withphone.count("tel: sabit") == 1 and withphone.count("tel: yok") == 1
    assert "0532" not in withphone and "123 45 67" not in withphone and "0216" not in withphone
