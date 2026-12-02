"""Planlı 7/24 operasyon (Faz 8) testleri. Gerçek sağlayıcı çağrısı yoktur; yalnız MOCK ve httpx.MockTransport."""

import threading
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, func, select, text
from sqlalchemy.orm import Session

from backend import schedules
from backend.agents import HUMAN_ONLY, PermissionDenied, require_human
from backend.api import create_app
from backend.models import (
    Budget, Company, DailyTokenBudget, Employee, FinanceEntry, Goal, GoalRun, Meeting, Operations, ProviderUsage,
    Schedule, ScheduleRun, Task, User, WorkItem,
)
from backend.security import hash_password
from backend.seed import seed
from backend.worker import run_once

KEY = "integration-test-key-" * 3
NOW = datetime(2026, 11, 29, 12, 0, tzinfo=UTC)  # Pazar; İstanbul 15:00
KINDS = ("morning_report", "daily_lead_research", "daily_opportunity_research", "eod_department_reports",
         "weekly_finance_review", "weekly_strategy_meeting")


@pytest.fixture
def env(database):
    engine = create_engine(database, pool_size=10)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    with TestClient(create_app(database, KEY), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        yield engine, client
    engine.dispose()


def drain(engine, limit=80):
    for _ in range(limit):
        if not run_once(engine):
            return
    raise AssertionError("Kuyruk sınırlı adımda boşalmadı")


def enable(client, kind, **extra):
    weekday = {"weekday": 0} if kind in schedules.WEEKLY else {}
    body = {"enabled": True, "hour": 9, "minute": 0, **weekday, **extra}
    return client.put(f"/api/workforce/schedules/{kind}", json=body)


def make_due(engine, kind, when=None):
    with Session(engine) as db, db.begin():
        row = db.scalar(select(Schedule).where(Schedule.kind == kind))
        row.enabled = True
        row.next_run_at = when or NOW - timedelta(minutes=1)


def runs(engine, kind=None):
    with Session(engine) as db:
        query = select(ScheduleRun).join(Schedule, Schedule.id == ScheduleRun.schedule_id).order_by(ScheduleRun.id)
        if kind:
            query = query.where(Schedule.kind == kind)
        return [(row.period_key, row.status, row.goal_id, row.meeting_id, row.report, row.note)
                for row in db.scalars(query)]


def count(engine, model):
    with Session(engine) as db:
        return db.scalar(select(func.count()).select_from(model))


# --- varsayılanlar ve API -----------------------------------------------------------------------

def test_defaults_disabled_and_nothing_runs(env):
    engine, client = env
    rows = client.get("/api/workforce/schedules").json()
    assert [row["kind"] for row in rows] == list(KINDS)
    assert all(row["enabled"] is False and row["next_run_at"] is None for row in rows)
    assert all(row["timezone"] == "Europe/Istanbul" for row in rows)
    assert all(row["token_budget"] == 120000 for row in rows)  # hedef API varsayılanıyla tutarlı
    assert client.get("/api/workforce/schedules").json() == rows  # idempotent
    assert count(engine, Schedule) == 6
    assert schedules.run_due_schedules(engine, NOW + timedelta(days=30)) == 0
    assert not run_once(engine)
    assert count(engine, ScheduleRun) == 0 and count(engine, Goal) == 0
    office = client.get("/api/workforce/office").json()
    assert [row["kind"] for row in office["schedules"]] == list(KINDS)
    assert all(row["enabled"] is False for row in office["schedules"])


def test_patron_enable_and_validation(env):
    engine, client = env
    response = enable(client, "morning_report", hour=8, minute=30, max_agent_calls=5, token_budget=1000)
    assert response.status_code == 200
    body = response.json()
    assert body["enabled"] and body["hour"] == 8 and body["max_agent_calls"] == 5 and body["token_budget"] == 1000
    assert body["next_run_at"] and datetime.fromisoformat(body["next_run_at"]) > datetime.now(UTC)
    office = {row["kind"]: row for row in client.get("/api/workforce/office").json()["schedules"]}
    assert office["morning_report"]["enabled"] and office["morning_report"]["next_run_at"] == body["next_run_at"]
    # Kapatınca next_run_at temizlenir.
    off = client.put("/api/workforce/schedules/morning_report", json={"enabled": False, "hour": 8, "minute": 30}).json()
    assert off["enabled"] is False and off["next_run_at"] is None
    path = "/api/workforce/schedules/weekly_finance_review"
    assert client.put(path, json={"enabled": True, "hour": 9, "minute": 0}).status_code == 422  # hafta günü zorunlu
    for bad in ({"hour": 24}, {"hour": -1}, {"minute": 60}, {"weekday": 7}, {"weekday": -1}, {"max_agent_calls": 0},
                {"max_agent_calls": 31}, {"token_budget": -1}, {"token_budget": 200001}):
        assert client.put(path, json={"enabled": True, "hour": 9, "minute": 0, "weekday": 1, **bad}).status_code == 422
    assert client.put("/api/workforce/schedules/morning_report",
                      json={"enabled": True, "hour": 9, "minute": 0, "weekday": 1}).status_code == 422
    assert client.put(path, json={"enabled": True, "hour": 9, "minute": 0, "weekday": 4}).json()["weekday"] == 4
    assert client.put("/api/workforce/schedules/bilinmeyen", json={"enabled": True, "hour": 9, "minute": 0}).status_code == 404
    with Session(engine) as db:
        assert db.scalar(select(Schedule.enabled).where(Schedule.kind == "daily_lead_research")) is False


def test_human_only_enforcement():
    assert "schedules:write" in HUMAN_ONLY
    with pytest.raises(PermissionDenied):
        require_human("atlas", "schedules:write")
    row = Schedule(kind="morning_report", company_id=1, hour=9, minute=0, timezone="Europe/Istanbul",
                   max_agent_calls=8, token_budget=1000, enabled=False)
    with pytest.raises(PermissionDenied):
        schedules.configure(None, "atlas", row, enabled=True, hour=9, minute=0, weekday=None,  # type: ignore[arg-type]
                            max_agent_calls=None, token_budget=None)
    assert row.enabled is False


def test_tenant_isolation_and_auth(env, database):
    engine, client = env
    with Session(engine) as db, db.begin():
        other = Company(name="Diğer Şirket")
        db.add(other)
        db.flush()
        db.add(User(company_id=other.id, username="diger", password_hash=hash_password("other password 12345")))
        company_id = other.id
    schedules_before = client.get("/api/workforce/schedules").json()
    with TestClient(create_app(database, KEY), base_url="https://testserver") as stranger:
        for method, path in (("get", "/api/workforce/schedules"), ("get", "/api/workforce/schedules/morning_report/runs"),
                             ("post", "/api/workforce/schedules/morning_report/run-now")):
            assert getattr(stranger, method)(path).status_code == 401
        assert stranger.put("/api/workforce/schedules/morning_report",
                            json={"enabled": True, "hour": 9, "minute": 0}).status_code == 401
        stranger.post("/api/session", json={"username": "diger", "password": "other password 12345"}).raise_for_status()
        mine = stranger.get("/api/workforce/schedules").json()
        assert len(mine) == 6 and all(row["enabled"] is False for row in mine)
        assert stranger.put("/api/workforce/schedules/morning_report",
                            json={"enabled": True, "hour": 5, "minute": 5}).json()["hour"] == 5
    # Diğer şirketin değişikliği bizim zamanlamamızı etkilemez; satırlar şirket başına ayrıdır.
    assert client.get("/api/workforce/schedules").json() == schedules_before
    with Session(engine) as db:
        ids = {row.company_id for row in db.scalars(select(Schedule))}
        assert company_id in ids and len(ids) == 2


# --- zaman hesabı -------------------------------------------------------------------------------

def sched(kind="morning_report", hour=9, minute=0, weekday=None, tz="Europe/Istanbul"):
    return Schedule(kind=kind, company_id=1, hour=hour, minute=minute, weekday=weekday, timezone=tz,
                    max_agent_calls=8, token_budget=1000, enabled=True)


def test_next_run_istanbul_and_weekly():
    daily = sched(hour=8, minute=30)
    assert schedules.next_run_after(daily, NOW) == datetime(2026, 11, 30, 5, 30, tzinfo=UTC)
    assert schedules.next_run_after(daily, datetime(2026, 11, 29, 1, 0, tzinfo=UTC)) == datetime(2026, 11, 29, 5, 30, tzinfo=UTC)
    weekly = sched("weekly_finance_review", 9, 0, weekday=0)
    assert schedules.next_run_after(weekly, NOW) == datetime(2026, 11, 30, 6, 0, tzinfo=UTC)
    assert schedules.period_key(weekly, datetime(2026, 11, 30, 6, 0, tzinfo=UTC)) == "2026-W49"
    assert schedules.period_key(daily, datetime(2026, 11, 29, 21, 30, tzinfo=UTC)) == "2026-11-30"  # yerel gün


def test_next_run_dst_safe_berlin():
    berlin = sched(hour=9, minute=0, tz="Europe/Berlin")
    # İlkbahar ileri saati (2026-03-29): 09:00 yerel UTC 08:00'den 07:00'ye kayar.
    assert schedules.next_run_after(berlin, datetime(2026, 3, 28, 12, 0, tzinfo=UTC)) == datetime(2026, 3, 29, 7, 0, tzinfo=UTC)
    assert schedules.next_run_after(berlin, datetime(2026, 3, 27, 12, 0, tzinfo=UTC)) == datetime(2026, 3, 28, 8, 0, tzinfo=UTC)
    # Var olmayan yerel saat (02:30) aynı gün içinde ileri alınır, atlanmaz.
    gap = sched(hour=2, minute=30, tz="Europe/Berlin")
    assert schedules.next_run_after(gap, datetime(2026, 3, 28, 12, 0, tzinfo=UTC)) == datetime(2026, 3, 29, 1, 30, tzinfo=UTC)
    # Sonbahar geri saati (2026-10-25): belirsiz 02:30 yalnız bir kez çalışır (ilk an), ertesi gün normal.
    fold = sched(hour=2, minute=30, tz="Europe/Berlin")
    first = schedules.next_run_after(fold, datetime(2026, 10, 24, 12, 0, tzinfo=UTC))
    assert first == datetime(2026, 10, 25, 0, 30, tzinfo=UTC)
    assert schedules.next_run_after(fold, first) == datetime(2026, 10, 26, 1, 30, tzinfo=UTC)
    # Haftalık: hafta günü yerel takvime göre, DST sınırını aşsa da aynı yerel saat.
    weekly = sched("weekly_strategy_meeting", 10, 0, weekday=0, tz="Europe/Berlin")
    assert schedules.next_run_after(weekly, datetime(2026, 3, 25, 0, 0, tzinfo=UTC)) == datetime(2026, 3, 30, 8, 0, tzinfo=UTC)
    assert schedules.next_run_after(weekly, datetime(2026, 3, 23, 12, 0, tzinfo=UTC)) == datetime(2026, 3, 30, 8, 0, tzinfo=UTC)
    assert schedules.next_run_after(weekly, datetime(2026, 3, 16, 12, 0, tzinfo=UTC)) == datetime(2026, 3, 23, 9, 0, tzinfo=UTC)


# --- tick: idempotency, yarış, backfill yok ----------------------------------------------------------

def test_tick_one_run_per_period_even_repeated(env, monkeypatch):
    engine, client = env
    # Boştaki worker zamanlamaları duvar saatiyle tetikler; test NOW'a sabitlenir (gerçek tarih NOW'u geçince
    # bir sonraki periyot "zamanı gelmiş" görünürdü).
    tick = schedules.run_due_schedules
    monkeypatch.setattr(schedules, "run_due_schedules", lambda engine, now=None: tick(engine, now or NOW))
    client.get("/api/workforce/schedules")
    make_due(engine, "morning_report")
    assert schedules.run_due_schedules(engine, NOW) == 1
    for _ in range(3):
        assert schedules.run_due_schedules(engine, NOW) == 0
        assert not run_once(engine)  # worker boştayken de güvenli
    assert [(key, status) for key, status, *_ in runs(engine)] == [("2026-11-29", "created")]
    with Session(engine) as db:
        row = db.scalar(select(Schedule).where(Schedule.kind == "morning_report"))
        assert row.next_run_at == datetime(2026, 11, 30, 6, 0, tzinfo=UTC) or row.next_run_at > NOW
        assert row.last_run_at == NOW
    # Aynı dönem anahtarını zorla yeniden çalıştırma: benzersizlik kısıtı.
    with Session(engine) as db, db.begin():
        row = db.scalar(select(Schedule).where(Schedule.kind == "morning_report"))
        assert schedules.execute_schedule(db, row, "2026-11-29", NOW) is None
    # Ertesi dönem yeni bir kayıt üretir.
    assert schedules.run_due_schedules(engine, NOW + timedelta(days=1)) == 1
    assert [key for key, *_ in runs(engine)] == ["2026-11-29", "2026-11-30"]


def test_tick_race_two_workers(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    make_due(engine, "morning_report")
    make_due(engine, "daily_lead_research")
    barrier = threading.Barrier(2)
    results: list[int] = []

    def tick():
        barrier.wait()
        results.append(schedules.run_due_schedules(engine, NOW))

    threads = [threading.Thread(target=tick) for _ in range(2)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert sum(results) == 2  # iki zamanlama, her biri tam bir kez
    assert len(runs(engine, "morning_report")) == 1 and len(runs(engine, "daily_lead_research")) == 1
    assert count(engine, Goal) == 1


def test_tick_race_unique_constraint_backstop(env):
    """Kilit olmadan bile iki oturum aynı dönemi ekleyemez: ikincisi None alır."""
    engine, client = env
    client.get("/api/workforce/schedules")
    with Session(engine) as first, Session(engine) as second:
        with first.begin():
            row = first.scalar(select(Schedule).where(Schedule.kind == "daily_lead_research"))
            assert schedules.execute_schedule(first, row, "2026-11-29", NOW) is not None
        with second.begin():
            row = second.scalar(select(Schedule).where(Schedule.kind == "daily_lead_research"))
            assert schedules.execute_schedule(second, row, "2026-11-29", NOW) is None
    assert count(engine, Goal) == 1 and len(runs(engine)) == 1


def test_no_backfill_of_missed_periods(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    enable(client, "morning_report", hour=9, minute=0).raise_for_status()
    make_due(engine, "morning_report", NOW - timedelta(days=5))  # worker 5 gün kapalıydı
    assert schedules.run_due_schedules(engine, NOW) == 1
    assert [(key, status) for key, status, *_ in runs(engine)] == [("2026-11-29", "created")]
    with Session(engine) as db:
        assert db.scalar(select(Schedule.next_run_at).where(Schedule.kind == "morning_report")) > NOW
    assert schedules.run_due_schedules(engine, NOW) == 0
    # Haftalık: 3 haftalık kesinti tek bir (güncel) hafta kaydı üretir.
    enable(client, "weekly_finance_review").raise_for_status()
    make_due(engine, "weekly_finance_review", NOW - timedelta(days=21))
    schedules.run_due_schedules(engine, NOW)
    assert [key for key, *_ in runs(engine, "weekly_finance_review")] == ["2026-W48"]


def test_emergency_stop_records_skipped_run(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        db.add(Operations(company_id=company, stopped=True))
    for kind in ("daily_lead_research", "morning_report", "weekly_strategy_meeting"):
        make_due(engine, kind)
    assert schedules.run_due_schedules(engine, NOW) == 3
    for kind in ("daily_lead_research", "morning_report", "weekly_strategy_meeting"):
        [(key, status, goal, meeting, report, note)] = runs(engine, kind)
        assert status == "skipped" and goal is None and meeting is None and report is None and "Acil durdurma" in note
    assert count(engine, Goal) == 0 and count(engine, Meeting) == 0
    # Durdurma kalkınca sonraki dönem normal çalışır.
    with Session(engine) as db, db.begin():
        db.get_one(Operations, db.scalar(select(Company.id))).stopped = False
    assert schedules.run_due_schedules(engine, NOW + timedelta(days=1)) == 3
    assert count(engine, GoalRun) == 1 and count(engine, Meeting) == 1


def test_active_previous_goal_skips_next_period(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    make_due(engine, "daily_lead_research")
    schedules.run_due_schedules(engine, NOW)
    [(_, status, goal_id, *_rest)] = runs(engine, "daily_lead_research")
    assert status == "created" and goal_id
    assert schedules.run_due_schedules(engine, NOW + timedelta(days=1)) == 1
    second = runs(engine, "daily_lead_research")[1]
    assert second[1] == "skipped" and second[2] is None and "açık iş" in second[5]
    assert count(engine, Goal) == 1
    # Hedef sonuçlanınca bir sonraki dönem yeni hedef oluşturur.
    with Session(engine) as db, db.begin():
        db.get_one(GoalRun, goal_id).status = "approved"
    schedules.run_due_schedules(engine, NOW + timedelta(days=2))
    assert runs(engine, "daily_lead_research")[2][1] == "created" and count(engine, Goal) == 2


# --- içerikler ----------------------------------------------------------------------------------

def test_morning_report_is_deterministic_and_reflects_data(env, monkeypatch):
    engine, client = env
    calls: list[httpx.Request] = []
    # Sağlayıcı sınırı: MockTransport çağrılırsa kaydedilir; gerçek ağ taşıyıcısı ise hata verir.
    transport = httpx.MockTransport(lambda request: calls.append(request) or httpx.Response(500))
    assert transport is not None
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("ağ çağrısı")))
    goal = client.post("/api/workforce/goals", json={"instruction": "Destek taleplerini sınıflandır"}).json()["id"]
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        db.get_one(GoalRun, goal).status = "awaiting_approval"
        db.merge(DailyTokenBudget(company_id=company, scope=0, limit_tokens=12345))
    client.get("/api/workforce/schedules")
    make_due(engine, "morning_report")
    schedules.run_due_schedules(engine, NOW)
    [(key, status, goal_id, meeting_id, report, note)] = runs(engine, "morning_report")
    assert (key, status, goal_id, meeting_id, note) == ("2026-11-29", "created", None, None, None)
    assert "SABAH RAPORU - 2026-11-29" in report and "yapay zekâ çağrısı yok" in report
    assert "1 patron onayı bekliyor" in report and f"hedef no: {goal}" in report
    assert "12345" in report and "Acil durdurma: kapalı" in report
    assert "Finans: limit 0.00 TL" in report
    assert "Etkin çalışanı olmayan departmanlar: Pazarlama, Finans, Müşteri Hizmetleri" in report
    # Aynı veriyle ikinci çalıştırma (run-now) aynı içeriği üretir; ağ ve sağlayıcı çağrısı yoktur.
    with Session(engine) as db, db.begin():
        row = db.scalar(select(Schedule).where(Schedule.kind == "morning_report"))
        assert schedules.morning_report(db, row, NOW) == report
    assert calls == []
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        db.add(Operations(company_id=company, stopped=True))
        row = db.scalar(select(Schedule).where(Schedule.kind == "morning_report"))
        assert "ETKİN" in schedules.morning_report(db, row, NOW)


def test_eod_reports_per_department(env):
    engine, client = env
    goal = client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap"}).json()["id"]
    drain(engine)
    client.get("/api/workforce/schedules")
    make_due(engine, "eod_department_reports")
    now = datetime.now(UTC)
    with Session(engine) as db, db.begin():
        done_items = db.scalar(select(func.count()).select_from(WorkItem).where(WorkItem.status == "done"))
        db.scalar(select(Schedule).where(Schedule.kind == "eod_department_reports")).next_run_at = now - timedelta(minutes=1)
    assert done_items > 0 and goal
    schedules.run_due_schedules(engine, now)
    [(_, status, _g, _m, report, _n)] = runs(engine, "eod_department_reports")
    assert status == "created"
    lines = report.splitlines()
    assert len(lines) == 7 and lines[0].startswith("GÜN SONU DEPARTMAN RAPORLARI")
    assert any(line.startswith("- Satış:") for line in lines) and any("Finans" in line for line in lines)
    total_done = sum(int(line.split(":")[1].split(" tamamlanan")[0]) for line in lines[1:])
    assert total_done == done_items


def test_research_goal_has_limits_and_completes_with_mock(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    enable(client, "daily_lead_research", max_agent_calls=9, token_budget=4321).raise_for_status()
    make_due(engine, "daily_lead_research")
    schedules.run_due_schedules(engine, NOW)
    [(_, status, goal_id, *_rest)] = runs(engine, "daily_lead_research")
    assert status == "created"
    with Session(engine) as db:
        run = db.get_one(GoalRun, goal_id)
        assert (run.max_agent_calls, run.token_budget) == (9, 4321)
        instruction = db.get_one(Goal, goal_id).instruction
    assert "discovery.save_results" in instruction and "UYDURMA" in instruction and "MOCK" in instruction
    assert "Bugünün odağı: İstanbul /" in instruction and "bağlı DEĞİLDİR" not in instruction
    drain(engine)
    with Session(engine) as db:
        run = db.get_one(GoalRun, goal_id)
        assert run.status == "awaiting_approval"  # patron onayı olmadan sonuçlanmaz
        sources = set(db.scalars(select(WorkItem.output_source).where(WorkItem.goal_id == goal_id)))
        assert sources == {"MOCK"}
        assert not any(db.scalars(select(WorkItem.verified).where(WorkItem.goal_id == goal_id)))
    # Opportunity ve finans kinds de aynı yolla hedef üretir.
    for kind in ("daily_opportunity_research", "weekly_finance_review"):
        make_due(engine, kind)
    assert schedules.run_due_schedules(engine, NOW) == 2
    assert all(runs(engine, kind)[0][1] == "created" and runs(engine, kind)[0][2] for kind in
               ("daily_opportunity_research", "weekly_finance_review"))
    drain(engine)


def test_weekly_meeting_created_and_concludes(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    enable(client, "weekly_strategy_meeting", token_budget=5000).raise_for_status()
    make_due(engine, "weekly_strategy_meeting")
    schedules.run_due_schedules(engine, NOW)
    [(key, status, goal, meeting_id, *_rest)] = runs(engine, "weekly_strategy_meeting")
    assert (key, status, goal) == ("2026-W48", "created", None) and meeting_id
    with Session(engine) as db:
        meeting = db.get_one(Meeting, meeting_id)
        assert meeting.max_rounds == 1 and meeting.token_budget == 5000 and meeting.created_by == "schedule"
        assert meeting.status == "scheduled"
    # Sonraki hafta açık toplantı varken atlanır.
    schedules.run_due_schedules(engine, NOW + timedelta(days=7))
    assert runs(engine, "weekly_strategy_meeting")[1][1] == "skipped"
    drain(engine)
    with Session(engine) as db:
        assert db.get_one(Meeting, meeting_id).status == "concluded"
    detail = client.get(f"/api/workforce/meetings/{meeting_id}").json()
    assert detail["status"] == "concluded" and detail["source"] == "MOCK"


def test_weekly_meeting_fails_when_atlas_inactive(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    with Session(engine) as db, db.begin():
        db.scalar(select(Employee).where(Employee.name == "Atlas")).active = False
    make_due(engine, "weekly_strategy_meeting")
    schedules.run_due_schedules(engine, NOW)
    [(_, status, _g, meeting_id, _r, note)] = runs(engine, "weekly_strategy_meeting")
    assert status == "failed" and meeting_id is None and "Atlas" in note
    assert count(engine, Meeting) == 0


def test_run_now_is_patron_only_and_idempotent(env):
    engine, client = env
    first = client.post("/api/workforce/schedules/morning_report/run-now")
    assert first.status_code == 201
    body = first.json()
    assert body["period_key"].startswith("manual-") and body["status"] == "created" and "SABAH RAPORU" in body["report"]
    again = client.post("/api/workforce/schedules/morning_report/run-now")
    if again.status_code == 201:  # dakika sınırı aşıldıysa yeni anahtar; aksi halde 409
        assert again.json()["period_key"] != body["period_key"]
    else:
        assert again.status_code == 409
    listed = client.get("/api/workforce/schedules/morning_report/runs").json()
    assert listed[0]["id"] >= listed[-1]["id"] and 1 <= len(listed) <= 30
    assert len({row["period_key"] for row in listed}) == len(listed)
    assert client.post("/api/workforce/schedules/bilinmeyen/run-now").status_code == 404
    assert client.get("/api/workforce/schedules/bilinmeyen/runs").status_code == 404
    # Manuel çalıştırma da acil durdurmaya uyar.
    with Session(engine) as db, db.begin():
        db.add(Operations(company_id=db.scalar(select(Company.id)), stopped=True))
    stopped = client.post("/api/workforce/schedules/daily_lead_research/run-now").json()
    assert stopped["status"] == "skipped" and stopped["goal_id"] is None
    assert count(engine, Goal) == 0
    # Zamanlama kapalıyken bile run-now patron isteğiyle çalışır, ancak zamanlamayı etkinleştirmez.
    with Session(engine) as db:
        assert db.scalar(select(Schedule.enabled).where(Schedule.kind == "daily_lead_research")) is False


def test_runs_limited_to_latest_30(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    with Session(engine) as db, db.begin():
        row = db.scalar(select(Schedule).where(Schedule.kind == "morning_report"))
        for day in range(35):
            db.add(ScheduleRun(schedule_id=row.id, period_key=f"2026-01-{day:02}", status="skipped", note="test"))
    listed = client.get("/api/workforce/schedules/morning_report/runs").json()
    assert len(listed) == 30 and listed[0]["period_key"] == "2026-01-34"


# --- Faz 8 denetim düzeltmeleri -----------------------------------------------------------------------------

def test_eod_report_counts_atlas_and_meeting_calls_next_to_agent_runs(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    now = datetime.now(UTC)
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        arda = db.scalar(select(Employee.id).where(Employee.name == "Arda"))
        atlas = db.scalar(select(Employee.id).where(Employee.name == "Atlas"))
        goal = Goal(company_id=company, instruction="x")
        db.add(goal)
        db.flush()
        tasks = [Task(goal_id=goal.id, kind="atlas_orchestrate"), Task(goal_id=goal.id, kind="meeting_round")]
        db.add_all(tasks)
        db.flush()
        db.add(ProviderUsage(task_id=tasks[0].id, model="m", status="ok", total_tokens=500, provider="groq",
                             employee_id=atlas))
        db.add(ProviderUsage(task_id=tasks[1].id, model="m", status="ok", total_tokens=1234, provider="groq",
                             employee_id=arda))
        row = db.scalar(select(Schedule).where(Schedule.kind == "eod_department_reports"))
        report = schedules.eod_report(db, row, now)
    sales = next(line for line in report.splitlines() if line.startswith("- Satış:"))
    assert "1234 token (ajan çağrıları 0 + toplantı/Atlas çağrıları 1234)" in sales
    assert "- Genel Müdürlük (Atlas): 500 token" in report


def test_weekly_finance_goal_carries_recorded_numbers_and_no_live_data_rule(env):
    engine, client = env
    with Session(engine) as db, db.begin():
        company = db.scalar(select(Company.id))
        db.add(Budget(company_id=company, limit_kurus=1_234_500))
        db.add(FinanceEntry(company_id=company, reference="gider-1", amount_kurus=25_000, kind="expense"))
        db.add(DailyTokenBudget(company_id=company, scope=0, limit_tokens=77_777))
    response = client.post("/api/workforce/schedules/weekly_finance_review/run-now")
    assert response.status_code == 201 and response.json()["status"] == "created"
    with Session(engine) as db:
        instruction = db.scalar(select(Goal.instruction).where(Goal.id == response.json()["goal_id"]))
    assert "Kayıtlı veriler" in instruction and "limit 12,345.00 TL" in instruction
    assert "harcanan 250.00 TL" in instruction and "kullanılabilir 12,095.00 TL" in instruction
    assert "günlük şirket sınırı 77777" in instruction
    assert schedules.NO_LIVE_DATA in instruction and len(instruction) < 2000
    assert "rakam uydurma" in instruction.lower() or "başka rakam uydurma" in instruction


def test_run_now_cooldown_between_manual_runs_and_disabled_schedule_allowed(env):
    engine, client = env
    first = client.post("/api/workforce/schedules/morning_report/run-now")
    assert first.status_code == 201  # kapalı zamanlamada bile açık patron işlemi
    again = client.post("/api/workforce/schedules/morning_report/run-now")
    assert again.status_code == 409 and again.json()["detail"] == schedules.COOLDOWN_MESSAGE
    with Session(engine) as db, db.begin():  # 11 dakika önce çalışmış gibi
        db.execute(text("UPDATE schedule_runs SET created_at = now() - interval '11 minutes', period_key = 'manual-eski'"))
    assert client.post("/api/workforce/schedules/morning_report/run-now").status_code == 201
    # Soğuma zamanlama başınadır; başka zamanlama etkilenmez.
    assert client.post("/api/workforce/schedules/eod_department_reports/run-now").status_code == 201
    with Session(engine) as db:
        assert db.scalar(select(Schedule.enabled).where(Schedule.kind == "morning_report")) is False


def test_legacy_operations_schedule_is_skipped_while_phase8_schedule_is_enabled(env):
    engine, client = env
    with Session(engine) as db, db.begin():  # eski veri (ör. önceden tanımlı): API artık çakışmayı reddeder
        company = db.scalar(select(Company.id))
        db.add(Operations(company_id=company, stopped=False, instruction="Günlük plan", interval_seconds=60,
                          due_at=datetime.now(UTC) - timedelta(seconds=1)))
    client.get("/api/workforce/schedules")
    assert enable(client, "morning_report", replace_legacy=False).status_code == 409
    with Session(engine) as db, db.begin():  # yarış/eski veri durumu: yalnız zamanlama etkin
        db.scalar(select(Schedule).where(Schedule.kind == "morning_report")).enabled = True
    assert not run_once(engine)
    assert count(engine, Goal) == 0  # eski zamanlayıcı hedef oluşturmadı
    with Session(engine) as db:
        assert db.get_one(Operations, db.scalar(select(Company.id))).due_at > datetime.now(UTC)  # sonraki dönem
    assert client.put("/api/workforce/schedules/morning_report",
                      json={"enabled": False, "hour": 8, "minute": 30}).status_code == 200
    with Session(engine) as db, db.begin():
        db.get_one(Operations, db.scalar(select(Company.id))).due_at = datetime.now(UTC) - timedelta(seconds=1)
    assert run_once(engine) and count(engine, Goal) == 1  # Faz 8 kapanınca eski davranış sürer


def test_legacy_suppression_is_visible_and_conflicts_are_explicit(env):
    engine, client = env
    state = client.get("/api/operations").json()
    assert state["legacy_suppressed"] is False and state["suppressed_by"] == [] and state["legacy_configured"] is False
    assert client.get("/api/workforce/office").json()["legacy_suppressed"] is False
    client.put("/api/operations/schedule", json={"instruction": "Günlük plan", "interval_seconds": 60}).raise_for_status()
    state = client.get("/api/operations").json()
    assert state["legacy_configured"] is True and state["legacy_suppressed"] is False
    # Eski zamanlayıcı varken Faz 8 açmak açık onay ister.
    refused = enable(client, "morning_report")
    assert refused.status_code == 409 and refused.json()["detail"] == schedules.LEGACY_EXISTS_MESSAGE
    with Session(engine) as db:
        assert db.scalar(select(Schedule.enabled).where(Schedule.kind == "morning_report")) is False
        assert db.get_one(Operations, db.scalar(select(Company.id))).instruction == "Günlük plan"
    replaced = enable(client, "morning_report", replace_legacy=True)
    assert replaced.status_code == 200 and replaced.json()["enabled"] is True
    state = client.get("/api/operations").json()
    assert state["legacy_configured"] is False and state["due_at"] is None  # açıkça temizlendi
    assert state["legacy_suppressed"] is True and state["suppressed_by"] == ["morning_report"]
    assert client.get("/api/workforce/office").json()["legacy_suppressed"] is True
    # Faz 8 etkinken eski zamanlayıcı kurulamaz.
    blocked = client.put("/api/operations/schedule", json={"instruction": "Yeni", "interval_seconds": 60})
    assert blocked.status_code == 409 and blocked.json()["detail"] == schedules.LEGACY_BLOCKED_MESSAGE
    # Faz 8 kapanınca eski zamanlayıcı yeniden kurulabilir.
    client.put("/api/workforce/schedules/morning_report", json={"enabled": False, "hour": 8, "minute": 30}).raise_for_status()
    assert client.get("/api/operations").json()["legacy_suppressed"] is False
    client.put("/api/operations/schedule", json={"instruction": "Yeni", "interval_seconds": 60}).raise_for_status()
    # Kapatma isteği (enabled=false) eski zamanlayıcıyla çakışmaz.
    assert client.put("/api/workforce/schedules/morning_report",
                      json={"enabled": False, "hour": 8, "minute": 30}).status_code == 200


def lock_counter(engine):
    calls = []

    def listener(conn, cursor, statement, parameters, context, executemany):
        if "pg_advisory_xact_lock" in statement:
            calls.append(statement)

    event.listen(engine, "before_cursor_execute", listener)
    return calls, lambda: event.remove(engine, "before_cursor_execute", listener)


def test_idle_worker_loop_takes_no_advisory_lock(env):
    engine, client = env
    client.get("/api/workforce/schedules")
    calls, stop = lock_counter(engine)
    try:
        assert not run_once(engine)
        assert not run_once(engine)
        assert calls == []
        # Yapılacak iş varsa kilit alınır: kuyruktaki bir görev ve ölü bir toplantı görevi.
        client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap"}).raise_for_status()
        assert run_once(engine)
        assert calls
    finally:
        stop()


def test_sweeps_lock_only_when_something_is_stuck(env):
    from backend import meetings, workforce
    engine, client = env
    calls, stop = lock_counter(engine)
    try:
        workforce.sweep(engine)
        meetings.sweep(engine)
        assert calls == []
        goal = client.post("/api/workforce/goals", json={"instruction": "Müşteri araştırması yap"}).json()["id"]
        with Session(engine) as db, db.begin():  # plan görevi kalıcı olarak öldü
            db.execute(text("UPDATE tasks SET status = 'failed' WHERE kind = 'atlas_orchestrate'"))
        workforce.sweep(engine)
        assert calls  # kilit alındı ve mutabakat yapıldı
        with Session(engine) as db:
            assert db.get_one(GoalRun, goal).status == "failed"
        calls.clear()
        workforce.sweep(engine)  # artık yapılacak iş yok
        assert calls == []
    finally:
        stop()


def test_missing_tzdata_gives_a_clear_error_not_a_crash(monkeypatch):
    from datetime import UTC, datetime
    from backend import schedules

    def broken(name):
        raise schedules.ZoneInfoNotFoundError(name)

    assert schedules.check_timezone_data() is None
    monkeypatch.setattr(schedules, "ZoneInfo", broken)
    assert schedules.check_timezone_data() == schedules.TZDATA_MISSING_MESSAGE
    with pytest.raises(schedules.TimezoneDataError) as error:
        schedules.next_run_after(schedules.Schedule(timezone="Europe/Istanbul", hour=9, minute=0, weekday=None,
                                                    kind="morning_report"), datetime.now(UTC))
    assert isinstance(error.value, ValueError) and "tzdata" in str(error.value)
