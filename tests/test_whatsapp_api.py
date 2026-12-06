import hashlib
import hmac
import json
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import Session

from backend import whatsapp_api, whatsapp_cloud
from backend.api import create_app
from backend.models import Company, Operations, User, WhatsAppMessage
from backend.security import hash_password
from backend.seed import seed

PHONE_ID = "123456789012345"
SECRET = "fake-app-secret-123456"
VERIFY = "fake-verification-token-123456789012345"
TOKEN = "fake-access-token"


def notification(message_id="wamid.1", sender="905551112233", text="Merhaba", stamp=None, phone_id=PHONE_ID):
    stamp = stamp or datetime.now(UTC)
    message = {"from": sender, "id": message_id, "timestamp": str(int(stamp.timestamp())),
               "type": "text", "text": {"body": text}}
    return {"object": "whatsapp_business_account", "entry": [{"id": "1", "changes": [{"field": "messages", "value": {
        "messaging_product": "whatsapp", "metadata": {"phone_number_id": phone_id}, "messages": [message]}}]}]}


def deliver(client, payload=None, secret=SECRET):
    body = json.dumps(payload or notification()).encode()
    signature = "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return client.post(whatsapp_api.WEBHOOK_PATH, content=body, headers={"x-hub-signature-256": signature})


@pytest.fixture
def env(database, monkeypatch):
    for name, value in {"WHATSAPP_ENABLED": "1", "WHATSAPP_SEND_ENABLED": "0", "WHATSAPP_COMPANY_ID": "1",
                        "WHATSAPP_PHONE_NUMBER_ID": PHONE_ID, "WHATSAPP_ACCESS_TOKEN": TOKEN,
                        "META_APP_SECRET": SECRET, "META_WEBHOOK_VERIFY_TOKEN": VERIFY}.items():
        monkeypatch.setenv(name, value)
    for name in ("WHATSAPP_APP_SECRET", "WHATSAPP_VERIFY_TOKEN", "WHATSAPP_GRAPH_VERSION"):
        monkeypatch.delenv(name, raising=False)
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


def test_settings_share_meta_secrets_and_default_graph_version(monkeypatch):
    monkeypatch.setenv("META_APP_SECRET", SECRET)
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "")
    monkeypatch.delenv("WHATSAPP_GRAPH_VERSION", raising=False)
    monkeypatch.setenv("WHATSAPP_COMPANY_ID", "12x")
    config = whatsapp_cloud.Settings.from_env()
    assert config.app_secret == SECRET and config.graph_version == "v27.0" and config.company_id == 0
    monkeypatch.setenv("WHATSAPP_APP_SECRET", "dedicated-secret-123456")
    assert whatsapp_cloud.Settings.from_env().app_secret == "dedicated-secret-123456"
    assert SECRET not in repr(config)


def test_verified_durable_inbox_scope_and_dedup(env):
    engine, app, client, other = env
    path = whatsapp_api.WEBHOOK_PATH
    assert client.get(path, params={"hub.mode": "subscribe", "hub.verify_token": VERIFY,
                                    "hub.challenge": "98765"}).text == "98765"
    assert client.get(path, params={"hub.mode": "subscribe", "hub.verify_token": "wrong",
                                    "hub.challenge": "98765"}).status_code == 403
    assert client.post(path, content=b"{}").status_code == 403
    assert deliver(client, secret="another-secret-123456").status_code == 403
    assert deliver(client).status_code == deliver(client).status_code == 200
    assert deliver(client, notification("wamid.2", phone_id="999")).status_code == 200  # other number: ignored
    assert client.post(path, content=b"x" * 256001).status_code == 413
    with Session(engine) as db:
        assert db.scalar(select(func.count()).select_from(WhatsAppMessage)) == 1
    messages = client.get("/api/integrations/whatsapp/messages").json()
    assert [(m["sender"], m["text"], m["reply_status"]) for m in messages] == [("905551112233", "Merhaba", "none")]
    assert other.get("/api/integrations/whatsapp/messages").json() == []
    assert other.get("/api/integrations/whatsapp").json()["phone_id"] is None
    status = client.get("/api/integrations/whatsapp")
    assert status.json()["configured"] is True and status.json()["send_enabled"] is False
    assert TOKEN not in status.text and VERIFY not in status.text and SECRET not in status.text
    assert client.post(f"/api/integrations/whatsapp/messages/{messages[0]['id']}/reply",
                       json={"text": "Merhaba"}).status_code == 409
    with TestClient(app) as anon:
        assert anon.get("/api/integrations/whatsapp").status_code == 401
        assert anon.get("/api/integrations/whatsapp/messages").status_code == 401


def test_reply_reserves_before_network_and_never_repeats(env, monkeypatch):
    engine, app, client, other = env
    deliver(client)
    mid = client.get("/api/integrations/whatsapp/messages").json()[0]["id"]
    route = f"/api/integrations/whatsapp/messages/{mid}/reply"
    monkeypatch.setenv("WHATSAPP_SEND_ENABLED", "1")
    assert other.post(route, json={"text": "Hi"}).status_code == 404
    assert client.post(route, json={"text": "   "}).status_code == 422
    calls = []

    def fake_send(config, incoming, text, http, now):
        with Session(engine) as db:
            assert db.get(WhatsAppMessage, mid).reply_status == "sending"
        assert client.post(route, json={"text": "Duplicate"}).status_code == 409
        calls.append((incoming.sender, text))
        raise whatsapp_cloud.CloudError("delivery_unknown")

    monkeypatch.setattr(whatsapp_api.whatsapp_cloud, "send_reply", fake_send)
    with Session(engine) as db, db.begin():
        db.add(Operations(company_id=1, stopped=True))
    assert client.post(route, json={"text": "Hi"}).status_code == 409
    with Session(engine) as db, db.begin():
        db.get(Operations, 1).stopped = False
    assert client.post(route, json={"text": " Hi "}).json()["reply_status"] == "unknown"
    assert client.post(route, json={"text": "Hi"}).status_code == 409
    assert calls == [("905551112233", "Hi")]


def test_sent_reply_records_provider_id(env, monkeypatch):
    engine, app, client, other = env
    deliver(client)
    mid = client.get("/api/integrations/whatsapp/messages").json()[0]["id"]
    monkeypatch.setenv("WHATSAPP_SEND_ENABLED", "1")
    monkeypatch.setattr(whatsapp_api.whatsapp_cloud, "send_reply", lambda *args: "wamid.reply")
    body = client.post(f"/api/integrations/whatsapp/messages/{mid}/reply", json={"text": "Tamam"}).json()
    assert body["reply_status"] == "sent" and body["reply_text"] == "Tamam"
    with Session(engine) as db:
        assert db.get(WhatsAppMessage, mid).reply_id == "wamid.reply"


def test_unconfigured_mapping_and_expired_window(env, monkeypatch):
    engine, app, client, other = env
    monkeypatch.setenv("WHATSAPP_COMPANY_ID", "999")
    assert deliver(client).status_code == 503
    monkeypatch.setenv("WHATSAPP_COMPANY_ID", "1")
    assert deliver(client, notification(stamp=datetime.now(UTC) - timedelta(hours=25))).status_code == 200
    mid = client.get("/api/integrations/whatsapp/messages").json()[0]["id"]
    monkeypatch.setenv("WHATSAPP_SEND_ENABLED", "1")
    assert client.post(f"/api/integrations/whatsapp/messages/{mid}/reply", json={"text": "Hi"}).status_code == 409
    monkeypatch.setenv("WHATSAPP_ENABLED", "0")
    assert deliver(client).status_code == 503
    assert client.get(whatsapp_api.WEBHOOK_PATH).status_code == 503
    assert client.get("/api/integrations/whatsapp").json()["configured"] is False
