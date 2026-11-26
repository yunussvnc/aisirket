from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from backend.api import create_app
from backend.models import Company, User
from backend.security import hash_password
from backend.seed import seed


def test_tenant_isolation_across_workflows(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        partner = Company(name="Başka Şirket")
        db.add(partner)
        db.flush()
        db.add(User(company_id=partner.id, username="other", password_hash=hash_password("other test password")))
    engine.dispose()
    app = create_app(database, "integration-test-key-" * 3)
    with TestClient(app, base_url="https://testserver") as owner, TestClient(app, base_url="https://testserver") as other:
        owner.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        other.post("/api/session", json={"username": "other", "password": "other test password"}).raise_for_status()
        owner.post("/api/businesses", json={"name": "Kafe", "category": "Kafe", "city": "Hatay"}).raise_for_status()
        business = owner.get("/api/businesses").json()[0]["id"]
        lead = owner.post(f"/api/leads/{business}").json()["id"]
        opportunity = owner.post("/api/opportunities", json={
            "title": "Python", "source_url": "https://example.com/job", "skills": ["Python"],
        }).json()["id"]
        goal = owner.post("/api/goals", json={"instruction": "Plan"}).json()["id"]
        owner.put("/api/finance/budget", json={"limit_kurus": 200}).raise_for_status()
        reserve = owner.post("/api/finance/entries?kind=reserved", json={
            "reference": "private", "amount_kurus": 100,
        }).json()["id"]
        for resource in ("businesses", "leads", "opportunities", "goals"):
            assert other.get(f"/api/{resource}").json() == []
        assert other.get(f"/api/businesses/{business}/demo?template=restaurant").status_code == 404
        assert other.post(f"/api/leads/{business}").status_code == 404
        assert other.post(f"/api/leads/{lead}/suggested-proposal").status_code == 404
        assert other.get(f"/api/leads/{lead}/conversation").status_code == 404
        assert other.post(f"/api/opportunities/{opportunity}/match", json={"skills": ["Python"]}).status_code == 404
        assert other.delete(f"/api/goals/{goal}/tasks").status_code == 404
        assert other.get("/api/finance").headers["cache-control"] == "private, no-store"
        assert "frame-ancestors" in other.get("/").headers["content-security-policy"]
        assert other.get("/api/finance").json()["reserved_kurus"] == 0
        assert other.post(f"/api/finance/reservations/{reserve}/resolve?kind=expense").status_code == 404
