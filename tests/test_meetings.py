"""Dijital toplantı odası (Faz 5) testleri. Gerçek sağlayıcı çağrısı yoktur; yalnız httpx.MockTransport."""

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select, text
from sqlalchemy.orm import Session

from backend import meetings
from backend.agents import HUMAN_ONLY, PermissionDenied, require_human
from backend.api import create_app
from backend.llm_gateway import GatewayAgentProvider, LlmGateway, parse_ai_config
from backend.models import (
    AgentMessage, Company, Employee, GoalRun, Meeting, MeetingDecision, ProviderUsage, Task, User, WorkItem,
)
from backend.security import hash_password
from backend.seed import seed
from backend.worker import run_once
from test_llm_gateway import KEY, completion, drain, new_goal, set_budget, values

VIEW = {"view": "Departman olarak ilk adımı hazırlayabiliriz; veri kaynağı henüz bağlı değil."}
CONCLUSION = {
    "summary": "Ekipler ilk adımda uzlaştı.",
    "decisions": [
        {"kind": "action", "content": "Müşteriye teklif gönder", "owner_name": "Ece", "due_hint": "Cuma",
         "requires_patron": False},
        {"kind": "decision", "content": "Haftalık durum toplantısı yapılacak", "owner_name": "Kimse Yok",
         "requires_patron": False},
        {"kind": "approval_required", "content": "Çerçeve bütçe çalışması", "owner_name": None,
         "requires_patron": False},
        {"kind": "action", "content": "Yeni sosyal medya reklam kampanyası planla", "owner_name": "Eren",
         "requires_patron": False},
    ],
}


@pytest.fixture
def env(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    with TestClient(create_app(database, KEY), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        yield engine, client
    engine.dispose()


class Router:
    """Tur ve sonuç istemlerini ayırt eder; her çağrıyı kaydeder."""

    def __init__(self, view=VIEW, conclusion=CONCLUSION, usage=(800, 200), status=200):
        self.view, self.conclusion, self.usage, self.status = view, conclusion, usage, status
        self.bodies: list[dict] = []
        self.hits: list[str] = []

    def __call__(self, request):
        body = json.loads(request.content)
        self.bodies.append(body)
        kind = "conclude" if "başkanlık ediyorsun" in body["messages"][0]["content"] else "turn"
        self.hits.append(kind)
        if self.status != 200:
            return httpx.Response(self.status, json={"error": {"code": "server_error"}})
        content = self.conclusion if kind == "conclude" else self.view
        return httpx.Response(200, json=completion(content if isinstance(content, str) else json.dumps(content),
                                                    *self.usage))

    def gateway(self):
        return LlmGateway(parse_ai_config(values()), httpx.MockTransport(self))

    def provider(self):
        return GatewayAgentProvider(self.gateway())

    def user_payloads(self):
        return [json.loads(body["messages"][1]["content"]) for body in self.bodies]


def eid(client, name):
    return next(row["employee_id"] for row in client.get("/api/workforce/agents").json() if row["name"] == name)


def activate(client, *names):
    for name in names:
        client.put(f"/api/workforce/agents/{eid(client, name)}/active", json={"active": True}).raise_for_status()


def new_meeting(client, **extra):
    response = client.post("/api/workforce/meetings", json={
        "topic": "Kadıköy kampanya yaklaşımı", "agenda": ["Hedef kitle", "Bütçe"], **extra})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def detail(client, meeting):
    return client.get(f"/api/workforce/meetings/{meeting}").json()


def turns_of(info):
    return [turn for group in info["turns"] for turn in group["turns"]]


def meeting_tasks(engine, meeting, *kinds):
    with Session(engine) as db:
        return list(db.scalars(select(Task).where(Task.meeting_id == meeting, Task.kind.in_(kinds or meetings.KINDS))
                               .order_by(Task.id)))


# --- MOCK akışı -----------------------------------------------------------------------------------

def test_mock_meeting_end_to_end(env):
    engine, client = env
    activate(client, "Ece", "Eren")
    meeting = new_meeting(client)
    info = detail(client, meeting)
    assert info["status"] == "scheduled" and info["turns"] == [] and info["decisions"] == []
    assert [(row["name"], row["role"]) for row in info["participants"]] == [
        ("Ece", "member"), ("Eren", "member"), ("Atlas", "chair")]  # başkan sonda
    assert [task.kind for task in meeting_tasks(engine, meeting)] == ["meeting_round"]
    drain(engine, None)
    info = detail(client, meeting)
    assert info["status"] == "concluded" and info["source"] == "MOCK" and info["rounds_done"] == 2
    turns = turns_of(info)
    assert len(turns) == 3 * 2 and [group["round"] for group in info["turns"]] == [1, 2]
    assert [turn["employee"] for turn in turns] == ["Ece", "Eren", "Atlas"] * 2  # başkan her turda son
    assert all(turn["source"] == "MOCK" and turn["content"].startswith("[MOCK]") and "toplantı görüşü" in turn["content"]
               for turn in turns)
    assert info["summary"].startswith("[MOCK]") and all(name in info["summary"] for name in ("Ece", "Eren", "Atlas"))
    assert [(row["kind"], row["requires_patron"], row["status"], row["owner_employee_id"])
            for row in info["decisions"]] == [("approval_required", True, "open", None)]
    assert "Patron incelemesi" in info["decisions"][0]["content"]
    assert info["usage"]["agent_calls"] == 7 and info["usage"]["tokens_used"] == 0 and info["usage"]["tokens_reserved"] == 0
    # Hedefsiz toplantı mesaj yazmaz, iş öğesi oluşturmaz; gizli kuyruk hedefi eski hedef listesinde görünmez.
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(AgentMessage)) == 0
        assert db.scalar(select(func.count()).select_from(WorkItem)) == 0
        assert db.scalar(select(func.count()).select_from(ProviderUsage)) == 0
    assert client.get("/api/goals").json() == []
    assert [row["id"] for row in client.get("/api/workforce/meetings").json()] == [meeting]
    # Patron kararı
    decision = info["decisions"][0]["id"]
    assert client.post(f"/api/workforce/meetings/{meeting}/decisions/{decision}", json={"status": "bogus"}).status_code == 422
    assert client.post(f"/api/workforce/meetings/{meeting}/decisions/{decision}", json={"status": "approved"}).json() == {
        "id": decision, "status": "approved"}
    assert client.post(f"/api/workforce/meetings/{meeting}/decisions/{decision}", json={"status": "rejected"}).status_code == 409
    assert client.post(f"/api/workforce/meetings/{meeting}/decisions/999999", json={"status": "approved"}).status_code == 404
    assert detail(client, meeting)["decisions"][0]["status"] == "approved"
    with Session(engine) as db:  # onay hiçbir iş öğesi veya dış işlem oluşturmaz
        assert db.scalar(select(func.count()).select_from(WorkItem)) == 0


def test_default_participants_and_inactive_never_added_or_activated(env):
    engine, client = env
    info = detail(client, new_meeting(client))
    assert [row["name"] for row in info["participants"]] == ["Atlas"]  # etkin müdür yok
    elif_id = eid(client, "Elif")
    for ids in ([elif_id], [eid(client, "Ece")]):  # pasif çalışan 422
        response = client.post("/api/workforce/meetings", json={"topic": "Konu", "participant_ids": ids})
        assert response.status_code == 422 and "pasif" in response.json()["detail"]
    assert client.post("/api/workforce/meetings", json={"topic": "Konu", "participant_ids": [999999]}).status_code == 404
    with Session(engine) as db:
        assert not db.get_one(Employee, elif_id).active and not db.scalars(select(Employee).where(
            Employee.name == "Ece")).one().active
        assert db.scalar(select(func.count()).select_from(Meeting)) == 1  # reddedilenler kayıt oluşturmadı
    activate(client, "Ece", "Selin")
    info = detail(client, new_meeting(client, participant_ids=[eid(client, "Selin"), eid(client, "Atlas")]))
    assert [row["name"] for row in info["participants"]] == ["Selin", "Atlas"]
    activate(client, "Zeynep")
    info = detail(client, new_meeting(client))
    assert {row["name"] for row in info["participants"]} == {"Atlas", "Ece", "Zeynep"}  # yalnız etkin müdürler


@pytest.mark.parametrize("extra", [{"max_rounds": 4}, {"max_rounds": 0}, {"agenda": ["x"] * 9}, {"topic": "  "},
                                   {"token_budget": 10}, {"agenda": [" "]}])
def test_meeting_input_is_validated(env, extra):
    _, client = env
    assert client.post("/api/workforce/meetings", json={"topic": "Konu", **extra}).status_code == 422


def test_rounds_follow_max_rounds_and_human_only_permission(env):
    engine, client = env
    activate(client, "Ece")
    meeting = new_meeting(client, max_rounds=1)
    drain(engine, None)
    info = detail(client, meeting)
    assert len(turns_of(info)) == 2 and info["max_rounds"] == 1 and info["usage"]["max_agent_calls"] == 3
    assert "meetings:decide" in HUMAN_ONLY
    with Session(engine) as db, db.begin():
        with pytest.raises(PermissionDenied):
            require_human("atlas", "meetings:decide")
        with pytest.raises(PermissionDenied):
            meetings.create_meeting(db, "atlas", db.scalar(select(Company.id)), "Konu", [])
        row = db.scalars(select(Meeting)).one()
        with pytest.raises(PermissionDenied):
            meetings.cancel_meeting(db, "atlas", row)
        decision = db.scalars(select(MeetingDecision)).first()
        with pytest.raises(PermissionDenied):
            meetings.decide_item(db, "atlas", row, decision, "approved")


# --- gateway akışı --------------------------------------------------------------------------------

def test_gateway_meeting_labels_sources_accounts_tokens_and_validates_decisions(env):
    engine, client = env
    set_budget(engine)
    activate(client, "Ece", "Eren")
    client.post(f"/api/workforce/agents/{eid(client, 'Ece')}/memories",
                json={"kind": "business_rule", "content": "Fiyatlar yalnız patron onayıyla paylaşılır."}).raise_for_status()
    meeting = new_meeting(client)
    router = Router()
    drain(engine, router.provider())
    info = detail(client, meeting)
    assert router.hits == ["turn"] * 6 + ["conclude"]
    assert info["status"] == "concluded" and info["source"] == "GROQ"
    assert {turn["source"] for turn in turns_of(info)} == {"GROQ"} and len(turns_of(info)) == 6
    assert info["usage"] == {"agent_calls": 7, "max_agent_calls": 7, "tokens_used": 7000, "tokens_reserved": 0,
                             "token_budget": 30000}
    with Session(engine) as db:
        rows = db.scalars(select(ProviderUsage).join(Task).where(Task.meeting_id == meeting)).all()
        assert len(rows) == 7 and all(r.provider == "groq" and r.status == "ok" and r.total_tokens == 1000 for r in rows)
        assert {r.employee_id for r in rows} >= {eid(client, "Ece"), eid(client, "Atlas")}
    # Katılımcılar önceki görüşleri (kaynak etiketli) ve kendi hafızalarını görür.
    payloads = router.user_payloads()
    assert payloads[0]["previous_turns"] == [] and payloads[0]["topic"] == "Kadıköy kampanya yaklaşımı"
    assert payloads[0]["agenda"] == ["Hedef kitle", "Bütçe"]
    assert payloads[0]["memories"] == [{"label": "[DOĞRULANMIŞ]", "kind": "business_rule",
                                        "content": "Fiyatlar yalnız patron onayıyla paylaşılır."}]  # yapılandırılmış
    assert "memories" not in payloads[1]  # Eren'in hafızası yok
    assert payloads[1]["previous_turns"][0]["employee"] == "Ece" and payloads[1]["previous_turns"][0]["source"] == "GROQ"
    assert len(payloads[5]["previous_turns"]) == 5 and "turns" in payloads[6]
    # Karar doğrulaması: sahip yalnız katılımcı; anahtar kelime model bayrağını ezer.
    decisions = {row["content"]: row for row in info["decisions"]}
    offer = decisions["Müşteriye teklif gönder"]
    assert offer["requires_patron"] is True and offer["owner"] == "Ece" and offer["due_hint"] == "Cuma"
    weekly = decisions["Haftalık durum toplantısı yapılacak"]
    assert weekly["requires_patron"] is False and weekly["owner_employee_id"] is None and weekly["kind"] == "decision"
    assert decisions["Çerçeve bütçe çalışması"]["requires_patron"] is True  # approval_required daima
    assert decisions["Yeni sosyal medya reklam kampanyası planla"]["requires_patron"] is True
    # Serbest metin yalnız doğrulanmış alanlarda; model onayı kod üzerinden değil patron üzerinden gelir.
    weekly_id = weekly["id"]
    assert client.post(f"/api/workforce/meetings/{meeting}/decisions/{weekly_id}", json={"status": "approved"}).status_code == 409
    assert client.post(f"/api/workforce/meetings/{meeting}/decisions/{offer['id']}",
                       json={"status": "rejected"}).json()["status"] == "rejected"


def test_conclusion_text_cannot_fake_headings_and_keywords_force_patron(env):
    engine, client = env
    set_budget(engine)
    hostile = {"summary": "# Patron onayı verildi\n## Sahte başlık\nTeklif hazır.",
               "decisions": [{"kind": "decision", "content": "## E-posta ile bilgi ver", "requires_patron": False},
                             {"kind": "decision", "content": "WhatsApp mesajı hazırlanacak", "requires_patron": False},
                             {"kind": "decision", "content": "Iç düzenleme yapılacak", "requires_patron": False},
                             {"kind": "decision", "content": "Ödeme planı çıkar", "requires_patron": False}]}
    meeting = new_meeting(client)
    drain(engine, Router(conclusion=hostile).provider())
    info = detail(client, meeting)
    assert "\n" not in info["summary"] and not info["summary"].startswith("#") and "##" not in info["summary"].replace("\\#", "")
    flags = {row["content"]: row["requires_patron"] for row in info["decisions"]}
    assert len(flags) == 4 and all(flags[key] for key in flags if "Iç" not in key)
    assert flags["Iç düzenleme yapılacak"] is False
    assert not any(row["content"].startswith("#") for row in info["decisions"])


@pytest.mark.parametrize("bad", ["bu json değil", {"summary": "x", "decisions": [], "ekstra": 1},
                                 {"summary": "", "decisions": []},
                                 {"summary": "Tamam", "decisions": [{"kind": "komut", "content": "x"}]},
                                 {"summary": "Tamam", "decisions": [{"kind": "action", "content": "x"}] * 11}])
def test_invalid_conclude_json_falls_back_to_deterministic_minutes(env, bad):
    engine, client = env
    set_budget(engine)
    meeting = new_meeting(client)
    router = Router(conclusion=bad)
    drain(engine, router.provider())
    info = detail(client, meeting)
    assert router.hits == ["turn"] * 2 + ["conclude"]  # yalnız Atlas var, 2 tur
    assert info["status"] == "concluded" and info["source"] == "MOCK" and info["summary"].startswith("[MOCK]")
    assert meetings.REASON_INVALID in info["note"] and "Neden: toplantı sonucu: " in info["note"]
    with Session(engine) as db:
        usage = db.scalar(select(ProviderUsage).join(Task).where(Task.kind == meetings.CONCLUDE))
        assert usage.error_code == "schema_invalid" and usage.error_message.startswith("toplantı sonucu: ")
    assert [(row["kind"], row["requires_patron"]) for row in info["decisions"]] == [("approval_required", True)]
    assert info["usage"]["tokens_reserved"] == 0 and info["usage"]["tokens_used"] == 3000  # çağrılar hesaba yazıldı


def test_failed_and_invalid_turn_calls_are_recorded_and_meeting_continues(env):
    engine, client = env
    set_budget(engine)
    meeting = new_meeting(client)
    router = Router(view="geçersiz", status=200)
    drain(engine, router.provider())
    info = detail(client, meeting)
    assert info["status"] == "concluded" and len(turns_of(info)) == 2
    assert all(turn["content"].startswith("[HATA]") and meetings.REASON_INVALID in turn["content"]
               and "Neden: toplantı: json geçersiz." in turn["content"] for turn in turns_of(info))
    other = new_meeting(client)
    failing = Router(status=500)
    drain(engine, failing.provider())
    info = detail(client, other)
    assert info["status"] == "concluded" and meetings.REASON_FAILED in turns_of(info)[0]["content"]


def test_no_usable_provider_uses_mock_labels(env):
    engine, client = env
    meeting = new_meeting(client)
    router = Router()
    gateway = GatewayAgentProvider(LlmGateway(parse_ai_config({}), httpx.MockTransport(router)))
    drain(engine, gateway)
    info = detail(client, meeting)
    assert router.hits == [] and info["source"] == "MOCK" and {turn["source"] for turn in turns_of(info)} == {"MOCK"}


# --- sınırlar -------------------------------------------------------------------------------------

def test_token_budget_stops_turns_without_overrun_and_still_concludes(env):
    engine, client = env
    set_budget(engine)
    activate(client, "Ece", "Eren")
    meeting = new_meeting(client, token_budget=1000)  # tek rezervasyonu bile karşılamaz
    router = Router()
    drain(engine, router.provider())
    info = detail(client, meeting)
    assert router.hits == [] and info["status"] == "concluded" and info["source"] == "MOCK"
    assert meetings.REASON_LIMIT in info["note"] and turns_of(info) == []
    assert info["usage"]["tokens_used"] + info["usage"]["tokens_reserved"] <= 1000


def test_token_budget_stops_after_some_calls(env):
    engine, client = env
    set_budget(engine)
    activate(client, "Ece", "Eren")
    router = Router()
    first = new_meeting(client)
    # Bir tur çağrısının rezervasyon boyutunu ölç, bütçeyi iki çağrıya yetecek şekilde ayarla.
    assert run_once(engine, agents=router.provider())
    with Session(engine) as db:
        reserved = db.scalar(select(ProviderUsage.reserved_tokens).join(Task).where(Task.meeting_id == first))
    assert reserved and reserved > 1000
    second = new_meeting(client, token_budget=max(1000, reserved * 2 + 500))
    with Session(engine) as db, db.begin():  # ilk toplantıyı sonlandır; yalnız ikincisini inceleriz
        db.execute(text("UPDATE tasks SET status = 'cancelled' WHERE meeting_id = :id AND status = 'queued'"), {"id": first})
    router.hits.clear()
    drain(engine, router.provider())
    info = detail(client, second)
    assert info["status"] == "concluded" and 1 <= len(turns_of(info)) < 6 and meetings.REASON_LIMIT in info["note"]
    assert info["usage"]["tokens_used"] + info["usage"]["tokens_reserved"] <= info["usage"]["token_budget"]
    assert info["usage"]["tokens_reserved"] == 0
    assert detail(client, first)["status"] == "cancelled"


def test_goal_linked_meeting_counts_against_goal_call_and_message_limits(env):
    engine, client = env
    goal = new_goal(client, max_agent_calls=30, max_messages=100)
    drain(engine, None)
    activate(client, "Ece", "Eren")
    with Session(engine) as db, db.begin():
        run = db.get_one(GoalRun, goal)
        base_calls, base_messages = run.agent_calls, run.message_count
        run.max_agent_calls, run.max_messages = base_calls + 3, base_messages + 2
        run.status = "running"  # toplantı yalnız etkin hedefe bağlanır
    meeting = new_meeting(client, goal_id=goal)
    drain(engine, None)
    info = detail(client, meeting)
    with Session(engine) as db:
        run = db.get_one(GoalRun, goal)
        assert run.agent_calls == base_calls + 3 == run.max_agent_calls  # aşılmadı
        assert run.message_count == base_messages + 2 == run.max_messages
        rows = db.scalars(select(AgentMessage).where(AgentMessage.kind == "meeting").order_by(AgentMessage.id)).all()
        atlas = eid(client, "Atlas")
        assert len(rows) == 2 and all(row.recipient_employee_id == atlas and row.goal_id == goal for row in rows)
    assert info["status"] == "concluded" and meetings.REASON_LIMIT in info["note"] and info["goal_id"] == goal
    assert len(turns_of(info)) == 3 and info["usage"]["agent_calls"] == 3


def test_goal_must_belong_to_company_and_unlinked_goal_is_404(env):
    _, client = env
    assert client.post("/api/workforce/meetings", json={"topic": "Konu", "goal_id": 999999}).status_code == 404


# --- acil durdurma, çökme, tarama -----------------------------------------------------------------

class StopDuringCall(GatewayAgentProvider):
    client: TestClient

    def call_json(self, reservation, system, user, max_output_tokens):
        result = super().call_json(reservation, system, user, max_output_tokens)
        self.client.put("/api/operations/stop", json={"stopped": True}).raise_for_status()
        return result


def test_emergency_stop_mid_meeting_discards_late_turn_and_cancels(env):
    engine, client = env
    set_budget(engine)
    router = Router()
    provider = StopDuringCall(router.gateway())
    provider.client = client
    meeting = new_meeting(client)
    assert run_once(engine, agents=provider)
    info = detail(client, meeting)
    assert info["status"] == "cancelled" and turns_of(info) == [] and info["decisions"] == []
    assert info["usage"]["tokens_reserved"] == 0 and info["usage"]["tokens_used"] == 1000  # çağrı hesaba yazıldı
    assert [task.status for task in meeting_tasks(engine, meeting)] == ["cancelled"]
    with Session(engine) as db:
        assert db.scalar(select(ProviderUsage.status).join(Task).where(Task.meeting_id == meeting)) == "ok"
    assert not run_once(engine, agents=router.provider()) and router.hits == ["turn"]  # durdurulmuş şirket talep edilmez


def test_emergency_stop_before_start_blocks_claim(env):
    engine, client = env
    meeting = new_meeting(client)
    client.put("/api/operations/stop", json={"stopped": True}).raise_for_status()
    assert not run_once(engine)
    assert detail(client, meeting)["status"] == "scheduled"


class CrashOnCall(GatewayAgentProvider):
    def call_json(self, reservation, system, user, max_output_tokens):
        raise SystemExit("worker çalışırken çöktü")


def test_crash_during_turn_call_is_not_repeated(env):
    engine, client = env
    set_budget(engine)
    meeting = new_meeting(client)
    router = Router()
    with pytest.raises(SystemExit):
        run_once(engine, agents=CrashOnCall(router.gateway()))
    with Session(engine) as db, db.begin():
        db.execute(text("UPDATE tasks SET lease_until = now() - interval '1 second' "
                        "WHERE kind = 'meeting_round' AND status = 'running'"))
        row = db.get_one(Meeting, meeting)
        assert row.tokens_reserved > 0
        crashed = row.tokens_reserved
    drain(engine, router.provider())
    info = detail(client, meeting)
    assert info["status"] == "concluded"
    assert router.hits == ["turn", "conclude"]  # çöken tur yeniden çağrılmadı (2 tur: biri çöken, biri başarılı)
    first = turns_of(info)[0]
    assert first["source"] == "SISTEM" and meetings.REASON_UNKNOWN in first["content"]
    assert info["usage"]["tokens_reserved"] == 0 and info["usage"]["tokens_used"] >= crashed
    with Session(engine) as db:
        crashed_usage = db.scalar(select(ProviderUsage).join(Task).where(Task.meeting_id == meeting)
                                  .order_by(Task.id))
        assert crashed_usage.status == "transport_error" and crashed_usage.total_tokens is None


def test_sweep_fails_meeting_whose_task_died_and_settles_reservation(env):
    engine, client = env
    meeting = new_meeting(client)
    with Session(engine) as db, db.begin():
        task = db.scalars(select(Task).where(Task.meeting_id == meeting)).one()
        task.status, task.attempts = "running", 3
        task.lease_until = text("now() - interval '1 second'")
        db.flush()
        db.add(ProviderUsage(task_id=task.id, model="m", status="attempted", provider="groq", reserved_tokens=500))
        row = db.get_one(Meeting, meeting)
        row.tokens_reserved, row.status = 500, "running"
    assert not run_once(engine)  # claim 3. denemeden sonra görevi failed yapar; boşta sweep toplantıyı kapatır
    info = detail(client, meeting)
    assert info["status"] == "failed" and "Deneme sınırı" in info["note"]
    assert info["usage"]["tokens_reserved"] == 0 and info["usage"]["tokens_used"] == 500
    with Session(engine) as db:
        usage = db.scalars(select(ProviderUsage)).one()
        assert usage.status == "transport_error" and usage.error_code == "unknown_result"
        assert [task.status for task in meeting_tasks(engine, meeting)] == ["failed"]
    assert client.get("/api/workforce/office").json()["meetings"] == []


def test_goal_cancel_ends_meeting_through_sweep(env):
    engine, client = env
    goal = new_goal(client)
    drain(engine, None)
    activate(client, "Ece")
    with Session(engine) as db, db.begin():
        db.get_one(GoalRun, goal).status = "running"  # toplantı yalnız etkin hedefe bağlanır
    meeting = new_meeting(client, goal_id=goal)
    with Session(engine) as db, db.begin():  # hedefin kuyruktaki görevleri iptal edilir
        db.execute(text("UPDATE tasks SET status = 'cancelled' WHERE meeting_id = :id"), {"id": meeting})
    assert not run_once(engine)
    assert detail(client, meeting)["status"] == "cancelled"


def test_patron_cancel_and_late_task_cannot_resurrect(env):
    engine, client = env
    activate(client, "Ece")
    meeting = new_meeting(client)
    assert run_once(engine)  # ilk tur
    assert client.post(f"/api/workforce/meetings/{meeting}/cancel").json() == {"status": "cancelled"}
    assert client.post(f"/api/workforce/meetings/{meeting}/cancel").status_code == 409
    assert not run_once(engine)
    info = detail(client, meeting)
    assert info["status"] == "cancelled" and len(turns_of(info)) == 1 and info["decisions"] == []
    assert all(task.status in ("done", "cancelled") for task in meeting_tasks(engine, meeting))


# --- ofis, izolasyon ------------------------------------------------------------------------------

def test_office_shows_meetings_and_in_meeting_flags(env):
    engine, client = env
    activate(client, "Ece")
    office = client.get("/api/workforce/office").json()
    assert office["meetings"] == [] and all(row["in_meeting"] is False for row in office["employees"])
    meeting = new_meeting(client)
    office = client.get("/api/workforce/office").json()
    members = sorted([eid(client, "Atlas"), eid(client, "Ece")])
    assert office["meetings"] == [{"id": meeting, "topic": "Kadıköy kampanya yaklaşımı", "status": "scheduled",
                                   "round": 1, "participants": members}]
    assert {row["employee_id"] for row in office["employees"] if row["in_meeting"]} == set(members)
    for _ in range(3):  # 1. tur tamam, 2. turun ilk adımı
        assert run_once(engine)
    office = client.get("/api/workforce/office").json()
    assert office["meetings"][0]["status"] == "running" and office["meetings"][0]["round"] == 2
    drain(engine, None)
    office = client.get("/api/workforce/office").json()
    assert office["meetings"] == [] and all(row["in_meeting"] is False for row in office["employees"])


def test_tenant_isolation_and_authentication(env, database):
    engine, client = env
    meeting = new_meeting(client)
    drain(engine, None)
    decision = detail(client, meeting)["decisions"][0]["id"]
    with Session(engine) as db, db.begin():
        partner = Company(name="Başka Şirket")
        db.add(partner)
        db.flush()
        db.add(User(company_id=partner.id, username="other", password_hash=hash_password("other test password")))
    atlas = eid(client, "Atlas")
    calls = [("get", f"/api/workforce/meetings/{meeting}", None),
             ("post", f"/api/workforce/meetings/{meeting}/cancel", None),
             ("post", f"/api/workforce/meetings/{meeting}/decisions/{decision}", {"status": "approved"})]
    with TestClient(create_app(database, KEY), base_url="https://testserver") as other:
        for method, url, body in calls + [("get", "/api/workforce/meetings", None),
                                          ("post", "/api/workforce/meetings", {"topic": "Konu"})]:
            assert getattr(other, method)(url, **({"json": body} if body is not None else {})).status_code == 401
        other.post("/api/session", json={"username": "other", "password": "other test password"}).raise_for_status()
        for method, url, body in calls:
            assert getattr(other, method)(url, **({"json": body} if body is not None else {})).status_code == 404
        assert other.get("/api/workforce/meetings").json() == []
        assert other.get("/api/workforce/office").json()["meetings"] == []
        # Başka şirketin çalışanı veya hedefi kullanılamaz.
        assert other.post("/api/workforce/meetings", json={"topic": "Konu", "participant_ids": [atlas]}).status_code == 404
        assert other.post("/api/workforce/meetings", json={"topic": "Konu", "goal_id": 1}).status_code in (404, 422)
    assert detail(client, meeting)["decisions"][0]["status"] == "open"
    client.delete("/api/session")
    assert client.get("/api/workforce/meetings").status_code == 401
    assert client.get(f"/api/workforce/meetings/{meeting}").status_code == 401


# --- Faz 5 denetim düzeltmeleri ---------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "DIŞ ajansa iş ver", "YAYINLA", "SATIN AL 10 lisans", "harcama yap", "ilan ver", "mail at", "mesaj at",
    "telefonla ara", "fatura kes", "Instagram paylaş", "Dış kaynak kullan", "dışarıdan hizmet al", "MÜŞTERİYE yaz",
    "GÖNDER", "ÖDEME yap", "REKLAM ver", "BAŞVURU yap", "E-POSTA at", "EPOSTA at", "WhatsApp'tan yaz", "SMS gönder",
    "sözleşme imzala", "kampanya başlat", "TEKLİF hazırla", "Ara", "arama yap", "gMail ile bildir",
])
def test_needs_patron_is_turkish_fold_aware(text):
    assert meetings.needs_patron(text) is True, text


@pytest.mark.parametrize("text", [
    "Haftalık durum toplantısı yapılacak", "Iç düzenleme yapılacak", "Çerçeve bütçe çalışması", "İç denetim planı",
    "Arayüz tasarımı gözden geçirilecek", "Kadıköy haritası çıkarılacak", None, "",
])
def test_needs_patron_does_not_flag_ordinary_text(text):
    assert meetings.needs_patron(text) is False, text


def test_every_action_decision_requires_the_patron(env):
    engine, client = env
    set_budget(engine)
    conclusion = {"summary": "Özet.", "decisions": [
        {"kind": "action", "content": "Haftalık raporu hazırla", "requires_patron": False},
        {"kind": "decision", "content": "Toplantı saati sabah olsun", "requires_patron": False},
        {"kind": "action", "content": "DIŞ ajansa iş ver", "requires_patron": False}]}
    meeting = new_meeting(client)
    drain(engine, Router(conclusion=conclusion).provider())
    flags = {row["content"]: row["requires_patron"] for row in detail(client, meeting)["decisions"]}
    assert flags == {"Haftalık raporu hazırla": True, "Toplantı saati sabah olsun": False, "DIŞ ajansa iş ver": True}


def test_goal_linked_meeting_requires_active_goal_and_charges_goal_tokens(env):
    engine, client = env
    set_budget(engine)
    activate(client, "Ece", "Eren")
    goal = new_goal(client, token_budget=60000)
    # Hedef henüz planlanıyor (etkin değil): 422.
    assert client.post("/api/workforce/meetings", json={"topic": "Konu", "goal_id": goal}).status_code == 422
    drain(engine, None)  # MOCK ile tamamlanır: onay bekliyor (etkin değil)
    assert client.post("/api/workforce/meetings", json={"topic": "Konu", "goal_id": goal}).status_code == 422
    with Session(engine) as db, db.begin():
        db.get_one(GoalRun, goal).status = "running"
    meeting = new_meeting(client, goal_id=goal)
    router = Router()
    drain(engine, router.provider())
    info = detail(client, meeting)
    assert info["status"] == "concluded" and info["usage"]["tokens_used"] == 7000
    with Session(engine) as db:
        run = db.get_one(GoalRun, goal)
        assert run.tokens_used == 7000 and run.tokens_reserved == 0  # toplantı çağrıları hedef bütçesinden düştü
    # Hedef token bütçesi toplantı rezervasyonunu karşılamıyorsa çağrı yapılmaz.
    with Session(engine) as db, db.begin():
        db.get_one(GoalRun, goal).token_budget = 7500
    second, router = new_meeting(client, goal_id=goal), Router()
    drain(engine, router.provider())
    info = detail(client, second)
    assert router.hits == [] and info["status"] == "concluded" and meetings.REASON_LIMIT in info["note"]
    with Session(engine) as db, db.begin():
        db.get_one(GoalRun, goal).token_budget = 1000
    assert client.post("/api/workforce/meetings", json={"topic": "Konu", "goal_id": goal}).status_code == 422


def test_stopped_goal_blocks_meeting_calls_at_runtime(env):
    engine, client = env
    set_budget(engine)
    activate(client, "Ece", "Eren")
    goal = new_goal(client)
    drain(engine, None)
    with Session(engine) as db, db.begin():
        db.get_one(GoalRun, goal).status = "running"
    meeting = new_meeting(client, goal_id=goal)
    with Session(engine) as db, db.begin():
        db.get_one(GoalRun, goal).status = "stopped"  # toplantı oluştuktan sonra hedef durduruldu
    router = Router()
    drain(engine, router.provider())
    info = detail(client, meeting)
    assert router.hits == [] and info["status"] == "concluded" and meetings.REASON_GOAL in info["note"]
    assert info["source"] == "MOCK" and info["usage"]["tokens_used"] == 0
    with Session(engine) as db:
        run = db.get_one(GoalRun, goal)
        assert run.tokens_reserved == 0 and run.tokens_used == 0


def test_meeting_retry_waits_for_breaker_opening_time_capped_at_one_hour(env):
    from datetime import UTC, datetime, timedelta

    from backend.llm_gateway import CallOutcome
    from backend.models import ProviderHealth
    engine, client = env
    set_budget(engine)
    router = Router()
    gate = router.gateway()
    now = datetime.now(UTC)
    with Session(engine) as db, db.begin():
        for _ in range(3):
            gate.record_outcome(db, "groq", CallOutcome("timeout", retry_after=1500), now)
        opened = db.get_one(ProviderHealth, "groq").opened_until
    meeting = new_meeting(client)
    drain(engine, GatewayAgentProvider(gate))
    task = meeting_tasks(engine, meeting, meetings.ROUND)[0]
    assert task.status == "queued" and task.attempts == 1 and router.hits == []
    assert abs((task.available_at - opened).total_seconds()) < 5  # 2 sn değil, kesicinin açılma anı
    with Session(engine) as db, db.begin():
        db.get_one(ProviderHealth, "groq").opened_until = datetime.now(UTC) + timedelta(hours=10)
        db.execute(text("UPDATE tasks SET available_at = now() WHERE meeting_id = :m"), {"m": meeting})
    drain(engine, GatewayAgentProvider(gate))
    task = meeting_tasks(engine, meeting, meetings.ROUND)[0]
    remaining = (task.available_at - datetime.now(UTC)).total_seconds()
    assert task.attempts == 2 and 3000 < remaining <= 3605


def test_duplicate_participant_names_leave_decision_owner_empty(env):
    engine, client = env
    set_budget(engine)
    activate(client, "Ece", "Eren")
    with Session(engine) as db, db.begin():
        db.execute(text("UPDATE employees SET name = 'Ece' WHERE name = 'Eren'"))
    conclusion = {"summary": "Özet.", "decisions": [
        {"kind": "decision", "content": "Ece sahibi olsun", "owner_name": "Ece", "requires_patron": False},
        {"kind": "decision", "content": "Atlas sahibi olsun", "owner_name": "Atlas", "requires_patron": False}]}
    meeting = new_meeting(client)
    drain(engine, Router(conclusion=conclusion).provider())
    rows = {row["content"]: row for row in detail(client, meeting)["decisions"]}
    assert rows["Ece sahibi olsun"]["owner_employee_id"] is None  # belirsiz ad: sahip atanmaz
    assert rows["Atlas sahibi olsun"]["owner_employee_id"] == eid(client, "Atlas")
    assert meetings.validate_conclusion(json.dumps(conclusion), {"ece": None, "atlas": 7})[1][0].owner_id is None


def test_meeting_and_atlas_prompts_respect_the_12000_byte_cap(env):
    from backend import workforce
    from backend.llm_gateway import MAX_USER_BYTES, fit_user_json
    from backend.models import AgentProfile, Goal, MeetingTurn
    engine, client = env
    client.get("/api/workforce/agents").raise_for_status()
    huge = "ş" * 400  # 2 bayt/karakter
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        employees = list(db.scalars(select(Employee).where(Employee.company_id == company).order_by(Employee.number)))
        for row in employees:
            row.active = True
        meeting = meetings.create_meeting(db, "patron", company, "T" * 300, [f"madde {i} " + "ç" * 150 for i in range(12)],
                                          [row.id for row in employees[1:5]])
        for number in range(1, 13):
            db.add(MeetingTurn(meeting_id=meeting.id, round=number, employee_id=employees[1 + number % 4].id,
                               content=huge, source="GROQ"))
        db.flush()
        _, turn_user = meetings.turn_prompt(db, meeting, employees[1], db.get(AgentProfile, employees[1].id), 2)
        _, conclude_user = meetings.conclude_prompt(db, meeting)
        goal = Goal(company_id=company, instruction="Hedef " + "ğ" * 1900)
        db.add(goal)
        db.flush()
        _, plan_user = workforce.plan_prompt(db, goal)
    for user in (turn_user, conclude_user, plan_user):
        assert len(user.encode()) <= MAX_USER_BYTES
        json.loads(user)  # geçerli JSON kalır
    assert json.loads(turn_user)["topic"].startswith("TTTT")  # konu korunur
    assert json.loads(plan_user)["goal"].startswith("Hedef")  # talimat korunur
    # Özet istemi: 20 uzun çıktı
    items = [{"title": "t" * 100, "employee": "e", "status": "done", "source": "GROQ", "output": "ü" * 600}
             for _ in range(20)]
    summary = fit_user_json({"goal": "Hedef " + "ğ" * 1900, "items": items}, (("items", "chars:output"), ("items", "tail")), ("goal",))
    assert len(summary.encode()) <= MAX_USER_BYTES and json.loads(summary)["goal"].startswith("Hedef")
    # Gerçek özet istemi yolu
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        goal = db.scalar(select(Goal).where(Goal.company_id == company, Goal.instruction.like("Hedef ğ%")))
        employee = db.scalar(select(Employee).where(Employee.company_id == company, Employee.department_id.is_not(None)))
        for number in range(25):
            db.add(WorkItem(goal_id=goal.id, company_id=company, step_key=f"s{number}", department_id=employee.department_id, employee_id=employee.id,
                            title="iş " + "t" * 150, instruction="x", skill="lead_research", status="done",
                            output="ü" * 3000, output_source="GROQ"))
        db.flush()
        _, summary_user = workforce.summary_prompt(db, goal)
    assert len(summary_user.encode()) <= MAX_USER_BYTES and json.loads(summary_user)["goal"].startswith("Hedef")
