"""Hikâye (STORIES) zamanlama, otomatik onay, Gemini arka plan ve yayın testleri."""

from __future__ import annotations

import io
import json
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

import httpx
import pytest
from PIL import Image
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend import image_gen, social, social_auto
from backend.models import Base, Company, Operations, SocialAsset, SocialPost, SocialSettings

TZ = ZoneInfo("Europe/Istanbul")


def _jpeg(size: tuple[int, int] = (1080, 1350), color: str = "#3a2a20") -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, "JPEG", quality=88)
    return buffer.getvalue()


@pytest.fixture()
def story_env(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        db.add(Company(id=1, name="ButikAI"))
        db.add(Operations(company_id=1, stopped=False))
        db.add(SocialSettings(company_id=1, dm_auto=True, publishing=True, daily_dm_limit=25, brand_context=""))
    monkeypatch.setenv("INSTAGRAM_ENABLED", "1")
    monkeypatch.setenv("INSTAGRAM_ACCOUNT_ID", "17841400000000001")
    monkeypatch.setenv("INSTAGRAM_ACCESS_TOKEN", "test-token-value")
    monkeypatch.setenv("META_APP_SECRET", "s" * 24)
    monkeypatch.setenv("META_WEBHOOK_VERIFY_TOKEN", "v" * 40)
    monkeypatch.setenv("INSTAGRAM_COMPANY_ID", "1")
    monkeypatch.setenv("INSTAGRAM_PUBLISH_ENABLED", "1")
    monkeypatch.setenv("SOCIAL_PUBLIC_ORIGIN", "https://aisirket.tail307546.ts.net:8443")
    monkeypatch.setenv("SOCIAL_AUTO_SCHEDULE_ENABLED", "1")
    monkeypatch.setenv("SOCIAL_AUTO_AI_IMAGES", "0")
    monkeypatch.setattr(social_auto, "lock_operations", lambda _db: None)
    monkeypatch.setattr(social, "lock_operations", lambda _db: None)
    return engine


def test_story_templates_are_clean_and_have_cta():
    assert len(social_auto.STORY_TEMPLATES) >= 8
    for story in social_auto.STORY_TEMPLATES:
        combined = f"{story.kicker} {story.headline} {story.subline} {story.caption}".lower()
        for term in social_auto.FORBIDDEN_TERMS:
            assert term not in combined, f"Forbidden term {term!r} in {story.key}"
        assert "butikai.online" in story.caption
        assert story.image_prompt
        assert "no text" in story.image_prompt.lower()


def test_image_prompts_cover_every_template():
    for tpl in social_auto.TEMPLATES:
        prompt = social_auto.IMAGE_PROMPTS.get(tpl.key, "")
        assert prompt, f"Missing image prompt for {tpl.key}"
        assert "no text" in prompt.lower() and "no logos" in prompt.lower()


def test_render_story_card_is_valid_9_16_jpeg_with_and_without_background():
    story = social_auto.STORY_TEMPLATES[0]
    plain = social_auto.render_story_card(story)
    with Image.open(io.BytesIO(plain)) as im:
        assert im.format == "JPEG"
        assert im.size == (1080, 1920)
    with_bg = social_auto.render_story_card(story, _jpeg((720, 1280), "#7a4a2c"))
    with Image.open(io.BytesIO(with_bg)) as im:
        assert im.format == "JPEG"
        assert im.size == (1080, 1920)
    assert with_bg != plain


def test_top_up_stories_creates_auto_approved_stories(story_env):
    now = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)  # 12:00 Istanbul
    assert social_auto.top_up_stories(story_env, now) == 2
    assert social_auto.top_up_stories(story_env, now) == 0

    with Session(story_env) as db:
        stories = list(db.scalars(select(SocialPost).where(SocialPost.media_type == "STORIES")))
        assets = list(db.scalars(select(SocialAsset)))
    assert len(stories) == 2
    assert all(p.status == "draft" and p.approved_at is not None and p.ai_generated for p in stories)
    assert len({p.caption for p in stories}) == 2
    local_slots = [
        (p.scheduled_at.replace(tzinfo=UTC) if p.scheduled_at.tzinfo is None else p.scheduled_at)
        .astimezone(TZ)
        .strftime("%H:%M")
        for p in sorted(stories, key=lambda p: p.scheduled_at)
    ]
    assert local_slots == ["20:00", "11:30"]
    assert len(assets) == 2
    for asset in assets:
        assert asset.mime == "image/jpeg"
        with Image.open(io.BytesIO(asset.data)) as im:
            assert im.size == (1080, 1920)


def test_stories_do_not_consume_feed_post_buffer(story_env):
    now = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)
    assert social_auto.top_up_stories(story_env, now) == 2
    # Feed buffer is still empty, so the normal 3-post buffer must still be created.
    assert social_auto.top_up_schedule(story_env, now) == 3
    with Session(story_env) as db:
        feed = list(db.scalars(select(SocialPost).where(SocialPost.media_type != "STORIES")))
        stories = list(db.scalars(select(SocialPost).where(SocialPost.media_type == "STORIES")))
    assert len(feed) == 3
    assert len(stories) == 2
    # And stories buffer is unaffected by feed posts.
    assert social_auto.top_up_stories(story_env, now) == 0


def test_top_up_stories_respects_emergency_stop(story_env):
    with Session(story_env) as db, db.begin():
        db.get_one(Operations, 1).stopped = True
    now = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)
    assert social_auto.top_up_stories(story_env, now) == 0


def test_top_up_stories_disabled_without_schedule_flag(story_env, monkeypatch):
    monkeypatch.delenv("SOCIAL_AUTO_SCHEDULE_ENABLED", raising=False)
    now = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)
    assert social_auto.top_up_stories(story_env, now) == 0


def test_ai_background_is_used_for_feed_and_story_when_gemini_returns_image(story_env, monkeypatch):
    calls: list[tuple[str, str]] = []

    def fake_generate(prompt: str, *, aspect: str = "portrait", **kwargs) -> bytes:
        calls.append((aspect, prompt))
        return _jpeg((1080, 1350) if aspect == "portrait" else (1080, 1920))

    monkeypatch.setenv("SOCIAL_AUTO_AI_IMAGES", "1")
    monkeypatch.setattr(social_auto.image_gen, "generate_image", fake_generate)
    now = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(story_env, now, target_future=1) == 1
    assert social_auto.top_up_stories(story_env, now, target_future=1) == 1
    aspects = [aspect for aspect, _ in calls]
    assert aspects == ["portrait", "story"]
    assert all(prompt for _, prompt in calls)


def test_ai_image_failure_falls_back_to_pillow_card(story_env, monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("provider down")

    monkeypatch.setenv("SOCIAL_AUTO_AI_IMAGES", "1")
    monkeypatch.setattr(social_auto.image_gen, "generate_image", boom)
    now = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(story_env, now, target_future=1) == 1
    assert social_auto.top_up_stories(story_env, now, target_future=1) == 1


def test_ai_images_can_be_disabled(story_env, monkeypatch):
    def fail(*args, **kwargs):
        raise AssertionError("image generation should not be called")

    monkeypatch.setenv("SOCIAL_AUTO_AI_IMAGES", "0")
    monkeypatch.setattr(social_auto.image_gen, "generate_image", fail)
    now = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(story_env, now, target_future=1) == 1
    assert social_auto.top_up_stories(story_env, now, target_future=1) == 1


def test_normalize_asset_accepts_9_16_story_ratio():
    data, mime = social.normalize_asset(_jpeg((1080, 1920)), "image/jpeg")
    assert mime == "image/jpeg"
    with Image.open(io.BytesIO(data)) as im:
        assert im.size == (1080, 1920)


def test_publish_step_stories_sends_stories_container_without_caption(story_env):
    now = datetime(2026, 12, 15, 9, 0, tzinfo=UTC)
    with Session(story_env) as db, db.begin():
        asset = SocialAsset(
            company_id=1,
            token="a" * 64,
            mime="image/jpeg",
            data=_jpeg((1080, 1920)),
        )
        db.add(asset)
        db.flush()
        post = SocialPost(
            company_id=1,
            account_id="17841400000000001",
            asset_id=asset.id,
            caption="Hikâye iç notu",
            media_type="STORIES",
            ai_generated=True,
            status="draft",
            scheduled_at=None,
            approved_at=now - timedelta(minutes=5),
        )
        db.add(post)
        db.flush()
        post_id = post.id

    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(request)
        return httpx.Response(200, json={"id": "17895695668004550"})

    client = httpx.Client(transport=httpx.MockTransport(handler))
    assert social.publish_step(story_env, post_id, client=client) == "processing"
    assert len(seen) == 1
    request = seen[0]
    assert request.url.path.endswith("/17841400000000001/media")
    body = json.loads(request.content)
    assert body["media_type"] == "STORIES"
    assert body["image_url"].endswith("/public/social-media/" + "a" * 64)
    assert "caption" not in body
    with Session(story_env) as db:
        row = db.get(SocialPost, post_id)
        assert row.status == "processing"
        assert row.container_id == "17895695668004550"


def test_image_gen_fallback_integration_without_key(monkeypatch, tmp_path):
    """Gerçek `image_gen.generate_image` anahtarsız çağrıda hızlıca None döner."""
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(image_gen, "read_ai_config", lambda path=None: {})
    assert image_gen.generate_image("a warm cafe", aspect="story") is None
