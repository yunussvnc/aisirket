import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from io import BytesIO
from zipfile import ZipFile

import httpx
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend.api import create_app
from backend.discovery import Listing
from backend.evren import EvrenClient
from backend.gateway import MockPlanner
from backend.models import AuditEvent, Company, DailyTokenBudget, Employee, IntegrationUsage, InternalMessage, Operations, ProviderUsage, Task
from backend.security import hash_password, verify_password
from backend.seed import seed
from backend.token_budget import daily_usage, permits_call
from backend.worker import run_once
from backend.workflow import claim, create_goal, finish


def test_password_hash():
    first = hash_password("local test password")
    assert first != hash_password("local test password")
    assert verify_password("local test password", first)
    assert not verify_password("wrong", first)


def test_patron_organization(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        assert db.scalar(select(func.count()).select_from(Employee)) == 25
    engine.dispose()
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        assert client.get("/").status_code == 200
        assert client.get("/health").json() == {"status": "ok"}
        assert client.get("/api/organization").status_code == 401
        assert client.post("/api/session", json={"username": "patron", "password": "wrong"}).status_code == 401
        login = client.post("/api/session", json={"username": "patron", "password": "local test password"})
        assert login.status_code == 204
        assert {"httponly", "secure", "samesite=strict"} <= set(
            part.strip().lower() for part in login.headers["set-cookie"].split(";")
        )
        response = client.get("/api/organization")
        assert response.status_code == 200
        data = response.json()
        assert len(data["departments"]) == 6
        assert len(data["employees"]) == 25
        assert data["employees"][0]["name"] == "Atlas"
        assert data["employees"][0]["permissions"] == ["tasks:plan"]
        assert sum(employee["active"] for employee in data["employees"]) == 5
        assert client.delete("/api/session").status_code == 204
        assert client.get("/api/organization").status_code == 401


def test_workflow_api(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        assert client.post("/api/goals", json={"instruction": "Plan hazırla"}).status_code == 401
        assert client.post("/api/session", json={"username": "patron", "password": "local test password"}).status_code == 204
        assert client.post("/api/goals", json={"instruction": "   "}).status_code == 422
        response = client.post("/api/goals", json={"instruction": "Plan hazırla"})
        assert response.status_code == 201
        assert run_once(engine)
        engine.dispose()
        assert run_once(engine)
        assert not run_once(engine)
        tasks = client.get("/api/goals").json()[0]["tasks"]
        assert [task["status"] for task in tasks] == ["done", "done"]
        assert all(task["result"].startswith("[MOCK]") for task in tasks)
        with Session(engine) as db:
            assert db.scalar(select(func.count()).select_from(InternalMessage)) == 2
            assert db.scalar(select(func.count()).select_from(AuditEvent)) == 5
        goal_id = client.post("/api/goals", json={"instruction": "İptal edilecek"}).json()["id"]
        assert client.delete(f"/api/goals/{goal_id}/tasks").status_code == 204
        assert not run_once(engine)
        assert [task["status"] for task in client.get("/api/goals").json()[0]["tasks"]] == [
            "cancelled", "cancelled",
        ]
    engine.dispose()


def test_worker_retry_and_recovery(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        company = db.scalar(select(Company))
        create_goal(db, company.id, "Toparlanma testi")
    with Session(engine) as db, db.begin():
        task_id, attempt = claim(db)
        assert attempt == 1
        remaining = db.get_one(Task, task_id).lease_until - datetime.now(UTC)
        assert 175 < remaining.total_seconds() <= 180
        assert claim(db) is None
        db.get_one(Task, task_id).lease_until = datetime.now(UTC) - timedelta(seconds=1)
    with Session(engine) as db, db.begin():
        assert claim(db) == (task_id, 2)
        assert not finish(db, task_id, 1, "Eski sonuç")
        assert finish(db, task_id, 2, None)
        assert claim(db) is None
        db.get_one(Task, task_id).available_at = datetime.now(UTC) - timedelta(seconds=1)
    with Session(engine) as db, db.begin():
        assert claim(db) == (task_id, 3)
        assert finish(db, task_id, 3, None)
        assert claim(db) is None
        assert list(db.scalars(select(Task.status).order_by(Task.id))) == ["failed", "cancelled"]
    engine.dispose()


def test_discovery_import(database, monkeypatch):
    monkeypatch.delenv("SERPAPI_ENABLED", raising=False)
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        assert client.get("/api/businesses").status_code == 401
        assert client.post("/api/session", json={"username": "patron", "password": "local test password"}).status_code == 204
        row = {"name": "Örnek Kafe", "category": "Kafe", "city": "İstanbul", "phone": "+90 212 555 00 00"}
        assert client.post("/api/businesses", json=row).json() == {"imported": 1, "duplicates": 0}
        content = "name,category,city,phone\nÖrnek Kafe,Kafe,İstanbul,02125550000\n"
        assert client.post("/api/businesses/csv", json={"content": content}).json() == {"imported": 0, "duplicates": 1}
        assert client.post("/api/businesses/csv", json={"content": "invalid"}).status_code == 422
        query = {"city": "İstanbul", "category": "Kafe"}
        assert client.post("/api/businesses/serpapi", json=query).status_code == 503
        assert client.post("/api/businesses/mock", json=query).json() == {"imported": 1, "duplicates": 0}
        assert client.post("/api/businesses/mock", json=query).json() == {"imported": 0, "duplicates": 1}
        mock, manual = client.get("/api/businesses").json()
        assert mock["source"] == "mock"
        assert mock["score"] == 35
        assert mock["findings"][0]["verification"] == "unverified"
        assert manual["contact_permission"] == "unknown"
        path = f"/api/businesses/{manual['id']}/html"
        result = client.post(path, json={"html": "<title>Kafe</title><img src='menu.png'>"}).json()
        assert result["score"] == 55
        assert result["findings"][-1]["verification"] == "provided_snapshot"
        assert result["findings"][-1]["observed_at"]
        assert client.post(path, json={"html": "<title>Kafe</title>"}).json()["score"] == 45


def test_crm_proposal_and_opt_out(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        assert client.get("/api/leads").status_code == 401
        assert client.post("/api/session", json={"username": "patron", "password": "local test password"}).status_code == 204
        client.post("/api/businesses", json={"name": "Kafe", "category": "Kafe", "city": "Mersin"}).raise_for_status()
        business_id = client.get("/api/businesses").json()[0]["id"]
        lead_id = client.post(f"/api/leads/{business_id}").json()["id"]
        assert client.post(f"/api/leads/{business_id}").json()["id"] == lead_id
        path = f"/api/leads/{lead_id}/proposals"
        assert client.post(path, json={"scope": "Dijital menü", "price_kurus": 0}).status_code == 422
        draft = {"scope": "Dijital menü", "price_kurus": 500_000}
        proposal = client.post(path, json=draft).raise_for_status().json()
        assert proposal["status"] == "awaiting_approval"
        assert client.post(path, json=draft).status_code == 409
        decision = f"{path}/{proposal['id']}/decision"
        assert client.post(decision, json={"status": "approved"}).json() == {"status": "approved"}
        assert client.get("/api/leads").json()[0]["status"] == "qualified"
        assert client.post(decision, json={"status": "approved"}).status_code == 409
        proposal = client.post(path, json=draft).raise_for_status().json()
        assert client.post(f"/api/leads/{lead_id}/opt-out").status_code == 204
        assert client.post(f"{path}/{proposal['id']}/decision", json={"status": "approved"}).status_code == 409
        assert client.post(path, json=draft).status_code == 409
        assert client.get(f"{path}").json()[0]["status"] == "rejected"
        assert len(client.get("/api/services").json()) == 3

        client.post("/api/businesses", json={"name": "Yeni Kafe", "category": "Kafe", "city": "Hatay"}).raise_for_status()
        business_id = client.get("/api/businesses").json()[0]["id"]
        lead_id = client.post(f"/api/leads/{business_id}").json()["id"]
        assert client.post(f"/api/leads/{lead_id}/suggested-proposal").status_code == 201
        record = client.get(f"/api/leads/{lead_id}/proposals").json()[0]
        assert record["price_kurus"] == 500_000
        assert "Yeni Kafe" in record["scope"] and "Fırsat puanı" in record["scope"]


def test_demo_preview_and_export(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        assert client.get("/api/businesses/1/demo?template=restaurant").status_code == 401
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        client.post("/api/businesses", json={"name": "<script>alert(1)</script>", "category": "Kafe", "city": "Mersin"}).raise_for_status()
        business_id = client.get("/api/businesses").json()[0]["id"]
        path = f"/api/businesses/{business_id}/demo"
        for template in ("restaurant", "barber", "beauty", "dental", "veterinary", "wholesale", "clinic", "generic"):
            query = {"template": template}
            html = client.get(path, params=query).raise_for_status()
            assert "<script>" not in html.text
            assert "width=device-width" in html.text
            assert "sandbox" in html.headers["content-security-policy"]
            archive = client.get(path + ".zip", params=query).raise_for_status()
            with ZipFile(BytesIO(archive.content)) as files:
                assert files.namelist() == ["index.html"]
                assert files.read("index.html") == html.content
        assert client.get(path, params={"template": "unknown"}).status_code == 422


def test_opportunity_matching(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        assert client.get("/api/opportunities").status_code == 401
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        payload = {"title": "Backend", "source_url": "https://example.com/job", "skills": ["Python", "SQL", "C++"]}
        row = client.post("/api/opportunities", json=payload).raise_for_status().json()
        assert client.post("/api/opportunities", json=payload).json() == row
        assert client.get("/api/opportunities").json()[0]["source_url"] == payload["source_url"]
        path = f"/api/opportunities/{row['id']}/match"
        match = client.post(path, json={"skills": [" python ", "C++", "C++"]}).raise_for_status().json()
        assert match["score"] == 67
        assert match["matched"] == ["Python", "C++"]
        assert match["missing"] == ["SQL"]
        assert "SQL" not in match["draft"]
        assert client.post(path, json={"skills": [" "]}).status_code == 422


def test_finance_budget_and_receipts(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        client.put("/api/finance/budget", json={"limit_kurus": 1000}).raise_for_status()

        def reserve(reference):
            return client.post("/api/finance/entries?kind=reserved", json={"reference": reference, "amount_kurus": 600})

        with ThreadPoolExecutor(max_workers=2) as workers:
            responses = list(workers.map(reserve, ("task-a", "task-b")))
        assert sorted(response.status_code for response in responses) == [201, 409]
        winner = 0 if responses[0].status_code == 201 else 1
        item = responses[winner].json()
        assert reserve(("task-a", "task-b")[winner]).json() == item
        assert client.put("/api/finance/budget", json={"limit_kurus": 599}).status_code == 409
        client.post(f"/api/finance/reservations/{item['id']}/resolve?kind=expense").raise_for_status()
        client.post("/api/finance/entries?kind=payment", json={"reference": "receipt-1", "amount_kurus": 1500}).raise_for_status()

        client.post("/api/businesses", json={"name": "Kafe", "category": "Kafe", "city": "Mersin"}).raise_for_status()
        business_id = client.get("/api/businesses").json()[0]["id"]
        lead_id = client.post(f"/api/leads/{business_id}").json()["id"]
        client.post(f"/api/leads/{lead_id}/suggested-proposal").raise_for_status()
        snapshot = client.get("/api/finance").raise_for_status().json()
        assert snapshot == {
            "limit_kurus": 1000, "reserved_kurus": 0, "spent_kurus": 600, "available_kurus": 400,
            "received_kurus": 1500, "potential_kurus": 500_000, "net_cash_kurus": 900,
        }


def test_mock_conversation_approval(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        client.post("/api/businesses", json={"name": "Kafe", "category": "Kafe", "city": "Mersin"}).raise_for_status()
        business_id = client.get("/api/businesses").json()[0]["id"]
        lead_id = client.post(f"/api/leads/{business_id}").json()["id"]
        path = f"/api/leads/{lead_id}/conversation"
        assert client.post(path, json={"direction": "inbound", "body": "Bilgi alabilir miyim?"}).json()["state"] == "received"
        payload = {"direction": "outbound", "body": "Merhaba, taslağı hazırlıyoruz."}
        draft = client.post(path, json=payload).json()
        decision = f"{path}/{draft['id']}/approve"
        assert draft["state"] == "awaiting_approval"
        assert client.post(decision, json={"consent_confirmed": False}).status_code == 409
        assert client.post(decision, json={"consent_confirmed": True}).json() == {"state": "mock_sent", "channel": "mock"}
        assert client.post(decision, json={"consent_confirmed": True}).is_success
        assert len(client.get(path).json()) == 2
        pending = client.post(path, json=payload).json()
        client.post(f"/api/leads/{lead_id}/opt-out").raise_for_status()
        assert client.post(f"{path}/{pending['id']}/approve", json={"consent_confirmed": True}).status_code == 409
        assert client.post(path, json=payload).status_code == 409


def test_scheduling_and_emergency_stop(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        company_id = db.scalar(select(Company.id))
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        client.put("/api/operations/schedule", json={"instruction": "Günlük plan", "interval_seconds": 60}).raise_for_status()
        assert not run_once(engine)
        with Session(engine) as db, db.begin():
            db.get_one(Operations, company_id).due_at = datetime.now(UTC) - timedelta(seconds=1)
            task_id, attempt = claim(db)
        assert len(client.get("/api/goals").json()) == 1
        client.put("/api/operations/stop", json={"stopped": True}).raise_for_status()
        with Session(engine) as db, db.begin():
            assert not finish(db, task_id, attempt, "Gecikmiş çıktı")
            assert db.get_one(Task, task_id).status == "cancelled"
            db.get_one(Operations, company_id).due_at = datetime.now(UTC) - timedelta(seconds=1)
        assert not run_once(engine)
        assert len(client.get("/api/goals").json()) == 1
        client.put("/api/operations/stop", json={"stopped": False}).raise_for_status()
        assert run_once(engine)
        assert run_once(engine)
        assert not run_once(engine)
        assert len(client.get("/api/goals").json()) == 2
        assert client.delete("/api/operations/schedule").status_code == 204
    engine.dispose()


def test_pilot_report_counts_only_reviewed_sourced_records(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        client.post("/api/businesses/mock", json={"city": "Mersin", "category": "Kafe"}).raise_for_status()
        mock = client.get("/api/businesses").json()[0]["id"]
        review = {"verified": True, "note": "Test ortamında kaynak inceleme kararı"}
        assert client.put(f"/api/businesses/{mock}/pilot-review", json=review).status_code == 409
        client.post("/api/businesses", json={
            "name": "Kafe", "category": "Kafe", "city": "Mersin", "source_url": "https://example.com/listing",
        }).raise_for_status()
        assert client.get("/api/pilot/report").json()["observed"] == {
            "sourced_businesses": 1, "verified_businesses": 0, "qualified_leads": 0, "proposal_drafts": 0,
        }
        business_id = client.get("/api/businesses").json()[0]["id"]
        client.put(f"/api/businesses/{business_id}/pilot-review", json=review).raise_for_status()
        lead_id = client.post(f"/api/leads/{business_id}").json()["id"]
        proposal = client.post(f"/api/leads/{lead_id}/suggested-proposal").json()["id"]
        client.post(f"/api/leads/{lead_id}/proposals/{proposal}/decision", json={"status": "approved"}).raise_for_status()
        assert client.get("/api/pilot/report").json()["observed"] == {
            "sourced_businesses": 1, "verified_businesses": 1, "qualified_leads": 1, "proposal_drafts": 1,
        }


def test_evren_worker_assignment_and_audit(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    request_count = 0

    def provider(request):
        nonlocal request_count
        request_count += 1
        request_data = json.loads(request.content)
        if "evidence" in request_data["messages"][1]["content"]:
            result = {"result": "Veritabanı özetini inceleme sonucu", "external_execution": False}
        else:
            result = MockPlanner().plan("Kapsamı incele")
        return httpx.Response(200, json={
            "choices": [{"message": {"content": json.dumps(result)}}],
            "usage": {"prompt_tokens": 200, "completion_tokens": 50, "total_tokens": 250},
        })

    with (
        TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client,
    ):
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        client.put("/api/token-budgets/0", json={"limit_tokens": 16000}).raise_for_status()
        goal = client.post("/api/goals", json={"instruction": "Kapsamı incele"}).json()["id"]
        mock_evren = (EvrenClient("test-credential", httpx.MockTransport(provider)), "example")
        assert run_once(engine, evren=mock_evren)
        assert run_once(engine, evren=mock_evren)
        assert not run_once(engine, evren=mock_evren)
        assert request_count == 1
        usage = client.get(f"/api/goals/{goal}/provider-usage").json()
        assert usage[0]["status"] == "ok" and usage[0]["total_tokens"] == 250 and usage[0]["provider"] == "EVREN"
        assignments = client.get(f"/api/goals/{goal}/assignments").json()
        assert [row["department"] for row in assignments] == ["Pazarlama", "Finans"]
        budgets = client.get("/api/token-budgets").raise_for_status().json()
        assert budgets["company"]["reported_tokens"] == 250
        finance_id = next(row["id"] for row in budgets["departments"] if row["name"] == "Finans")
        client.put(f"/api/token-budgets/{finance_id}", json={"limit_tokens": 8000}).raise_for_status()
        run_finance = f"/api/assignments/{assignments[1]['id']}/run"
        enqueued = client.post(run_finance).raise_for_status().json()
        assert client.post(run_finance).json() == enqueued
        assert run_once(engine, evren=mock_evren)
        assert request_count == 2
        client.post(f"/api/assignments/{assignments[0]['id']}/run").raise_for_status()
        assert run_once(engine, evren=mock_evren)
        assert request_count == 2
        result = client.get(f"/api/goals/{goal}/assignments").json()
        assert [row["status"] for row in result] == ["failed", "completed"]
        assert result[1]["output"] == "Veritabanı özetini inceleme sonucu"
        budgets = client.get("/api/token-budgets").raise_for_status().json()
        assert budgets["company"]["reported_tokens"] == 500
        assert next(row for row in budgets["departments"] if row["id"] == finance_id)["reported_tokens"] == 250
    engine.dispose()


def test_pilot_csv_batch_validation(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    header = "name,category,city,source_url\n"
    rows = [
        f"Kafe {number},Kafe,Mersin,https://example.com/listing/{number}\n"
        for number in range(11)
    ]
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        path = "/api/pilot/import-csv"
        for data in (
            {"content": header + rows[0], "source_permitted": False},
            {"content": header + "".join(rows), "source_permitted": True},
            {"content": header + "Kafe,Kafe,Mersin,\n", "source_permitted": True},
        ):
            assert client.post(path, json=data).status_code == 422
        assert client.get("/api/pilot/report").json()["observed"]["sourced_businesses"] == 0
        assert client.post(path, json={"content": header + "".join(rows[:10]), "source_permitted": True}
                           ).raise_for_status().json()["imported"] == 10
        observed = client.get("/api/pilot/report").json()["observed"]
        assert observed["sourced_businesses"] == 10 and observed["verified_businesses"] == 0


def test_pilot_serpapi_import_is_opt_in_and_bounded(database, monkeypatch):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    engine.dispose()
    monkeypatch.delenv("SERPAPI_ENABLED", raising=False)
    calls = []

    def provider(client, key, city, category):
        calls.append((city, category))
        return [Listing(name=f"Kafe {i}", city=city, category=category,
                        source_url=f"https://example.com/listing/{i}") for i in range(15)]

    monkeypatch.setattr("backend.api.search_serpapi", provider)
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        path = "/api/pilot/discover"
        query = {"city": "Mersin", "category": "Kafe"}
        assert client.post(path, json={**query, "source_permitted": False}).status_code == 422
        assert client.post(path, json={**query, "source_permitted": True}).status_code == 503
        assert calls == []
        monkeypatch.setenv("SERPAPI_ENABLED", "1")
        monkeypatch.setenv("SERPAPI_API_KEY", "test-inactive-credential")
        assert client.post(path, json={**query, "source_permitted": True}).json()["imported"] == 10
        assert calls == [("Mersin", "Kafe")]
        assert client.get("/api/pilot/report").json()["observed"]["verified_businesses"] == 0


def test_daily_token_budget_reserves_unknown_usage(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        company_id = db.scalar(select(Company.id))
        db.add(DailyTokenBudget(company_id=company_id, scope=0, limit_tokens=8000))
        goal = create_goal(db, company_id, "Plan")
        db.flush()
        task = db.scalar(select(Task).where(Task.goal_id == goal.id, Task.kind == "mock_plan"))
        db.add(ProviderUsage(task_id=task.id, model="simulated", status="timeout"))
        db.flush()
        assert daily_usage(db, company_id) == {
            "reported_tokens": 0, "unconfirmed_calls": 1, "reserved_tokens": 8000, "limit_tokens": 8000,
        }
        assert not permits_call(db, company_id)
        usage = db.get_one(ProviderUsage, task.id)
        usage.created_at -= timedelta(days=1)
        db.flush()
        assert daily_usage(db, company_id)["reserved_tokens"] == 0
        assert permits_call(db, company_id)
    engine.dispose()


def test_evren_timeout_is_visible_and_logs_do_not_include_secrets(database, caplog):
    import logging

    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")

    def handler(request):
        raise httpx.ReadTimeout("sentinel-secret", request=request)

    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        client.put("/api/token-budgets/0", json={"limit_tokens": 8000}).raise_for_status()
        goal = client.post("/api/goals", json={"instruction": "sentinel-private-prompt"}).json()["id"]
        with caplog.at_level(logging.INFO, logger="aisirket.worker"):
            assert run_once(engine, evren=(EvrenClient("sentinel-secret", httpx.MockTransport(handler)), "example"))
            assert run_once(engine)
        task = client.get("/api/goals").json()[0]["tasks"][0]
        assert task["evren_status"] == "timeout"
        assert task["result"].startswith("[MOCK] ")
        assert client.get(f"/api/goals/{goal}/provider-usage").json()[0]["status"] == "timeout"
        assert '"evren_status": "timeout"' in caplog.text
        assert "sentinel-secret" not in caplog.text
        assert "sentinel-private-prompt" not in caplog.text
    engine.dispose()


def test_evren_http_diagnostics_survive_worker_database_and_api(database, caplog):
    import logging
    from urllib.parse import quote

    secret = "sentinel-api-secret-credential"
    private = "sentinel-private-customer-evidence"
    request_id = "847b83a4-2c40-4948-a91c-2fb4d88f5679"
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")

    def handler(request):
        assert request.headers["Authorization"] == "Bearer " + secret
        return httpx.Response(422, headers={"x-request-id": request_id}, json={
            "error": {"code": "unsupported_parameter", "param": "response_format",
                      "message": f"Bearer {secret} {private} {quote(private)}"},
            "input": {"messages": private, "authorization": secret},
        })

    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        client.put("/api/token-budgets/0", json={"limit_tokens": 8000}).raise_for_status()
        goal = client.post("/api/goals", json={"instruction": private}).json()["id"]
        with caplog.at_level(logging.INFO, logger="aisirket.worker"):
            assert run_once(engine, evren=(EvrenClient(secret, httpx.MockTransport(handler)), "example"))
            assert run_once(engine)
        task = client.get("/api/goals").json()[0]["tasks"][0]
        assert task["evren_status"] == "http_error" and task["result"].startswith("[MOCK] ")
        usage = client.get(f"/api/goals/{goal}/provider-usage").json()[0]
        assert usage["http_status"] == 422 and usage["request_id"] == request_id
        assert usage["error_code"] == "unsupported_parameter"
        assert usage["error_message"] and len(usage["error_message"]) <= 256
        assert usage["total_tokens"] is None
        diagnostic = {key: usage[key] for key in ("http_status", "request_id", "error_code", "error_message")}
        for sensitive in (secret, private, quote(private), "Bearer "):
            assert sensitive not in json.dumps(diagnostic)
            assert sensitive not in caplog.text
        assert request_id in caplog.text and '"http_status": 422' in caplog.text
        with Session(engine) as db:
            row = db.scalar(select(ProviderUsage).where(ProviderUsage.request_id == request_id))
            assert row is not None and row.http_status == 422
            assert daily_usage(db, 1)["reserved_tokens"] == 8000
    engine.dispose()


def test_idle_stopped_company_takes_no_advisory_locks(database):
    from sqlalchemy import event
    from sqlalchemy.engine import Engine
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        company_id = db.scalar(select(Company.id))
        create_goal(db, company_id, "Kuyrukta bekleyen hedef")  # queued görevler
        operation = db.get(Operations, company_id) or Operations(company_id=company_id)
        db.add(operation)
        operation.stopped, operation.instruction, operation.interval_seconds = True, None, None
        operation.due_at = datetime.now(UTC) - timedelta(minutes=5)  # eski, talimatsız operasyon
    locks = {"n": 0}

    def count(conn, cursor, statement, *args):
        if "pg_advisory_xact_lock" in statement and conn.engine.url.database == engine.url.database:
            locks["n"] += 1

    event.listen(Engine, "before_cursor_execute", count)
    try:
        for _ in range(3):
            with Session(engine) as db, db.begin():
                assert claim(db) is None
        assert locks["n"] == 0
        with Session(engine) as db, db.begin():  # durdurma kalkınca iş normal şekilde alınır
            db.get_one(Operations, company_id).stopped = False
        with Session(engine) as db, db.begin():
            assert claim(db) is not None
        assert locks["n"] == 1
    finally:
        event.remove(Engine, "before_cursor_execute", count)
    engine.dispose()


def test_legacy_serpapi_endpoint_shares_the_global_daily_limit(database, monkeypatch):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
    calls = []

    def provider(client, key, city, category):
        calls.append(city)
        return [Listing(name=f"Kafe {len(calls)}", city=city, category=category,
                        source_url="https://example.com/listing/1")]

    monkeypatch.setattr("backend.api.search_serpapi", provider)
    monkeypatch.setenv("SERPAPI_ENABLED", "1")
    monkeypatch.setenv("SERPAPI_API_KEY", "test-inactive-credential")
    query = {"city": "Mersin", "category": "Kafe"}
    with TestClient(create_app(database, "integration-test-key-" * 3), base_url="https://testserver") as client:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        monkeypatch.setenv("SERPAPI_DAILY_LIMIT", "0")  # sınır yok: eski davranış (yalnız SERPAPI_ENABLED kapısı)
        for _ in range(3):
            assert client.post("/api/businesses/serpapi", json=query).status_code == 200
        with Session(engine) as db:
            assert db.scalar(select(IntegrationUsage.calls)) is None  # sayaç yazılmadı
        monkeypatch.setenv("SERPAPI_DAILY_LIMIT", "2")
        assert client.post("/api/businesses/serpapi", json=query).status_code == 200
        assert client.post("/api/businesses/serpapi", json=query).status_code == 200
        before = len(calls)
        blocked = client.post("/api/businesses/serpapi", json=query)
        assert blocked.status_code == 429 and len(calls) == before  # sağlayıcı çağrılmadı
        assert client.post("/api/pilot/discover", json={**query, "source_permitted": True}).status_code == 429
        with Session(engine) as db:
            assert db.scalar(select(IntegrationUsage.calls)) == 2
    engine.dispose()
