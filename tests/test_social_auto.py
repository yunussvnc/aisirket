"""Otonom Instagram içerik kartı üretici ve haftalık zamanlayıcı testleri (SOCIAL-AUTO-01)."""

from __future__ import annotations

import io
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest
from PIL import Image
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from backend import social, social_auto
from backend.models import Base, Company, Operations, SocialAsset, SocialPost, SocialSettings

TZ = ZoneInfo("Europe/Istanbul")


@pytest.fixture()
def social_env(monkeypatch):
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)
    with Session(engine) as db, db.begin():
        company = Company(id=1, name="ButikAI")
        db.add(company)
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
    monkeypatch.setattr(social_auto, "lock_operations", lambda _db: None)
    return engine


def test_templates_contain_zero_forbidden_terms():
    assert len(social_auto.TEMPLATES) >= 12
    for tpl in social_auto.TEMPLATES:
        combined = f"{tpl.kicker} {tpl.headline} {tpl.subline} {tpl.caption}".lower()
        for term in social_auto.FORBIDDEN_TERMS:
            assert term not in combined, f"Forbidden term {term!r} in {tpl.key}"
        assert "butikai.online" in tpl.caption
        assert "DEMO" in tpl.caption


def test_render_editorial_card_produces_valid_4_5_jpeg():
    jpeg = social_auto.render_editorial_card(social_auto.TEMPLATES[0])
    assert 10_000 < len(jpeg) < 8_000_000
    with Image.open(io.BytesIO(jpeg)) as im:
        assert im.format == "JPEG"
        assert im.size == (1080, 1350)


def test_top_up_schedule_disabled_by_default(social_env, monkeypatch):
    monkeypatch.delenv("SOCIAL_AUTO_SCHEDULE_ENABLED", raising=False)
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(social_env, now) == 0


def test_top_up_schedule_creates_3_approved_posts_and_is_idempotent(social_env):
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(social_env, now) == 3
    # Second run is a no-op because 3 future posts already exist
    assert social_auto.top_up_schedule(social_env, now) == 0

    with Session(social_env) as db:
        posts = list(db.scalars(select(SocialPost).order_by(SocialPost.scheduled_at)))
        assets = list(db.scalars(select(SocialAsset)))
    assert len(posts) == 3
    assert len(assets) == 3
    assert len({p.caption for p in posts}) == 3
    assert all(p.status == "draft" and p.approved_at is not None and p.ai_generated for p in posts)
    # Scheduled slots are Mon/Wed/Fri in Europe/Istanbul (SQLite returns naive UTC datetimes)
    local_slots = [
        (
            (p.scheduled_at.replace(tzinfo=UTC) if p.scheduled_at.tzinfo is None else p.scheduled_at).astimezone(TZ).weekday(),
            (p.scheduled_at.replace(tzinfo=UTC) if p.scheduled_at.tzinfo is None else p.scheduled_at).astimezone(TZ).hour,
        )
        for p in posts
    ]
    assert local_slots == [(4, 13), (0, 12), (2, 18)]


def test_top_up_skips_occupied_manual_slots(social_env):
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    # Pre-schedule Friday 11 Dec 13:00 Istanbul manually (like our Reels!)
    fri_slot = datetime(2026, 12, 11, 13, 0, tzinfo=TZ).astimezone(UTC)
    with Session(social_env) as db, db.begin():
        db.add(
            SocialPost(
                company_id=1,
                account_id="17841400000000001",
                caption="Manual Reel on Friday",
                media_type="REELS",
                ai_generated=False,
                status="draft",
                scheduled_at=fri_slot,
                approved_at=now,
            )
        )
    # Only 2 more needed to reach buffer of 3, and Friday slot is NOT duplicated
    assert social_auto.top_up_schedule(social_env, now) == 2
    with Session(social_env) as db:
        posts = list(db.scalars(select(SocialPost).order_by(SocialPost.scheduled_at)))
    assert len(posts) == 3
    assert posts[0].caption == "Manual Reel on Friday"
    assert posts[1].scheduled_at.astimezone(TZ).weekday() == 0  # Mon 14 Dec
    assert posts[2].scheduled_at.astimezone(TZ).weekday() == 2  # Wed 16 Dec


def test_bundled_font_renders_turkish_glyphs_without_tofu():
    for bold in (False, True):
        font = social_auto._load_font(44, bold=bold)
        tofu = bytes(font.getmask("\uffff"))
        for ch in "İıŞşĞğÜüÖöÇçâ":
            assert bytes(font.getmask(ch)) != tofu, f"Tofu glyph for {ch!r} (bold={bold})"


def test_top_up_skips_when_public_origin_missing(social_env, monkeypatch):
    monkeypatch.delenv("SOCIAL_PUBLIC_ORIGIN", raising=False)
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(social_env, now) == 0


def test_pick_template_uses_lru_after_20_posts():
    all_caps = [t.caption for t in social_auto.TEMPLATES]
    # Newest-first list of 20 captions containing all 12 templates; oldest is index -1
    recent = all_caps[:8] + all_caps
    picked = social_auto._pick_template(recent)
    assert picked.caption == all_caps[-1]


def test_top_up_skips_recently_published_within_6h(social_env):
    now = datetime(2026, 12, 11, 8, 0, tzinfo=UTC)  # Friday 11:00 Istanbul
    # Manual post published at Friday 10:00 Istanbul (3h before 13:00 slot)
    pub_at = datetime(2026, 12, 11, 10, 0, tzinfo=TZ).astimezone(UTC)
    with Session(social_env) as db, db.begin():
        db.add(
            SocialPost(
                company_id=1,
                account_id="17841400000000001",
                caption="Published Friday morning",
                media_type="IMAGE",
                ai_generated=False,
                status="published",
                scheduled_at=pub_at,
                approved_at=pub_at,
            )
        )
    assert social_auto.top_up_schedule(social_env, now) == 3
    with Session(social_env) as db:
        drafts = list(
            db.scalars(
                select(SocialPost).where(SocialPost.status == "draft").order_by(SocialPost.scheduled_at)
            )
        )
    # First auto slot must skip Friday 13:00 and start on Monday 14 Dec 12:30
    first_dt = drafts[0].scheduled_at
    assert first_dt is not None
    first_local = (first_dt.replace(tzinfo=UTC) if first_dt.tzinfo is None else first_dt).astimezone(TZ)
    assert (first_local.weekday(), first_local.hour) == (0, 12)


def test_top_up_respects_emergency_stop(social_env):
    with Session(social_env) as db, db.begin():
        db.get_one(Operations, 1).stopped = True
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(social_env, now) == 0


def test_ugc_reels_are_valid_bundled_mp4_files():
    assert len(social_auto.UGC_REELS) >= 3
    assert all(reel.filename.endswith(".mp4") for reel in social_auto.UGC_REELS)
    for reel in social_auto.UGC_REELS:
        combined = f"{reel.key} {reel.caption}".lower()
        for term in social_auto.FORBIDDEN_TERMS:
            assert term not in combined, f"Forbidden term {term!r} in {reel.key}"
        assert "butikai.online" in reel.caption
        assert "DEMO" in reel.caption
        assert "örnek tanıtım" in reel.caption
        assert "yapay zekâ" in reel.caption
        assert "müşteri yorumu değildir" in reel.caption
        data = (social_auto.UGC_DIR / reel.filename).read_bytes()
        assert data[4:8] == b"ftyp", f"Invalid MP4 header in {reel.filename}"
        assert 1_000_000 < len(data) < social.VIDEO_LIMIT


def test_top_up_alternates_editorial_cards_and_ugc_reels(social_env):
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(social_env, now, target_future=4) == 4
    with Session(social_env) as db:
        posts = list(db.scalars(select(SocialPost).order_by(SocialPost.scheduled_at)))
        assets = list(db.scalars(select(SocialAsset)))
    assert [p.media_type for p in posts] == ["IMAGE", "REELS", "IMAGE", "REELS"]
    assert all(p.asset_id is not None and p.approved_at is not None and p.ai_generated for p in posts)
    assert all("örnek tanıtım" in p.caption.lower() for p in posts if p.media_type == "REELS")
    # Two reels use two distinct video assets; no per-post duplicate upload.
    assert len([a for a in assets if a.mime == "video/mp4"]) == 2


def test_ugc_rotation_uses_every_reel_and_reuses_assets(social_env):
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(social_env, now, target_future=6) == 6
    with Session(social_env) as db:
        reel_posts = list(db.scalars(select(SocialPost).where(SocialPost.media_type == "REELS")))
        video_assets = list(db.scalars(select(SocialAsset).where(SocialAsset.mime == "video/mp4")))
    assert len(reel_posts) == 3
    assert len({p.caption for p in reel_posts}) == 3
    assert len(video_assets) == 3


def test_top_up_ugc_can_be_disabled(social_env, monkeypatch):
    monkeypatch.setenv("SOCIAL_AUTO_UGC_ENABLED", "0")
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(social_env, now, target_future=4) == 4
    with Session(social_env) as db:
        posts = list(db.scalars(select(SocialPost)))
    assert all(p.media_type == "IMAGE" for p in posts)


def test_missing_ugc_files_fall_back_to_editorial_cards(social_env, monkeypatch, tmp_path):
    monkeypatch.setattr(social_auto, "UGC_DIR", tmp_path)
    now = datetime(2026, 12, 10, 11, 0, tzinfo=UTC)
    assert social_auto.top_up_schedule(social_env, now, target_future=4) == 4
    with Session(social_env) as db:
        posts = list(db.scalars(select(SocialPost)))
    assert all(p.media_type == "IMAGE" for p in posts)
