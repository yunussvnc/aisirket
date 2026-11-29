"""Faz 6 çalışan hafızası testleri. Gerçek sağlayıcı çağrısı yoktur (yalnız MockTransport)."""

import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend import memory
from backend.agent_provider import AgentRequest, MockAgentProvider
from backend.agents import PermissionDenied
from backend.api import create_app
from backend.llm_gateway import MAX_USER_BYTES, build_prompt
from backend.models import AgentMemory, Company, Employee, User
from backend.security import hash_password
from backend.seed import seed
from backend.worker import run_once
from test_atlas_llm import Router
from test_llm_gateway import KEY, new_goal, set_budget
from test_workforce import ScriptedProvider, drain, employee_id


@pytest.fixture
def env(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    with TestClient(create_app(database, KEY), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        yield engine, client
    engine.dispose()


def memories_of(engine, name, client, **where):
    employee = employee_id(client, name)
    with Session(engine) as db:
        rows = db.scalars(select(AgentMemory).where(AgentMemory.employee_id == employee).order_by(AgentMemory.id))
        return [row for row in rows if all(getattr(row, key) == value for key, value in where.items())]


def add_rule(client, employee, content="Tüm tekliflerde KDV ayrı gösterilir.", kind="business_rule", **extra):
    return client.post(f"/api/workforce/agents/{employee}/memories", json={"kind": kind, "content": content, **extra})


def test_done_item_stores_one_unverified_mock_task_summary(env):
    engine, client = env
    goal = new_goal(client)
    drain(engine, None)
    rows = memories_of(engine, "Arda", client)
    assert len(rows) == 1
    row = rows[0]
    assert (row.kind, row.source, row.verified, row.consent_confirmed) == ("task_summary", "MOCK", False, False)
    assert row.source_ref.startswith(f"goal:{goal}/item:") and row.goal_id == goal and row.work_item_id
    assert not row.content.startswith("[MOCK]") and len(row.content) <= 1000
    detail = client.get(f"/api/workforce/agents/{employee_id(client, 'Arda')}").json()
    assert (detail["memory_count"], detail["verified_memory_count"]) == (1, 0)
    listed = client.get(f"/api/workforce/agents/{employee_id(client, 'Arda')}/memories").json()
    assert [(m["kind"], m["source"], m["verified"]) for m in listed] == [("task_summary", "MOCK", False)]


def test_approval_verifies_only_non_mock_and_notes_become_atlas_strategy(env):
    engine, client = env
    mixed = new_goal(client)
    drain(engine, ScriptedProvider())
    with Session(engine) as db, db.begin():
        row = db.scalars(select(AgentMemory).where(AgentMemory.goal_id == mixed)).one()
        assert (row.source, row.verified) == ("TEST", False)
        row.source = "MOCK"  # bu hedefin çıktısı MOCK sayılsın
    real = new_goal(client)
    drain(engine, ScriptedProvider())
    for goal, note in ((mixed, None), (real, "Güzel plan")):
        client.post(f"/api/workforce/goals/{goal}/decision", json={"decision": "approved", "note": note}).raise_for_status()
    with Session(engine) as db:
        by_goal = {row.goal_id: row for row in db.scalars(select(AgentMemory).where(AgentMemory.kind == "task_summary"))}
        assert by_goal[mixed].verified is False and by_goal[real].verified is True
        atlas = db.scalar(select(Employee.id).where(Employee.name == "Atlas"))
        strategy = db.scalars(select(AgentMemory).where(AgentMemory.employee_id == atlas,
                                                        AgentMemory.kind == "strategy_success")).all()
        assert len(strategy) == 1 and strategy[0].source == "PATRON" and strategy[0].verified
        assert "Güzel plan" in strategy[0].content and strategy[0].goal_id == real


def test_rejection_adds_failure_for_atlas_and_verifies_nothing(env):
    engine, client = env
    goal = new_goal(client)
    drain(engine, ScriptedProvider())
    client.post(f"/api/workforce/goals/{goal}/decision", json={"decision": "rejected", "note": "Veri yetersiz"}).raise_for_status()
    with Session(engine) as db:
        assert not any(row.verified for row in db.scalars(select(AgentMemory).where(AgentMemory.kind == "task_summary")))
        failure = db.scalars(select(AgentMemory).where(AgentMemory.kind == "strategy_failure")).all()
        assert len(failure) == 1 and failure[0].verified and failure[0].source == "PATRON"
    other = new_goal(client)
    drain(engine, ScriptedProvider())
    client.post(f"/api/workforce/goals/{other}/decision", json={"decision": "approved"}).raise_for_status()
    with Session(engine) as db:  # not yoksa strateji kaydı eklenmez
        assert len(db.scalars(select(AgentMemory).where(AgentMemory.kind == "strategy_success")).all()) == 0


def test_memories_are_injected_with_labels_order_and_limits(env):
    engine, client = env
    arda = employee_id(client, "Arda")
    first = new_goal(client)
    provider = ScriptedProvider()
    drain(engine, provider)
    client.post(f"/api/workforce/goals/{first}/decision", json={"decision": "approved"}).raise_for_status()
    assert add_rule(client, arda, "Rakip fiyatları yalnız resmi sitelerden alınır.", "company_fact").status_code == 201
    second = new_goal(client)
    drain(engine, provider)
    request = provider.calls[-1]
    assert request.employee_name == "Arda" and len(request.memories) == 2
    assert request.memories[0] == "[DOĞRULANMIŞ] Rakip fiyatları yalnız resmi sitelerden alınır."
    assert request.memories[1].startswith("[DOĞRULANMIŞ] ")  # onaylı TEST özeti doğrulandı
    assert second != first
    # Doğrulanmamış gerçek kaynak ve MOCK etiketleri
    with Session(engine) as db:
        row = memory.store(db, company_id=1, employee_id=arda, kind="report", content="Örnek rapor", source="GROQ")
        mock = memory.store(db, company_id=1, employee_id=arda, kind="task_summary", content="Taslak", source="MOCK")
        db.commit()
        assert row and mock
        lines = memory.relevant_memories(db, arda, "rapor")
        assert "[DOĞRULANMAMIŞ · GROQ] Örnek rapor" in lines
        assert "[DOĞRULANMAMIŞ · MOCK] MOCK — doğrulanmamış taslak: Taslak" in lines
    # Üst sınırlar: en çok 8 kayıt, toplam 2000 karakter; doğrulanmış kurallar önce
    for index in range(12):
        add_rule(client, arda, f"Kural {index}: " + "x" * 100).raise_for_status()
    with Session(engine) as db:
        lines = memory.relevant_memories(db, arda, "araştırma")
    assert len(lines) == 8 and all(line.startswith("[DOĞRULANMIŞ]") for line in lines)
    for index in range(12):
        add_rule(client, arda, f"Uzun {index}: " + "y" * 480).raise_for_status()
    with Session(engine) as db:
        lines = memory.relevant_memories(db, arda, "araştırma")
    assert 0 < len(lines) <= 8 and sum(map(len, lines)) <= 2000
    assert all(line.startswith("[DOĞRULANMIŞ]") for line in lines)


def test_mock_provider_reports_memory_use_and_other_employees_do_not_leak(env):
    engine, client = env
    arda = employee_id(client, "Arda")
    add_rule(client, arda).raise_for_status()
    other = next(row["employee_id"] for row in client.get("/api/workforce/agents").json() if row["name"] != "Arda")
    with Session(engine) as db:
        assert memory.relevant_memories(db, other, "x") == ()
    request = AgentRequest("Arda", "Araştırmacı", "Satış", "lead_research", "p", "g", "i",
                           memories=("[DOĞRULANMIŞ] a", "[DOĞRULANMIŞ] b"))
    assert "Kullanılan hafıza kaydı: 2" in MockAgentProvider().run(request).text
    goal = new_goal(client)
    drain(engine, None)
    items = client.get(f"/api/workforce/goals/{goal}").json()["items"]
    assert "Kullanılan hafıza kaydı: 1" in items[0]["output"]


def test_customer_fact_requires_consent(env):
    engine, client = env
    arda = employee_id(client, "Arda")
    assert add_rule(client, arda, "Ayşe Hanım sabah arar.", "customer_fact").status_code == 422
    assert add_rule(client, arda, "Ayşe Hanım sabah arar.", "customer_fact", consent_confirmed=False).status_code == 422
    ok = add_rule(client, arda, "Ayşe Hanım sabah arar.", "customer_fact", consent_confirmed=True)
    assert ok.status_code == 201 and ok.json()["consent_confirmed"] and ok.json()["verified"]
    assert add_rule(client, arda, "x", "task_summary").status_code == 422  # patron yalnız kural/bilgi ekler
    with Session(engine) as db:
        assert "[DOĞRULANMIŞ] Ayşe Hanım sabah arar." in memory.relevant_memories(db, arda, "arama")
        db.add(AgentMemory(company_id=1, employee_id=arda, kind="customer_fact", content="Rızasız", source="SYSTEM"))
        db.commit()
        assert not any("Rızasız" in line for line in memory.relevant_memories(db, arda, "Rızasız"))


@pytest.mark.parametrize("secret", [
    "anahtar sk-abcdef1234567890", "Authorization: Bearer abcdef123456789", "AIzaSyA1234567890abcdef",
    "gsk_abcdef1234567890", "nvapi-abcdef1234567890",
])
def test_key_patterns_are_rejected_and_skipped(env, secret):
    engine, client = env
    arda = employee_id(client, "Arda")
    assert add_rule(client, arda, secret).status_code == 422
    with Session(engine) as db:
        assert memory.store(db, company_id=1, employee_id=arda, kind="report", content=secret, source="GROQ") is None
        assert db.scalars(select(AgentMemory)).all() == []


def test_content_is_cleaned_and_bounded(env):
    engine, client = env
    arda = employee_id(client, "Arda")
    assert add_rule(client, arda, "x" * 1001).status_code == 422
    assert add_rule(client, arda, "   ").status_code == 422
    row = add_rule(client, arda, "satır1\x00\x07\nsatır2\t\x1b[31m").json()
    assert "\x00" not in row["content"] and "\x07" not in row["content"] and "\x1b" not in row["content"]
    assert row["content"].startswith("satır1 satır2")


def test_patron_only_tenant_isolation_and_auth(env, database):
    engine, client = env
    arda = employee_id(client, "Arda")
    row = add_rule(client, arda).json()
    with Session(engine) as db:
        for actor in ("atlas", "arda", "agent"):
            with pytest.raises(PermissionDenied):
                memory.add_patron_memory(db, actor, db.get_one(Employee, arda), "business_rule", "x")
            with pytest.raises(PermissionDenied):
                memory.archive_memory(db, actor, db.get_one(AgentMemory, row["id"]))
    with Session(engine) as db, db.begin():
        partner = Company(name="Başka Şirket")
        db.add(partner)
        db.flush()
        db.add(User(company_id=partner.id, username="other", password_hash=hash_password("other test password")))
    with TestClient(create_app(database, KEY), base_url="https://testserver") as other:
        other.post("/api/session", json={"username": "other", "password": "other test password"}).raise_for_status()
        assert other.get(f"/api/workforce/agents/{arda}/memories").status_code == 404
        assert add_rule(other, arda).status_code == 404
        assert other.delete(f"/api/workforce/agents/{arda}/memories/{row['id']}").status_code == 404
    assert client.delete(f"/api/workforce/agents/{arda}/memories/999999").status_code == 404
    client.delete("/api/session")
    assert client.get(f"/api/workforce/agents/{arda}/memories").status_code == 401
    assert add_rule(client, arda).status_code == 401
    assert client.delete(f"/api/workforce/agents/{arda}/memories/{row['id']}").status_code == 401


def test_soft_delete_hides_memory_everywhere(env):
    engine, client = env
    arda = employee_id(client, "Arda")
    row = add_rule(client, arda).json()
    assert client.get(f"/api/workforce/agents/{arda}").json()["memory_count"] == 1
    assert client.delete(f"/api/workforce/agents/{arda}/memories/{row['id']}").json() == {"archived": True}
    assert client.get(f"/api/workforce/agents/{arda}/memories").json() == []
    detail = client.get(f"/api/workforce/agents/{arda}").json()
    assert (detail["memory_count"], detail["verified_memory_count"]) == (0, 0)
    with Session(engine) as db:
        assert db.get_one(AgentMemory, row["id"]).archived  # fiziksel silme yok
        assert memory.relevant_memories(db, arda, "KDV") == ()


def test_expired_memories_are_ignored(env):
    engine, client = env
    arda = employee_id(client, "Arda")
    with Session(engine) as db, db.begin():
        memory.store(db, company_id=1, employee_id=arda, kind="business_rule", content="Eski kural", source="PATRON",
                     verified=True, expires_at=datetime.now(UTC) - timedelta(days=1))
        memory.store(db, company_id=1, employee_id=arda, kind="business_rule", content="Geçerli kural", source="PATRON",
                     verified=True, expires_at=datetime.now(UTC) + timedelta(days=1))
    with Session(engine) as db:
        assert memory.relevant_memories(db, arda, "kural") == ("[DOĞRULANMIŞ] Geçerli kural",)
    assert client.get(f"/api/workforce/agents/{arda}").json()["memory_count"] == 1


def test_prune_archives_oldest_unverified_summaries_only(env):
    engine, client = env
    arda = employee_id(client, "Arda")
    base = datetime.now(UTC) - timedelta(hours=10)
    with Session(engine) as db, db.begin():
        for index in range(6):
            db.add(AgentMemory(company_id=1, employee_id=arda, kind="task_summary", content=f"özet {index}",
                               source="MOCK", created_at=base + timedelta(minutes=index)))
        db.add(AgentMemory(company_id=1, employee_id=arda, kind="task_summary", content="doğrulanmış özet",
                           source="TEST", verified=True, created_at=base - timedelta(hours=1)))
        db.add(AgentMemory(company_id=1, employee_id=arda, kind="business_rule", content="kural", source="PATRON",
                           verified=True, created_at=base - timedelta(hours=2)))
    with Session(engine) as db, db.begin():
        assert memory.prune_memories(db, 1, keep_per_employee=4) == 4
    with Session(engine) as db:
        live = [row.content for row in db.scalars(select(AgentMemory).where(AgentMemory.archived.is_(False)))]
    assert sorted(live) == ["doğrulanmış özet", "kural", "özet 4", "özet 5"]


def test_atlas_plan_prompt_gets_only_verified_rules(env):
    engine, client = env
    set_budget(engine)
    atlas = employee_id(client, "Atlas")
    add_rule(client, atlas, "Hiçbir teklif patron onayı olmadan gönderilmez.").raise_for_status()
    add_rule(client, atlas, "Şirket yalnız Kadıköy'de hizmet verir.", "company_fact").raise_for_status()
    with Session(engine) as db, db.begin():
        memory.store(db, company_id=1, employee_id=atlas, kind="business_rule", content="Doğrulanmamış kural",
                     source="GROQ")
        memory.store(db, company_id=1, employee_id=atlas, kind="strategy_success", content="Strateji", source="PATRON",
                     verified=True)
    router = Router()
    new_goal(client)
    assert run_once(engine, agents=router.provider())
    prompt = json.loads(json.loads(router.requests[0].content)["messages"][1]["content"])
    assert sorted(prompt["memories"]) == ["Hiçbir teklif patron onayı olmadan gönderilmez.",
                                           "Şirket yalnız Kadıköy'de hizmet verir."]


def test_plan_prompt_has_no_memories_key_without_rules(env):
    engine, client = env
    set_budget(engine)
    router = Router()
    new_goal(client)
    assert run_once(engine, agents=router.provider())
    assert "memories" not in json.loads(json.loads(router.requests[0].content)["messages"][1]["content"])


def test_gateway_agent_prompt_includes_memories_and_keeps_byte_cap(env):
    memories = tuple(f"[DOĞRULANMIŞ] {index} " + "ş" * 240 for index in range(8))
    small = AgentRequest("Arda", "Araştırmacı", "Satış", "lead_research", "p", "g", "i", memories=memories)
    system, user = build_prompt(small)
    assert json.loads(user)["memories"] == list(memories) and "memories" in system
    assert "memories" not in json.loads(build_prompt(AgentRequest("A", "r", "d", "s", "p", "g", "i"))[1])
    # Çok büyük girdi + çok hafıza: sınır korunur, önce hafıza kısaltılır
    big = AgentRequest("Arda", "Araştırmacı", "Satış", "lead_research", "p", "g" * 3000, "i" * 3000,
                       tuple("ş" * 3000 for _ in range(12)), memories=memories)
    system, user = build_prompt(big)
    payload = json.loads(user)
    assert len(user.encode()) <= MAX_USER_BYTES
    assert len(payload.get("memories", [])) < 8 and len(payload["inputs"]) == 8
    # Hafıza sığmadığında tamamen düşer ve eski daraltma davranışı sürer
    huge = AgentRequest("A", "r", "d", "s", "p", "g" * 3000, "i" * 3000, tuple("ş" * 3000 for _ in range(12)),
                        memories=tuple("ş" * 250 for _ in range(8)))
    assert len(build_prompt(huge)[1].encode()) <= MAX_USER_BYTES
