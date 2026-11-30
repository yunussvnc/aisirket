"""Şifre değiştirme (POST /api/session/password) testleri."""

import logging

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend.api import create_app
from backend.models import Company, User
from backend.security import hash_password
from backend.seed import seed

KEY = "integration-test-key-" * 3
OLD = "local test password"
NEW = "yepyeni-uzun-parola-123"


@pytest.fixture
def env(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", OLD)
        partner = Company(name="Başka Şirket")
        db.add(partner)
        db.flush()
        db.add(User(company_id=partner.id, username="other", password_hash=hash_password("other test password")))
    app = create_app(database, KEY)
    yield engine, app
    engine.dispose()


def login(app, username="patron", password=OLD):
    client = TestClient(app, base_url="https://testserver")
    return client, client.post("/api/session", json={"username": username, "password": password})


def change(client, current=OLD, new=NEW):
    return client.post("/api/session/password", json={"current_password": current, "new_password": new})


def test_requires_session(env):
    _, app = env
    with TestClient(app, base_url="https://testserver") as anonymous:
        assert change(anonymous).status_code == 401


def test_wrong_current_short_and_same_password_rejected_without_echo(env):
    _, app = env
    client, response = login(app)
    assert response.status_code == 204
    wrong = change(client, current="yanlis parola degeri")
    short = change(client, new="kisa-parola")
    same = change(client, new=OLD)
    assert wrong.status_code == 400 and short.status_code == 400 and same.status_code == 400
    for reply in (wrong, short, same):
        assert OLD not in reply.text and "kisa-parola" not in reply.text and "yanlis parola" not in reply.text
    assert login(app)[1].status_code == 204  # parola değişmedi


def test_success_switches_password_keeps_this_session_and_revokes_others(env, caplog):
    _, app = env
    other_session, _ = login(app)
    client, _ = login(app)
    with caplog.at_level(logging.DEBUG):
        reply = change(client)
    assert reply.status_code == 204 and NEW not in reply.text and OLD not in reply.text
    assert NEW not in caplog.text and OLD not in caplog.text
    assert "company_session" in reply.headers["set-cookie"] and "HttpOnly" in reply.headers["set-cookie"]
    assert "SameSite=strict" in reply.headers["set-cookie"] or "samesite=strict" in reply.headers["set-cookie"].lower()
    assert client.get("/api/organization").status_code == 200  # bu oturum sürer
    assert other_session.get("/api/organization").status_code == 401  # diğer oturum kapandı
    assert login(app, password=OLD)[1].status_code == 401
    assert login(app, password=NEW)[1].status_code == 204


def test_change_only_affects_own_company_user(env):
    engine, app = env
    client, _ = login(app)
    assert change(client).status_code == 204
    other, response = login(app, "other", "other test password")
    assert response.status_code == 204 and other.get("/api/organization").status_code == 200
    from backend.security import verify_password
    with Session(engine) as db:
        assert verify_password("other test password", db.scalar(select(User.password_hash).where(User.username == "other")))


class Clock:
    def __init__(self):
        self.now = 1000.0

    def __call__(self):
        return self.now


@pytest.fixture
def timed(database):
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", OLD)
    clock = Clock()
    yield create_app(database, KEY, clock=clock), clock
    engine.dispose()


def test_turkish_characters_change_and_same_password_rejected(env):
    _, app = env
    turkish_old, turkish_new = "şğıüöç-eski-parola-1", "ŞĞİÜÖÇ-yeni-parola-2"
    client, _ = login(app)
    assert change(client, new=turkish_old).status_code == 204
    assert change(client, current=turkish_old, new=turkish_old).status_code == 400  # 500 değil
    assert change(client, current=turkish_old, new=turkish_new).status_code == 204
    assert login(app, password=turkish_new)[1].status_code == 204


def test_login_has_no_app_level_lock_so_proxy_cannot_be_abused(timed):
    app, _ = timed
    for _ in range(8):
        assert login(app, password="yanlis")[1].status_code == 401
    assert login(app)[1].status_code == 204  # kaba kuvvet sınırı nginx'te; uygulama kilidi yok


def test_password_change_locks_after_five_wrong_current(timed):
    app, clock = timed
    client, _ = login(app)
    for _ in range(5):
        assert change(client, current="yanlis parola degeri").status_code == 400
    assert change(client).status_code == 429  # doğru mevcut parola bile
    clock.now += 15 * 60 + 1
    assert change(client).status_code == 204


def test_limiter_memory_is_bounded(monkeypatch):
    from backend import api
    monkeypatch.setattr(api, "MAX_TRACKED", 50)
    limiter = api.AttemptLimiter(Clock())
    for number in range(500):
        limiter.fail(("password", str(number)))
    assert len(limiter.state) <= 50


def test_validation_error_does_not_echo_password(env):
    _, app = env
    client, _ = login(app)
    secret = "gizli-parola-yansimasin"
    bad = client.post("/api/session", json={"username": ["x"], "password": {"a": secret}})
    bad2 = client.post("/api/session/password", json={"current_password": {"a": secret}, "new_password": 5})
    for reply in (bad, bad2):
        assert reply.status_code == 422 and secret not in reply.text and '"input"' not in reply.text
        assert set(reply.json()["detail"][0]) == {"loc", "msg", "type"}
