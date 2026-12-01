"""Otonom iş gücü entegrasyon testleri. Gerçek sağlayıcı çağrısı yoktur."""

import logging
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, update
from sqlalchemy.orm import Session

from backend.agent_provider import AgentRequest, AgentResult, HelpRequest
from backend.agents import HUMAN_ONLY, PermissionDenied, can_use, require_human
from backend.api import create_app
from backend.models import (
    AgentMessage, AgentProfile, AgentRun, Company, Employee, GoalRun, Task, User, WorkItem,
)
from backend.security import hash_password
from backend.seed import seed
from backend.worker import run_once
from backend import workforce

SCENARIO = ("Kadıköy'deki güzellik salonlarına WhatsApp asistanı, randevu otomasyonu ve web sitesi hizmeti "
            "satmak için müşteri araştırma ve teklif hazırlama planı oluştur.")
KEY = "integration-test-key-" * 3


def drain(engine, provider=None, limit=60):
    for _ in range(limit):
        if not run_once(engine, agents=provider):
            return
    raise AssertionError("Kuyruk sınırlı adımda boşalmadı (olası döngü)")


@pytest.fixture
def env(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    app = create_app(database, KEY)
    with TestClient(app, base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        yield engine, client
    engine.dispose()


def employee_id(client, name):
    return next(row["employee_id"] for row in client.get("/api/workforce/agents").json() if row["name"] == name)


def test_agent_identity_and_permissions(env):
    engine, client = env
    agents = client.get("/api/workforce/agents").json()
    assert len(agents) == 25
    assert len({row["system_prompt"] for row in agents}) == 25
    assert sum(row["active"] for row in agents) == 5  # pasifler otomatik etkinleşmez
    for row in agents:
        assert row["name"] in row["system_prompt"]
        assert set(HUMAN_ONLY) <= set(row["forbidden"])
        assert not set(row["tools"]) & HUMAN_ONLY
        assert row["daily_token_limit"] > 0 and row["responsibilities"] and row["skills"]
    atlas = next(row for row in agents if row["name"] == "Atlas")
    assert {"planning", "synthesis"} <= set(atlas["skills"]) and "tasks:assign" in atlas["tools"]
    with Session(engine) as db:
        profile = db.get_one(AgentProfile, atlas["employee_id"])
        assert can_use(profile, "tasks:plan") and not can_use(profile, "budgets:write")
    for action in sorted(HUMAN_ONLY):
        with pytest.raises(PermissionDenied):
            require_human("atlas", action)
    # Profil oluşturma idempotent ve patron ayarlarını ezmez.
    client.put(f"/api/workforce/agents/{atlas['employee_id']}/budget", json={"daily_token_limit": 123}).raise_for_status()
    assert client.get(f"/api/workforce/agents/{atlas['employee_id']}").json()["daily_token_limit"] == 123


def test_atlas_cannot_decide_or_change_budgets(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": "Destek taleplerini sınıflandır"}).json()["id"]
    with Session(engine) as db, db.begin():
        run = db.get_one(GoalRun, goal)
        run.status = "awaiting_approval"
        profile = db.scalars(select(AgentProfile)).first()
        employee = db.scalars(select(Employee)).first()
        with pytest.raises(PermissionDenied):
            workforce.decide(db, "atlas", run, "approved", None)
        with pytest.raises(PermissionDenied):
            workforce.set_daily_budget(db, "atlas", profile, 10**6)
        with pytest.raises(PermissionDenied):
            workforce.set_active(db, "atlas", employee, True)


def test_end_to_end_mock_scenario(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO}).json()["id"]
    drain(engine)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    items = {item["key"]: item for item in detail["items"]}
    assert set(items) == {"research", "tech", "proposal", "pricing"}
    assert detail["plan_source"] == "MOCK"
    assert items["research"]["employee"] == "Arda" and items["research"]["department"] == "Satış"
    assert items["tech"]["employee"] == "Mert" and items["tech"]["department"] == "Yazılım ve Ürün"
    assert items["research"]["status"] == items["tech"]["status"] == "done"
    # Pazarlama ve Finans'ta etkin çalışan yok: uydurma atama yerine patron kararı beklenir.
    assert items["proposal"]["status"] == items["pricing"]["status"] == "unstaffed"
    assert detail["status"] == "needs_staffing"
    assert set(items["proposal"]["depends_on"]) == {items["research"]["id"], items["tech"]["id"]}
    messages = client.get(f"/api/workforce/goals/{goal}/messages").json()
    assert sum(row["kind"] == "escalation" for row in messages) == 2
    assert not client.get(f"/api/workforce/agents/{employee_id(client, 'Elif')}").json()["active"]

    for name in ("Elif", "İrem"):
        client.put(f"/api/workforce/agents/{employee_id(client, name)}/active", json={"active": True}).raise_for_status()
    drain(engine)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    items = {item["key"]: item for item in detail["items"]}
    assert items["proposal"]["employee"] == "Elif" and items["pricing"]["employee"] == "İrem"
    assert all(item["status"] == "done" and item["output_source"] == "MOCK" for item in items.values())
    assert "Arda" in items["proposal"]["output"] and "Mert" in items["proposal"]["output"]
    assert all(item["output"].startswith("[MOCK]") and not item["verified"] for item in items.values())
    assert all(item["review_status"] == "accepted" for item in items.values())
    assert detail["status"] == "awaiting_approval"
    assert "MOCK UYARISI" in detail["final_report"] and "Gerçek müşteri araştırması yapılmamıştır" in detail["final_report"]
    assert detail["usage"] == {"agent_calls": 4, "messages": detail["usage"]["messages"], "tokens_used": 0, "tokens_reserved": 0}
    messages = client.get(f"/api/workforce/goals/{goal}/messages").json()
    kinds = [row["kind"] for row in messages]
    assert {"assignment", "result", "report", "escalation"} <= set(kinds)
    shares = {(row["sender"], row["recipient"]) for row in messages if row["kind"] == "result"}
    assert {("Arda", "Elif"), ("Mert", "Elif"), ("Arda", "İrem"), ("Mert", "İrem")} <= shares
    assert any(row["sender"] == "Atlas" and row["recipient"] == "Patron" and row["kind"] == "report" for row in messages)

    office = {row["name"]: row for row in client.get("/api/workforce/office").json()["employees"]}
    assert office["Elif"]["reports"] == 1 and office["Elif"]["state"] == "idle"
    assert office["Ece"]["state"] == "inactive"
    assert office["Arda"]["messages"]["outbound"] >= 2
    profile = client.get(f"/api/workforce/agents/{employee_id(client, 'Arda')}").json()
    assert profile["metrics"]["completed"] == 1 and profile["history"][0]["output_source"] == "MOCK"

    assert client.post(f"/api/workforce/goals/{goal}/decision", json={"decision": "approved"}).json() == {"status": "approved"}
    assert client.post(f"/api/workforce/goals/{goal}/decision", json={"decision": "rejected"}).status_code == 409
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert not any(item["verified"] for item in detail["items"])  # MOCK onayla doğrulanmış olmaz
    # Eski hedef akışı korunur.
    assert client.get("/api/goals").json()[0]["id"] == goal


class ScriptedProvider:
    name = "scripted"
    model = "scripted-test"

    def __init__(self, reserve=0, tokens=0, help_requests=(), fail_with=None):
        self.reserve_tokens = reserve
        self.tokens = tokens
        self.help_requests = help_requests
        self.fail_with = fail_with
        self.calls: list[AgentRequest] = []

    def run(self, request):
        self.calls.append(request)
        if self.fail_with:
            raise RuntimeError(self.fail_with)
        return AgentResult("ok", f"[TEST] {request.employee_name}", "TEST", self.tokens, tuple(self.help_requests))


def test_call_limit_and_help_depth_prevent_loops(env):
    engine, client = env
    provider = ScriptedProvider(help_requests=[HelpRequest("Satış", "Bilgi lazım"), HelpRequest("Satış", "Ek bilgi")])
    goal = client.post("/api/workforce/goals", json={
        "instruction": "Müşteri araştırması yap", "max_agent_calls": 3, "max_messages": 12,
    }).json()["id"]
    drain(engine, provider)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["usage"]["agent_calls"] <= 3 and len(provider.calls) <= 3
    assert detail["usage"]["messages"] <= 12
    assert max(item["depth"] for item in detail["items"]) <= 2
    assert any(item["review_note"] and "sınır" in item["review_note"] for item in detail["items"])
    assert detail["status"] == "awaiting_approval"
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(AgentMessage).where(AgentMessage.goal_id == goal)) <= 12


def test_new_profile_default_limits_and_goal_defaults(env):
    engine, client = env
    rows = client.get("/api/workforce/agents").json()
    assert {row["daily_token_limit"] for row in rows if row["name"] == "Atlas"} == {100000}
    assert {row["daily_token_limit"] for row in rows if row["name"] != "Atlas"} == {60000}
    goal = client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap"}).json()["id"]
    limits = client.get(f"/api/workforce/goals/{goal}").json()["limits"]
    assert (limits["max_agent_calls"], limits["token_budget"], limits["max_tool_calls"]) == (16, 120000, 8)


def test_goal_budget_blocked_only_by_other_reservations_is_transient(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap",
                                                      "token_budget": 6000}).json()["id"]
    drain(engine, ScriptedProvider(reserve=1))
    provider = ScriptedProvider(reserve=5000)
    with Session(engine) as db, db.begin():
        run = db.scalar(select(GoalRun).where(GoalRun.goal_id == goal))
        item = db.scalar(select(WorkItem).where(WorkItem.goal_id == goal, WorkItem.employee_id.is_not(None)))
        profile = db.get_one(AgentProfile, item.employee_id)
        run.agent_calls, run.tokens_used, run.tokens_reserved = 0, 0, 3000
        _, reason = workforce._reserve(db, run, item, profile, provider, AgentRequest("x", "r", "d", "s", "p", "g", "i"), 0, 1)
        assert isinstance(reason, workforce.TransientRefusal)  # rezervasyon boşalınca sığar
        assert reason.retry_at is not None and reason.retry_at > datetime.now(UTC) + timedelta(seconds=30)
        run.tokens_reserved, run.tokens_used = 0, 3000  # gerçek tüketim: kalıcı ret
        _, reason = workforce._reserve(db, run, item, profile, provider, AgentRequest("x", "r", "d", "s", "p", "g", "i"), 0, 1)
        assert reason == "Hedefin token bütçesi yetersiz." and not isinstance(reason, workforce.TransientRefusal)
        db.rollback()


def test_token_budgets_are_reserved_atomically(env):
    engine, client = env
    provider = ScriptedProvider(reserve=5000, tokens=None)
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO, "token_budget": 6000}).json()["id"]
    drain(engine, provider)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert len(provider.calls) == 1  # ikinci rezervasyon bütçeyi aşacağı için çağrı yapılmadı
    assert detail["usage"]["tokens_used"] == 5000 and detail["usage"]["tokens_reserved"] == 0
    assert any(item["review_note"] == "Hedefin token bütçesi yetersiz." for item in detail["items"])
    # Çalışan günlük bütçesi
    arda = employee_id(client, "Arda")
    client.put(f"/api/workforce/agents/{arda}/budget", json={"daily_token_limit": 100}).raise_for_status()
    second = client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap"}).json()["id"]
    drain(engine, ScriptedProvider(reserve=500))
    items = client.get(f"/api/workforce/goals/{second}").json()["items"]
    assert items[0]["review_note"] == "Çalışanın günlük token bütçesi yetersiz."


def test_emergency_stop_restart_and_idempotency(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO}).json()["id"]
    # Worker planlama görevini alıp çöker: lease dolunca görev tekrar alınır, plan bir kez oluşur.
    with Session(engine) as db, db.begin():
        from backend.workflow import claim
        claimed = claim(db)
        assert claimed is not None
        db.execute(update(Task).where(Task.id == claimed[0]).values(lease_until=datetime.now(UTC) - timedelta(seconds=1)))
    assert run_once(engine)  # süresi dolan lease kurtarılır ve plan oluşturulur
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(WorkItem).where(WorkItem.goal_id == goal)) == 4
    # Bir ajan görevi çalışırken acil durdurma
    with Session(engine) as db, db.begin():
        from backend.workflow import claim
        assert claim(db) is not None
    client.put("/api/operations/stop", json={"stopped": True}).raise_for_status()
    assert not run_once(engine)  # durdurulmuşken hiçbir ajan görev almaz
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert any(item["status"] == "cancelled" for item in detail["items"])
    calls_before = detail["usage"]["agent_calls"]
    assert client.get("/api/workforce/office").json()["emergency_stop"] is True
    client.put("/api/operations/stop", json={"stopped": False}).raise_for_status()
    drain(engine)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["usage"]["agent_calls"] >= calls_before
    assert all(item["status"] in workforce.TERMINAL_ITEM + ("unstaffed",) for item in detail["items"])


def test_provider_errors_do_not_leak_secrets(env, caplog):
    engine, client = env
    secret = "sk-very-secret-value-for-test"
    goal = client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap"}).json()["id"]
    with caplog.at_level(logging.INFO):
        drain(engine, ScriptedProvider(fail_with=f"Authorization: Bearer {secret}"))
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["items"][0]["status"] == "failed"
    assert secret not in caplog.text and secret not in repr(detail)
    with Session(engine) as db:
        assert db.scalar(select(AgentRun.status).where(AgentRun.work_item_id == detail["items"][0]["id"])) == "error"


def test_workforce_tenant_isolation(env, database):
    engine, client = env
    with Session(engine) as db, db.begin():
        partner = Company(name="Başka Şirket")
        db.add(partner)
        db.flush()
        db.add(User(company_id=partner.id, username="other", password_hash=hash_password("other test password")))
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO}).json()["id"]
    arda = employee_id(client, "Arda")
    app = create_app(database, KEY)
    with TestClient(app, base_url="https://testserver") as other:
        other.post("/api/session", json={"username": "other", "password": "other test password"}).raise_for_status()
        assert other.get(f"/api/workforce/goals/{goal}").status_code == 404
        assert other.get(f"/api/workforce/goals/{goal}/messages").status_code == 404
        assert other.post(f"/api/workforce/goals/{goal}/decision", json={"decision": "approved"}).status_code == 404
        assert other.get(f"/api/workforce/agents/{arda}").status_code == 404
        assert other.put(f"/api/workforce/agents/{arda}/active", json={"active": True}).status_code == 404
        assert other.get("/api/workforce/goals").json() == []
        assert other.get("/api/workforce/agents").json() == []
    assert client.get("/api/workforce/agents").status_code == 200
    client.delete("/api/session")
    assert client.get("/api/workforce/office").status_code == 401


def test_legacy_cancel_stops_goal_instead_of_requesting_approval(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO}).json()["id"]
    assert run_once(engine)  # yalnız plan
    assert client.delete(f"/api/goals/{goal}/tasks").status_code == 204
    drain(engine)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["status"] == "stopped"
    assert all(item["status"] == "cancelled" for item in detail["items"])
    assert detail["final_report"] is None
    assert client.post(f"/api/workforce/goals/{goal}/decision", json={"decision": "approved"}).status_code == 409


def test_plan_task_exhausting_attempts_marks_goal_failed(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO}).json()["id"]
    from backend.workflow import claim
    for _ in range(3):  # worker plan görevini her seferinde çöküyor
        with Session(engine) as db, db.begin():
            claimed = claim(db)
            assert claimed is not None
            db.execute(update(Task).where(Task.id == claimed[0]).values(lease_until=datetime.now(UTC) - timedelta(seconds=1)))
    assert not run_once(engine)  # süresi dolan 3. deneme başarısız olur, boşta tarama hedefi kapatır
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["status"] == "failed" and detail["items"] == []


class CrashingRealProvider(ScriptedProvider):
    name = "evren"

    def run(self, request):
        raise SystemExit("worker crash during model call")


def test_lost_real_call_releases_reservation_without_double_call(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap"}).json()["id"]
    assert run_once(engine)  # plan
    with pytest.raises(SystemExit):
        run_once(engine, agents=CrashingRealProvider(reserve=1000))
    with Session(engine) as db, db.begin():
        db.execute(update(Task).where(Task.kind == workforce.WORK, Task.status == "running")
                   .values(lease_until=datetime.now(UTC) - timedelta(seconds=1)))
    retry = ScriptedProvider(reserve=1000)
    retry.name = "evren"
    drain(engine, retry)
    assert retry.calls == []  # sonucu bilinmeyen çağrı tekrarlanmadı
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["usage"]["tokens_reserved"] == 0 and detail["usage"]["tokens_used"] == 1000
    assert "patron yeniden deneme" in detail["items"][0]["review_note"]
    with Session(engine) as db:
        assert db.scalar(select(AgentRun.status).where(AgentRun.work_item_id == detail["items"][0]["id"])) == "unknown"


def test_help_answer_feeds_dependent_work(env):
    engine, client = env

    class HelpOnce(ScriptedProvider):
        def run(self, request):
            self.calls.append(request)
            asks = (HelpRequest("Finans", "Bütçe aralığı nedir?"),) if request.skill == "lead_research" else ()
            return AgentResult("ok", f"[TEST] {request.employee_name} yanıtı", "TEST", 0, asks)

    provider = HelpOnce()
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO}).json()["id"]
    for name in ("Elif", "İrem"):
        client.put(f"/api/workforce/agents/{employee_id(client, name)}/active", json={"active": True}).raise_for_status()
    drain(engine, provider)
    items = {item["key"]: item for item in client.get(f"/api/workforce/goals/{goal}").json()["items"]}
    help_item = items["research.h1"]
    assert help_item["employee"] == "İrem" and help_item["status"] == "done" and help_item["depth"] == 1
    assert help_item["id"] in items["proposal"]["depends_on"]
    proposal_call = next(call for call in provider.calls if call.skill == "proposal")
    assert any("Bütçe aralığı" in text or "İrem yanıtı" in text for text in proposal_call.inputs)


def test_dropped_help_request_does_not_cancel_core_work(env):
    engine, client = env

    class AskOnce(ScriptedProvider):
        def run(self, request):
            self.calls.append(request)
            asks = (HelpRequest("Yazılım ve Ürün", "Teknik not?"),) if request.skill == "lead_research" else ()
            return AgentResult("ok", f"[TEST] {request.employee_name}", "TEST", 0, asks)

    for name in ("Elif", "İrem"):
        client.put(f"/api/workforce/agents/{employee_id(client, name)}/active", json={"active": True}).raise_for_status()
    for limit in (5, 40):
        goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO, "max_messages": limit}).json()["id"]
        drain(engine, AskOnce())
        items = {item["key"]: item for item in client.get(f"/api/workforce/goals/{goal}").json()["items"]}
        assert items["proposal"]["status"] == items["pricing"]["status"] == "done", limit


def test_workforce_cancel_endpoint_stops_unstaffed_goal(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": SCENARIO}).json()["id"]
    drain(engine)
    assert client.get(f"/api/workforce/goals/{goal}").json()["status"] == "needs_staffing"
    assert client.post(f"/api/workforce/goals/{goal}/cancel").json() == {"status": "stopped"}
    assert client.post(f"/api/workforce/goals/{goal}/cancel").status_code == 409
    client.put(f"/api/workforce/agents/{employee_id(client, 'Elif')}/active", json={"active": True}).raise_for_status()
    drain(engine)
    detail = client.get(f"/api/workforce/goals/{goal}").json()
    assert detail["status"] == "stopped" and detail["final_report"] is None
    assert {item["status"] for item in detail["items"]} == {"done", "cancelled"}


def test_forbidden_list_always_shows_current_human_only_actions(env):
    engine, client = env
    client.get("/api/workforce/agents").raise_for_status()
    with Session(engine) as db, db.begin():  # eski sürümde oluşturulmuş profil
        for profile in db.scalars(select(AgentProfile)):
            profile.forbidden = ["budgets:write"]
    for row in client.get("/api/workforce/agents").json():
        assert set(HUMAN_ONLY) <= set(row["forbidden"])


def test_fit_text_cuts_at_word_boundary_with_visible_mark():
    from backend.llm_gateway import CUT_MARK, fit_text
    assert fit_text("kısa metin", 50) == "kısa metin"
    text = " ".join(["kelime"] * 100)
    cut = fit_text(text, 100)
    assert len(cut) <= 100 and cut.endswith(CUT_MARK) and cut[: -len(CUT_MARK)].endswith("kelime")
    no_space = fit_text("x" * 300, 100)
    assert len(no_space) == 100 and no_space.endswith(CUT_MARK)


def test_fit_text_tiny_limit_returns_plain_slice():
    from backend.llm_gateway import CUT_MARK, fit_text
    assert fit_text("abcdefghij" * 5, 5) == "abcde"
    assert fit_text("abcdefghij", len(CUT_MARK) - 1) == "abcdefghij"[: len(CUT_MARK) - 1]
    assert fit_text("abc", 0) == "" and fit_text("abc", -3) == ""


def test_action_tool_step_goes_to_employee_with_that_tool(env):
    engine, _ = env
    with Session(engine) as db, db.begin():
        mert = db.scalar(select(Employee).where(Employee.name == "Mert"))
        selin = db.scalar(select(Employee).where(Employee.name == "Selin"))
        workforce.ensure_profiles(db, mert.company_id)
        assert "crm.draft_outreach" in workforce.action_tools(db, db.get_one(AgentProfile, selin.id))
        assert "crm.draft_outreach" not in workforce.action_tools(db, db.get_one(AgentProfile, mert.id))
        moved = workforce.reassign_for_tool(db, mert.company_id, mert, "5 işletme için crm.draft_outreach ile taslak hazırla")
        assert moved.id == selin.id
        # araç kimliği yoksa veya sahibi zaten uygunsa atama değişmez
        assert workforce.reassign_for_tool(db, mert.company_id, mert, "Siteyi incele").id == mert.id
        assert workforce.reassign_for_tool(db, mert.company_id, selin, "crm.draft_outreach kullan").id == selin.id


def test_plan_prompt_lists_action_tools_per_employee(env):
    engine, client = env
    goal_id = client.post("/api/workforce/goals", json={"instruction": "Kadıköy taslak hazırla"}).json()["id"]
    with Session(engine) as db, db.begin():
        goal = db.get_one(workforce.Goal, goal_id)
        workforce.ensure_profiles(db, goal.company_id)
        system, user = workforce.plan_prompt(db, goal)
    assert "yalnız o araca sahip" in system
    assert '"tools"' in user and "crm.draft_outreach" in user
