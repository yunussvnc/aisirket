import hashlib
import hmac
import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend import instagram, instagram_api
from backend.api import create_app
from backend.models import Company, GoalRun, InstagramMessage, Operations, User
from backend.security import hash_password
from backend.seed import seed

CONFIG = instagram.Settings(True, False, 1, "17841441636441056", "fake-access-token",
                            "fake-app-secret-123456", "fake-verification-token-123456789012345", api_mode="instagram")


def notification(mid="mid.1", **patch):
    event = {"sender": {"id": "12345"}, "recipient": {"id": CONFIG.account_id},
             "timestamp": int(datetime.now(UTC).timestamp() * 1000), "message": {"mid": mid, "text": "Merhaba"}}
    event.update(patch)
    return {"object": "instagram", "entry": [{"id": CONFIG.account_id, "messaging": [event]}]}


def signed(payload, config=CONFIG):
    body = json.dumps(payload).encode()
    return body, "sha256=" + hmac.new(config.app_secret.encode(), body, hashlib.sha256).hexdigest()


def test_signature_challenge_and_closed_defaults():
    assert not instagram.Settings().ready
    assert CONFIG.access_token not in repr(CONFIG)
    assert CONFIG.app_secret not in repr(CONFIG)
    assert instagram.challenge(CONFIG, "subscribe", CONFIG.verify_token, "12345") == "12345"
    for args in [(CONFIG, "subscribe", "wrong", "123"), (CONFIG, "subscribe", CONFIG.verify_token, "<script>")]:
        with pytest.raises(instagram.InstagramError, match="verification_failed"):
            instagram.challenge(*args)
    with pytest.raises(instagram.InstagramError, match="invalid_signature"):
        instagram.parse_webhook(CONFIG, b"{}", "sha256=wrong")


@pytest.mark.parametrize("payload", [None, [], {"object": "wrong"}, {"object": "instagram", "entry": None},
                                   {"object": "instagram", "entry": [None]}])
def test_malformed_signed_payloads(payload):
    with pytest.raises(instagram.InstagramError, match="invalid_payload"):
        instagram.parse_webhook(CONFIG, *signed(payload))


def test_filter_scope_echo_receipts_attachments_and_duplicates():
    payload = notification()
    entry = payload["entry"][0]
    event = entry["messaging"][0]
    entry["messaging"].extend([event, {**event, "message": {"mid": "echo", "text": "sent", "is_echo": True}},
                               {**event, "message": {}, "read": {"mid": "mid.1"}},
                               {**event, "recipient": {"id": "999"}},
                               {**event, "message": {"mid": "media", "attachments": [{"payload": {"url": "http://127.0.0.1"}}]}}])
    payload["entry"].append({**entry, "id": "other"})
    result = instagram.parse_webhook(CONFIG, *signed(payload))
    assert [r.message_id for r in result] == ["mid.1", "media"]
    assert result[1].kind == "attachment"  # attachment URLs are never fetched/stored
    with pytest.raises(instagram.InstagramError, match="invalid_payload"):
        instagram.parse_webhook(CONFIG, *signed(notification(timestamp="not a timestamp")))
    with pytest.raises(instagram.InstagramError, match="invalid_payload"):
        instagram.parse_webhook(CONFIG, *signed(notification(timestamp=10**100)))
    with pytest.raises(instagram.InstagramError, match="body_too_large"):
        instagram.parse_webhook(CONFIG, b" " * (instagram.MAX_BODY + 1), "")


def test_send_contract_no_redirects_and_utf8_window_limits():
    now = datetime.now(UTC)
    incoming = instagram.Incoming("m", "12345", "hi", now)
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"message_id": "reply.1"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(instagram.InstagramError, match="sending_disabled"):
            instagram.send_reply(CONFIG, incoming, "hi", client, now)
        config = replace(CONFIG, send_enabled=True)
        with pytest.raises(instagram.InstagramError, match="reply_window_closed"):
            instagram.send_reply(config, incoming, "hi", client, now + timedelta(hours=24))
        with pytest.raises(instagram.InstagramError, match="invalid_reply"):
            instagram.send_reply(config, incoming, "ş" * 501, client, now)
        assert not calls
        assert instagram.send_reply(config, incoming, "Yanıt", client, now) == "reply.1"
    assert len(calls) == 1
    assert str(calls[0].url) == f"https://graph.instagram.com/v27.0/{CONFIG.account_id}/messages"
    assert json.loads(calls[0].content)["recipient"]["id"] == incoming.sender_id
    assert calls[0].headers["authorization"] == "Bearer " + CONFIG.access_token


@pytest.mark.parametrize("mode,host,payload", [
    ("unified", "graph.facebook.com", {"data": [{"id": CONFIG.account_id, "username": "butikai.app"}]}),
    ("instagram", "graph.instagram.com", {"user_id": CONFIG.account_id, "username": "butikai.app"}),
])
def test_login_modes_use_correct_fixed_host_and_identity(mode, host, payload):
    config = replace(CONFIG, api_mode=mode, send_enabled=True)
    calls = []
    def handler(request):
        calls.append(request)
        assert request.url.host == host
        assert CONFIG.access_token not in str(request.url)
        if request.method == "GET":
            return httpx.Response(200, json=payload)
        return httpx.Response(200, json={"message_id": "reply"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        # Token verification does not need the webhook secret.
        assert instagram.check_account(replace(config, app_secret=""), client) == "butikai.app"
        assert instagram.send_reply(config, instagram.Incoming("mid", "12345", "hi", datetime.now(UTC)), "Hi", client) == "reply"
    assert calls[0].url.path == ("/v27.0/me/assigned_instagram_accounts" if mode == "unified" else "/v27.0/me")
    assert not replace(config, api_mode="https://bad.example").ready


@pytest.mark.parametrize("code,payload,error", [
    (302, {}, "token_or_permissions_rejected"), (400, {}, "token_or_permissions_rejected"),
    (200, {"data": [{"id": "another", "username": "other"}]}, "account_not_granted"),
    (200, [], "invalid_account_response"),
])
def test_identity_errors_are_secret_free(code, payload, error):
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(code, json=payload))) as client:
        with pytest.raises(instagram.InstagramError, match=error):
            instagram.check_account(replace(CONFIG, api_mode="unified"), client)


@pytest.mark.parametrize("code,error", [(302, "provider_rejected"), (400, "provider_rejected"),
                                      (429, "delivery_unknown"), (500, "delivery_unknown")])
def test_provider_errors_never_leak_or_retry(code, error):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(code, headers={"location": "https://bad.example"}, text=CONFIG.access_token)
    incoming = instagram.Incoming("m", "12345", "hi", datetime.now(UTC))
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(instagram.InstagramError, match=error):
            instagram.send_reply(replace(CONFIG, send_enabled=True), incoming, "hi", client)
    assert len(calls) == 1


@pytest.fixture
def env(database, monkeypatch):
    for name, value in {"INSTAGRAM_ENABLED": "1", "INSTAGRAM_SEND_ENABLED": "0", "INSTAGRAM_COMPANY_ID": "1",
                        "INSTAGRAM_ACCOUNT_ID": CONFIG.account_id, "INSTAGRAM_ACCESS_TOKEN": CONFIG.access_token,
                        "META_APP_SECRET": CONFIG.app_secret, "META_WEBHOOK_VERIFY_TOKEN": CONFIG.verify_token,
                        "INSTAGRAM_API_MODE": "instagram"}.items():
        monkeypatch.setenv(name, value)
    engine = create_engine(database)
    with Session(engine) as db, db.begin():
        seed(db, "patron", "local test password")
        company = Company(name="Other")
        db.add(company)
        db.flush()
        db.add(User(company_id=company.id, username="other", password_hash=hash_password("other password")))
    app = create_app(database, "test-session-key-" * 4)
    with TestClient(app, base_url="https://testserver") as client, TestClient(app, base_url="https://testserver") as other:
        client.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        other.post("/api/session", json={"username": "other", "password": "other password"}).raise_for_status()
        yield engine, app, client, other
    engine.dispose()


def deliver(client, payload=None):
    body, signature = signed(payload or notification())
    return client.post("/webhooks/instagram", content=body, headers={"x-hub-signature-256": signature})


def test_durable_inbox_authorization_dedup_and_atlas(env):
    engine, app, client, other = env
    assert client.get("/webhooks/instagram", params={"hub.mode": "subscribe", "hub.verify_token": CONFIG.verify_token,
                                                  "hub.challenge": "12345"}).text == "12345"
    assert client.get("/webhooks/instagram").status_code == 403
    assert client.post("/webhooks/instagram", content=b"{}").status_code == 403
    assert deliver(client).status_code == deliver(client).status_code == 200
    assert client.post("/webhooks/instagram", content=b"x" * 256001).status_code == 413
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(InstagramMessage)) == 1
    messages = client.get("/api/integrations/instagram/messages").json()
    mid = messages[0]["id"]
    assert other.get("/api/integrations/instagram/messages").json() == []
    assert other.get("/api/integrations/instagram").json()["account_id"] is None
    assert other.post(f"/api/integrations/instagram/messages/{mid}/atlas").status_code == 404
    goal = client.post(f"/api/integrations/instagram/messages/{mid}/atlas").json()
    assert goal == client.post(f"/api/integrations/instagram/messages/{mid}/atlas").json()
    with Session(engine) as db:
        assert db.scalar(select(GoalRun).where(GoalRun.goal_id == goal["goal_id"])).max_tool_calls == 0
    assert client.post(f"/api/integrations/instagram/messages/{mid}/reply", json={"text": "Hi"}).status_code == 409
    with TestClient(app) as anon:
        assert anon.get("/api/integrations/instagram").status_code == 401
        assert anon.get("/api/integrations/instagram/messages").status_code == 401
    serialized = client.get("/api/integrations/instagram").text
    assert CONFIG.access_token not in serialized and CONFIG.verify_token not in serialized
    # Same DB, new application instance: message survives a process restart.
    with TestClient(create_app(engine.url.render_as_string(hide_password=False), "different-session-key" * 4), base_url="https://testserver") as restarted:
        restarted.post("/api/session", json={"username": "patron", "password": "local test password"}).raise_for_status()
        assert len(restarted.get("/api/integrations/instagram/messages").json()) == 1


def test_reply_reserves_before_network_and_cannot_duplicate(env, monkeypatch):
    engine, app, client, other = env
    deliver(client)
    mid = client.get("/api/integrations/instagram/messages").json()[0]["id"]
    route = f"/api/integrations/instagram/messages/{mid}/reply"
    monkeypatch.setenv("INSTAGRAM_SEND_ENABLED", "1")
    assert other.post(route, json={"text": "Hi"}).status_code == 404
    calls = []
    def fake_send(config, incoming, text, http):
        with Session(engine) as db:
            assert db.get(InstagramMessage, mid).reply_status == "sending"
        # Simulate a competing patron request while the first is in flight.
        assert client.post(route, json={"text": "Duplicate"}).status_code == 409
        calls.append(text)
        raise instagram.InstagramError("delivery_unknown")
    monkeypatch.setattr(instagram_api.instagram, "send_reply", fake_send)
    assert client.post(route, json={"text": "ş" * 501}).status_code == 422
    with Session(engine) as db, db.begin():
        db.add(Operations(company_id=1, stopped=True))
    assert client.post(route, json={"text": "Hi"}).status_code == 409
    with Session(engine) as db, db.begin():
        db.get(Operations, 1).stopped = False
    assert client.post(route, json={"text": "Hi"}).json()["reply_status"] == "unknown"
    assert client.post(route, json={"text": "Hi"}).status_code == 409
    assert calls == ["Hi"]


def test_unconfigured_account_mapping_and_expired_reply(env, monkeypatch):
    engine, app, client, other = env
    monkeypatch.setenv("INSTAGRAM_COMPANY_ID", "999")
    assert deliver(client).status_code == 503
    monkeypatch.setenv("INSTAGRAM_COMPANY_ID", "1")
    assert deliver(client, notification(timestamp=int((datetime.now(UTC)-timedelta(hours=25)).timestamp()*1000))).status_code == 200
    mid = client.get("/api/integrations/instagram/messages").json()[0]["id"]
    monkeypatch.setenv("INSTAGRAM_SEND_ENABLED", "1")
    assert client.post(f"/api/integrations/instagram/messages/{mid}/reply", json={"text": "Hi"}).status_code == 409
    monkeypatch.setenv("INSTAGRAM_ENABLED", "0")
    assert deliver(client).status_code == 503
    assert client.get("/webhooks/instagram").status_code == 503

