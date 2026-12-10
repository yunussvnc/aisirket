import io
import json
from datetime import UTC, datetime, timedelta

import httpx
import pytest
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend import social, social_dm
from backend.agent_provider import JsonResult, Reservation
from backend.models import (
    InstagramMessage,
    ProviderUsage,
    SocialAsset,
    SocialSettings,
    Task,
)
from backend.workflow import claim
from test_instagram import deliver, env as instagram_env, notification

__all__ = ["instagram_env"]


def image_bytes():
    buffer = io.BytesIO()
    Image.new("RGB", (320, 400), "#132d3f").save(buffer, "PNG")
    return buffer.getvalue()


@pytest.fixture
def studio(request, monkeypatch):
    env = request.getfixturevalue("instagram_env")
    engine, app, client, other = env
    monkeypatch.setenv("INSTAGRAM_SEND_ENABLED", "1")
    monkeypatch.setenv("INSTAGRAM_PUBLISH_ENABLED", "1")
    monkeypatch.setenv("SOCIAL_PUBLIC_ORIGIN", "https://media.example")
    with Session(engine) as db, db.begin():
        db.add(
            SocialSettings(
                company_id=1,
                dm_auto=True,
                dm_enabled_at=datetime.now(UTC) - timedelta(seconds=1),
                publishing=True,
                daily_dm_limit=25,
                brand_context=social.DEFAULT_CONTEXT,
            )
        )
    return env


def create_post(client):
    asset = client.post(
        "/api/social/assets",
        content=image_bytes(),
        headers={"content-type": "image/png"},
    )
    assert asset.status_code == 201, asset.text
    post = client.post(
        "/api/social/posts",
        json={"asset_id": asset.json()["id"], "caption": "ButikAI ile tanışın."},
    )
    assert post.status_code == 201, post.text
    return asset.json()["id"], post.json()["id"]


def test_upload_and_expiring_range_access_is_scoped(studio):
    engine, app, client, other = studio
    asset_id, post_id = create_post(client)
    assert (
        client.get(f"/api/social/assets/{asset_id}").headers["content-type"]
        == "image/jpeg"
    )
    assert other.get(f"/api/social/assets/{asset_id}").status_code == 404
    assert (
        other.patch(f"/api/social/posts/{post_id}", json={"caption": "x"}).status_code
        == 404
    )
    assert (
        other.post(
            "/api/social/posts", json={"caption": "x", "asset_id": asset_id}
        ).status_code
        == 404
    )
    with Session(engine) as db:
        row = db.get(SocialAsset, asset_id)
        token = row.token
        assert row.public_until is None
    path = "/public/social-media/" + token
    assert client.get(path).status_code == 404
    with Session(engine) as db, db.begin():
        db.get(SocialAsset, asset_id).public_until = datetime.now(UTC) + timedelta(
            minutes=5
        )
    response = client.get(path, headers={"Range": "bytes=0-9"})
    assert response.status_code == 206 and len(response.content) == 10
    assert client.head(path).status_code == 200 and client.head(path).content == b""
    assert client.get(path, headers={"Range": "bytes=999999-"}).status_code == 416
    assert client.get("/public/social-media/not-a-token").status_code == 404
    with Session(engine) as db, db.begin():
        db.get(SocialAsset, asset_id).public_until = datetime.now(UTC) - timedelta(
            seconds=1
        )
    assert client.get(path).status_code == 404
    assert (
        client.post(
            "/api/social/assets",
            content=b"<svg/>",
            headers={"content-type": "image/svg+xml"},
        ).status_code
        == 422
    )


def test_publish_state_machine_no_duplicate_or_caption_rewrite(studio):
    engine, app, client, other = studio
    asset_id, post_id = create_post(client)
    assert client.post(f"/api/social/posts/{post_id}/approve").status_code == 200
    calls = []

    def handler(request):
        calls.append(request)
        if request.url.path.endswith("/media_publish"):
            return httpx.Response(200, json={"id": "9002"})
        if request.method == "GET":
            return httpx.Response(200, json={"status_code": "FINISHED"})
        payload = json.loads(request.content)
        assert payload["image_url"].startswith(
            "https://media.example/public/social-media/"
        )
        assert payload["caption"] == "ButikAI ile tanışın."
        return httpx.Response(200, json={"id": "9001"})

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        assert social.publish_step(engine, post_id, http) == "processing"
        assert (
            client.patch(
                f"/api/social/posts/{post_id}", json={"caption": "mutated"}
            ).status_code
            == 409
        )
        assert social.publish_step(engine, post_id, http) == "ready"
        assert social.publish_step(engine, post_id, http) == "published"
        assert social.publish_step(engine, post_id, http) == "published"
    assert len(calls) == 3 and sum(r.method == "POST" for r in calls) == 2
    assert client.get("/api/social/posts").json()[0]["media_id"] == "9002"


def test_ambiguous_publish_is_never_retried(studio):
    engine, app, client, other = studio
    _, post_id = create_post(client)
    client.post(f"/api/social/posts/{post_id}/approve").raise_for_status()
    calls = []

    def handler(request):
        calls.append(request)
        raise httpx.ReadTimeout("test")

    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        assert social.publish_step(engine, post_id, http) == "unknown"
        assert social.publish_step(engine, post_id, http) == "unknown"
    assert len(calls) == 1
    assert client.post(f"/api/social/posts/{post_id}/cancel").status_code == 409


def test_draft_edit_revokes_schedule_and_no_media_cannot_publish(studio):
    engine, app, client, other = studio
    row = client.post("/api/social/posts", json={"caption": "Draft"}).json()
    assert client.post(f"/api/social/posts/{row['id']}/approve").status_code == 409
    assert (
        client.patch(
            f"/api/social/posts/{row['id']}",
            json={"caption": "Edit", "scheduled_at": "2026-01-01T00:00:00"},
        ).status_code
        == 422
    )
    _, post_id = create_post(client)
    client.post(f"/api/social/posts/{post_id}/approve").raise_for_status()
    assert (
        client.patch(f"/api/social/posts/{post_id}", json={"caption": "Edited"}).json()[
            "approved"
        ]
        is False
    )
    assert (
        client.post(f"/api/social/posts/{post_id}/cancel").json()["status"]
        == "cancelled"
    )


class JsonAI:
    name = "test"
    model = "test"
    reserve_tokens = 100

    def __init__(self, result=None):
        self.result = result or JsonResult(
            "ok",
            json.dumps(
                {
                    "reply": "Hangi sektör için web sitesi düşünüyorsunuz?",
                    "handoff": False,
                }
            ),
            50,
            "NIM",
        )
        self.calls = 0

    def run(self, request):
        raise AssertionError("unreserved call")

    def reserve_json(self, db, company_id, system, user, max_output_tokens, preference):
        return Reservation("nim", "test", 100)

    def commit(self, db, reservation, task_id, employee_id=None):
        db.add(
            ProviderUsage(
                task_id=task_id,
                model="test",
                provider="nim",
                status="attempted",
                reserved_tokens=100,
                employee_id=employee_id,
            )
        )

    def call_json(self, reservation, system, user, max_output_tokens):
        self.calls += 1
        return self.result

    def mark_invalid(self, reservation, reason=None):
        pass

    def settle(self, db, reservation, task_id):
        row = db.get(ProviderUsage, task_id)
        row.status = "ok"
        row.total_tokens = 50


def test_auto_dm_is_once_budgeted_and_new_messages_only(studio, monkeypatch):
    engine, app, client, other = studio
    deliver(client)
    assert social_dm.enqueue(engine)
    assert not social_dm.enqueue(engine)
    with Session(engine) as db, db.begin():
        task_id, attempt = claim(db)
    calls = []

    def send(config, incoming, text, http):
        calls.append(text)
        with Session(engine) as db:
            row = db.scalar(
                select(InstagramMessage).where(InstagramMessage.auto_task_id == task_id)
            )
            assert row.reply_status == "sending"
        return "reply.auto"

    monkeypatch.setattr(social_dm, "send_reply", send)
    provider = JsonAI()
    social_dm.run_task(engine, provider, task_id, attempt)
    assert len(calls) == 1 and calls[0].startswith(social_dm.PREFIX)
    with Session(engine) as db:
        assert db.get(Task, task_id).status == "done"
        assert db.scalar(select(InstagramMessage)).reply_status == "sent"
        assert db.get(ProviderUsage, task_id).total_tokens == 50
    social_dm.run_task(engine, provider, task_id, attempt)
    assert len(calls) == provider.calls == 1


@pytest.mark.parametrize(
    "result",
    [
        JsonResult("ok", '{"reply":"test","handoff":false}', 10, "MOCK"),
        JsonResult("ok", "not-json", 10, "NIM"),
        JsonResult(
            "ok",
            '{"reply":"İnsan destek ekibine aktarıyorum.","handoff":true}',
            10,
            "NIM",
        ),
    ],
)
def test_mock_invalid_or_handoff_ai_never_sends(studio, monkeypatch, result):
    engine, app, client, other = studio
    deliver(client)
    social_dm.enqueue(engine)
    with Session(engine) as db, db.begin():
        task_id, attempt = claim(db)
    monkeypatch.setattr(
        social_dm, "send_reply", lambda *args: pytest.fail("Must not send")
    )
    social_dm.run_task(engine, JsonAI(result), task_id, attempt)
    with Session(engine) as db:
        row = db.scalar(select(InstagramMessage))
        assert row.reply_status == "none" and row.ai_error


def test_auto_enable_does_not_replay_old_messages(studio):
    engine, app, client, other = studio
    deliver(client)
    settings = client.get("/api/social/settings").json()
    payload = {
        k: settings[k]
        for k in ("dm_auto", "publishing", "daily_dm_limit", "brand_context")
    }
    payload["dm_auto"] = False
    client.put("/api/social/settings", json=payload).raise_for_status()
    payload["dm_auto"] = True
    client.put("/api/social/settings", json=payload).raise_for_status()
    assert not social_dm.enqueue(engine)


def test_image_normalization_strips_metadata_and_checks_bounds():
    normalized, mime = social.normalize_asset(image_bytes(), "image/png")
    assert normalized.startswith(b"\xff\xd8") and mime == "image/jpeg"
    with pytest.raises(social.SocialError):
        social.normalize_asset(b"bad", "image/jpeg")
    with pytest.raises(social.SocialError):
        social.normalize_asset(b"bad", "video/mp4")


def test_content_plan_uses_bounded_tool_free_goal(studio):
    from backend.models import GoalRun

    engine, app, client, other = studio
    plan = client.post("/api/social/content-plan")
    assert plan.status_code == 201
    with Session(engine) as db:
        run = db.get(GoalRun, plan.json()["goal_id"])
        assert run.max_tool_calls == 0 and run.max_agent_calls == 4 and run.token_budget == 60000


def test_stop_during_ai_keeps_draft_without_sending(studio, monkeypatch):
    engine, app, client, other = studio
    deliver(client)
    social_dm.enqueue(engine)
    with Session(engine) as db, db.begin():
        task_id, attempt = claim(db)
    provider = JsonAI()
    call = provider.call_json

    def stopped(*args):
        with Session(engine) as db, db.begin():
            db.get(SocialSettings, 1).dm_auto = False
        return call(*args)

    provider.call_json = stopped
    monkeypatch.setattr(
        social_dm, "send_reply", lambda *args: pytest.fail("Stopped AI must not send")
    )
    social_dm.run_task(engine, provider, task_id, attempt)
    with Session(engine) as db:
        assert db.scalar(select(InstagramMessage)).reply_status == "none"


def test_fast_path_helpers_and_url_allowlist():
    assert not social_dm._has_disallowed_url("Bakın: https://butikai.online/ornekler.")
    assert not social_dm._has_disallowed_url("Büyük harf: HTTPS://butikai.online/hizmetler/randevu")
    for bad in (
        "Tıkla: https://evil.example/phish",
        "Güvensiz: http://butikai.online",
        "Prefix bypass: https://butikai.online.evil.com/phish",
        "Dash bypass: https://butikai.online-fake.com",
        "Userinfo bypass: https://butikai.online@evil.com/phish",
        "Backslash bypass: https://butikai.online\\@evil.com",
        "Bitişik bypass: https://butikai.online,https://evil.com",
        "Markdown bypass: [x](https://butikai.online)[y](https://evil.com)",
        "Yabancı wa.me: https://wa.me/905551112233",
    ):
        assert social_dm._has_disallowed_url(bad), bad
    assert "butikai.online/ornekler" in (social_dm.fast_reply_for("DEMO") or "")
    assert "butikai.online/ornekler" in (social_dm.fast_reply_for("Demonuzu atar mısınız?") or "")
    assert "butikai.online/contact" in (social_dm.fast_reply_for("Fiyatlarınız nedir?") or "")
    assert "butikai.online/hizmetler/randevu" in (
        social_dm.fast_reply_for("Kuaför randevu sistemi") or ""
    )
    assert social_dm.fast_reply_for("Paket istemiyorum yazmayın") is None
    assert social_dm.fast_reply_for("Fiyat iadesi için insan istiyorum") is None
    assert social_dm.fast_reply_for("demo " * 40) is None

    from datetime import date, timedelta
    from backend import manual_digest, sales_rules

    assert manual_digest.pitch_for("Güzellik Stüdyosu").demo == "sektor-kuafor-guzellik"
    assert manual_digest.pitch_for("Saç Tasarım Salonu").demo == "sektor-kuafor-guzellik"
    assert manual_digest.pitch_for("Pilates Salonu").demo == "sektor-pilates"
    for count in (2, 4, 5):
        seen = set()
        day = date(2026, 12, 7)
        for _ in range(300):
            seen.update(sales_rules.daily_slices(day, count))
            day += timedelta(days=1)
        assert len(seen) == len(sales_rules.SEGMENTS) * len(sales_rules.LOCATIONS), count


def test_fast_path_demo_reply_sends_without_llm_and_url_allowlist_blocks_external(
    studio, monkeypatch
):
    engine, app, client, other = studio
    deliver(client, notification(message={"mid": "mid.demo", "text": "DEMO"}))
    assert social_dm.enqueue(engine)
    with Session(engine) as db, db.begin():
        task_id, attempt = claim(db)
    sent = []
    monkeypatch.setattr(social_dm, "send_reply", lambda cfg, inc, text, http: (sent.append(text), "r.fast")[1])
    provider = JsonAI()
    social_dm.run_task(engine, provider, task_id, attempt)
    assert provider.calls == 0
    assert len(sent) == 1 and "https://butikai.online/ornekler" in sent[0]
    with Session(engine) as db:
        row = db.scalar(select(InstagramMessage))
        assert row.reply_status == "sent" and row.ai_source == "FAST_PATH"


def test_multi_key_serpapi_rotation_failover_and_factory_b2b_rules(monkeypatch):
    from datetime import date
    from backend import manual_digest, sales_rules, tools
    from backend.models import Business

    monkeypatch.setenv("SERPAPI_ENABLED", "1")
    monkeypatch.setenv("SERPAPI_DAILY_LIMIT", "24")
    monkeypatch.setenv("SERPAPI_API_KEYS", "k1, k2 , k3")
    monkeypatch.delenv("SERPAPI_API_KEY", raising=False)
    tools._KEY_CURSOR["serpapi"] = 0

    cfg = tools.config("serpapi")
    assert cfg.ready and cfg.keys == ("k1", "k2", "k3") and cfg.key == "k1"

    tried: list[str] = []

    def fake_call(method, url, **options):
        key = options["params"]["api_key"]
        tried.append(key)
        if key == "k1":
            raise tools.FetchError("request_failed")
        if key == "k2":
            return {"error": "Your account has run out of searches"}
        return {"local_results": [{"title": "Pamukova Havlu"}]}

    monkeypatch.setattr(tools, "_call", fake_call)
    res = tools.serpapi_call({"engine": "google_maps", "q": "Havlu Denizli"})
    assert tried == ["k1", "k2", "k3"]
    assert res == {"local_results": [{"title": "Pamukova Havlu"}]}

    fs = sales_rules.factory_slices(date(2026, 12, 10), 4)
    assert len(fs) == 4 and len(set(fs)) == 4
    cities = [city for _, city, _ in fs]
    assert cities.count("Gaziantep") == 1 and all(c in {"Denizli", "Bursa", "Gaziantep"} for c in cities)

    for cat in ("Havlu Üreticisi", "Otel Tekstili Toptan", "Antep Fıstığı Toptan"):
        biz = Business(company_id=1, source="serpapi", data={"name": "Örnek Tesis", "category": cat, "website": "https://ornek.example"})
        body = manual_digest.message_for(biz)
        assert "https://butikai.online/hizmetler/fabrika-b2b" in body
        assert sales_rules.forbidden_term(body) is None
        subj, email_body = sales_rules.first_message("Örnek Tesis", cat)
        assert "https://butikai.online/hizmetler/fabrika-b2b" in email_body
        assert sales_rules.forbidden_term(subj) is None
        assert sales_rules.forbidden_term(email_body) is None

    from backend import outreach
    from backend.models import OutreachDraft

    monkeypatch.setenv("GMAIL_ADDRESS", "info@butikai.online")
    monkeypatch.setenv("OUTREACH_SENDER_NAME", "Yunus Sevinç")
    monkeypatch.setenv("OUTREACH_COMPANY", "ButikAI")
    monkeypatch.setenv("OUTREACH_HTML_ENABLED", "1")
    _, sample_body = sales_rules.first_message("Pamukova <Test>", "Havlu Üreticisi")
    draft = OutreachDraft(
        company_id=1, channel="email", subject="Pamukova için 7/24 WhatsApp asistanı",
        body=outreach.compose_body(sample_body), recipient="satis@pamukova.example",
        message_id="<test@butikai.online>",
    )
    msg = outreach.build_message(draft)
    assert msg.is_multipart() and msg.get_content_type() == "multipart/alternative"
    html_part = msg.get_body(preferencelist=("html",)).get_content()
    assert "https://butikai.online/hizmetler/fabrika-b2b" in html_part
    assert "Canlı Demoyu İnceleyin" in html_part
    assert "&lt;Test&gt;" in html_part and "<Test>" not in html_part
