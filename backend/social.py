"""Owned media publishing. Persist every external mutation before the HTTP call."""

import io
import os
import warnings
from datetime import UTC, datetime, timedelta
from urllib.parse import urlsplit
from typing import Any

import httpx
from PIL import Image, ImageOps, UnidentifiedImageError
from sqlalchemy import or_, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from backend.instagram import ID, Settings
from backend.models import Operations, SocialAsset, SocialPost, SocialSettings
from backend.workflow import lock_operations

IMAGE_LIMIT, VIDEO_LIMIT = 8_000_000, 50_000_000
DEFAULT_CONTEXT = (
    "ButikAI, işletmeler için web sitesi ve yapay zekâ destekli otomasyon projeleri geliştirir. "
    "WhatsApp randevu ve Instagram çözümleri hesap/izin durumuna göre kurulur. "
    "Fiyat, teslim tarihi ve randevu kesinleştirme için işletme ekibine aktar. "
    "Müşteriden yalnız sektörünü ve ihtiyacını sor; şifre, ödeme veya kimlik bilgisi isteme."
)


class SocialError(Exception):
    pass


def normalize_asset(data: bytes, mime: str) -> tuple[bytes, str]:
    if mime == "video/mp4":
        if not 16 <= len(data) <= VIDEO_LIMIT or data[4:8] != b"ftyp":
            raise SocialError("invalid_video")
        return data, mime
    if mime not in {"image/jpeg", "image/png", "image/webp"} or len(data) > IMAGE_LIMIT:
        raise SocialError("invalid_image")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as source:
                if (
                    source.format not in {"JPEG", "PNG", "WEBP"}
                    or source.width * source.height > 25_000_000
                    or getattr(source, "n_frames", 1) != 1
                ):
                    raise SocialError("invalid_image")
                image = ImageOps.exif_transpose(source).convert("RGB")
                # Akış görselleri 4:5 (0.8) ile 1.91:1 arası; hikâyeler 9:16 (0.5625) olabilir.
                if image.width < 320 or not 0.5 <= image.width / image.height <= 1.91:
                    raise SocialError("image_ratio")
                image.thumbnail((1440, 1920))
                out = io.BytesIO()
                image.save(out, format="JPEG", quality=92, optimize=True)
                return out.getvalue(), "image/jpeg"
    except (
        UnidentifiedImageError,
        OSError,
        ValueError,
        Image.DecompressionBombWarning,
        Image.DecompressionBombError,
    ):
        raise SocialError("invalid_image") from None


def public_origin() -> str:
    value = os.getenv("SOCIAL_PUBLIC_ORIGIN", "").rstrip("/")
    url = urlsplit(value)
    if (
        url.scheme != "https"
        or not url.hostname
        or url.username
        or url.password
        or url.query
        or url.fragment
        or url.path not in {"", "/"}
    ):
        raise SocialError("public_origin_missing")
    return value


def graph(
    config: Settings, method: str, path: str, client: httpx.Client, **kwargs: Any
) -> dict:
    """Only fixed provider host; errors never include URLs, secrets or provider bodies."""
    try:
        response = client.request(
            method,
            f"https://{config.graph_host}/{config.graph_version}/{path}",
            headers={"Authorization": "Bearer " + config.access_token},
            timeout=20,
            follow_redirects=False,
            **kwargs,
        )
    except httpx.HTTPError:
        raise SocialError(
            "delivery_unknown" if method == "POST" else "connection_failed"
        ) from None
    if response.status_code >= 500 or response.status_code in {408, 429}:
        raise SocialError(
            "delivery_unknown" if method == "POST" else "connection_failed"
        )
    if response.status_code >= 300:
        raise SocialError("permission_or_provider_rejected")
    try:
        payload = response.json()
        if isinstance(payload, dict):
            return payload
    except ValueError:
        pass
    raise SocialError("delivery_unknown" if method == "POST" else "invalid_response")


def own_history(config: Settings, client: httpx.Client) -> list[dict[str, str]]:
    result = graph(
        config,
        "GET",
        config.account_id + "/media",
        client,
        params={"fields": "id,caption,media_type,permalink,timestamp", "limit": "25"},
    )
    rows = result.get("data", [])
    if not isinstance(rows, list):
        raise SocialError("invalid_response")
    out = []
    for row in rows[:25]:
        if not isinstance(row, dict) or not ID.fullmatch(str(row.get("id", ""))):
            continue
        item = {
            key: str(row.get(key, ""))[:2200]
            for key in ("id", "caption", "media_type", "timestamp")
        }
        link = urlsplit(str(row.get("permalink", "")))
        item["permalink"] = (
            link.geturl()
            if link.scheme == "https"
            and link.hostname in {"www.instagram.com", "instagram.com"}
            else ""
        )
        out.append(item)
    return out


def can_publish(db: Session, config: Settings) -> bool:
    settings = db.get(SocialSettings, config.company_id)
    ops = db.get(Operations, config.company_id)
    return bool(
        config.ready
        and os.getenv("INSTAGRAM_PUBLISH_ENABLED") == "1"
        and settings
        and settings.publishing
        and not (ops and ops.stopped)
    )


def publish_step(
    engine: Engine, post_id: int, client: httpx.Client | None = None
) -> str:
    """One finite step. Reads may repeat; creating/publishing POSTs never repeat."""
    config = Settings.from_env()
    with Session(engine) as db:
        lock_operations(db)
        post = db.scalar(
            select(SocialPost).where(SocialPost.id == post_id).with_for_update()
        )
        if (
            post is None
            or post.company_id != config.company_id
            or post.account_id != config.account_id
            or not can_publish(db, config)
            or post.approved_at is None
        ):
            return "disabled"
        now = datetime.now(UTC)
        if post.scheduled_at and post.scheduled_at > now:
            return "scheduled"
        old_state = post.status
        if old_state not in {"draft", "processing", "ready"}:
            return old_state
        if post.asset_id is None:
            return "missing_asset"
        asset = db.get_one(SocialAsset, post.asset_id)
        if old_state == "draft":
            origin = public_origin()
            asset.public_until = now + timedelta(hours=48)
            post.status = "creating"
            action, path = "POST", config.account_id + "/media"
            media_url = f"{origin}/public/social-media/{asset.token}"
            if post.media_type == "STORIES":
                # Instagram hikâyeleri altyazı kabul etmez; metin görselin içine bindirilmiştir.
                data: dict[str, object] = {"media_type": "STORIES", "image_url": media_url}
            elif post.media_type == "REELS":
                data = {
                    "caption": post.caption,
                    "is_ai_generated": post.ai_generated,
                    "media_type": "REELS",
                    "video_url": media_url,
                    "share_to_feed": True,
                }
            else:
                data = {
                    "caption": post.caption,
                    "is_ai_generated": post.ai_generated,
                    "image_url": media_url,
                }
        elif old_state == "processing":
            if post.checked_at and now - post.checked_at < timedelta(seconds=60):
                return "processing"
            post.checked_at = now
            action, path, data = (
                "GET",
                str(post.container_id),
                {"fields": "status_code"},
            )
        else:
            post.status = "publishing"
            action, path, data = (
                "POST",
                config.account_id + "/media_publish",
                {"creation_id": post.container_id},
            )
        db.commit()
    owned_client = client is None
    client = client or httpx.Client()
    error = None
    payload = {}
    try:
        payload = graph(
            config,
            action,
            path,
            client,
            **({"json": data} if action == "POST" else {"params": data}),
        )
    except SocialError as exc:
        error = str(exc)
    finally:
        if owned_client:
            client.close()
    with Session(engine) as db:
        lock_operations(db)
        post = db.get_one(SocialPost, post_id, with_for_update=True)
        expected = (
            "creating"
            if old_state == "draft"
            else "publishing"
            if old_state == "ready"
            else "processing"
        )
        if post.status != expected:
            return post.status
        if error:
            post.error = error
            # A read failure can be checked again; a mutation cannot.
            post.status = (
                old_state
                if action == "GET"
                else "unknown"
                if error == "delivery_unknown"
                else "failed"
            )
        elif old_state == "processing":
            state = payload.get("status_code")
            if state == "FINISHED":
                post.status, post.error = "ready", None
            elif state in {"ERROR", "EXPIRED"}:
                post.status, post.error = "failed", "media_processing_failed"
        else:
            identifier = str(payload.get("id", ""))
            if not ID.fullmatch(identifier):
                post.status, post.error = "unknown", "delivery_unknown"
            elif old_state == "draft":
                post.container_id, post.status = identifier, "processing"
            else:
                post.media_id, post.status, post.published_at = (
                    identifier,
                    "published",
                    datetime.now(UTC),
                )
        db.commit()
        return post.status


def publish_due(engine: Engine) -> bool:
    config = Settings.from_env()
    if not config.ready:
        return False
    with Session(engine) as db:
        ids = list(
            db.scalars(
                select(SocialPost.id)
                .where(
                    SocialPost.company_id == config.company_id,
                    SocialPost.approved_at.is_not(None),
                    SocialPost.status.in_(("draft", "processing", "ready")),
                    or_(
                        SocialPost.scheduled_at.is_(None),
                        SocialPost.scheduled_at <= datetime.now(UTC),
                    ),
                )
                .order_by(SocialPost.id)
                .limit(3)
            )
        )
    for post_id in ids:
        publish_step(engine, post_id)
    return bool(ids)
