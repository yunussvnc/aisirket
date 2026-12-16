"""Patron-only social studio and narrowly scoped expiring public media."""

import os
import re
import secrets
from collections.abc import Callable, Iterator
from datetime import UTC, datetime
from typing import Annotated, Literal

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from backend import instagram, social
from backend.models import SocialAsset, SocialPost, SocialSettings, User
from backend.workflow import lock_operations
from backend.workforce import create_goal


class SettingsInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    dm_auto: bool = Field(strict=True)
    publishing: bool = Field(strict=True)
    daily_dm_limit: int = Field(ge=1, le=100, default=25)
    brand_context: str = Field(max_length=2000, default=social.DEFAULT_CONTEXT)


class PostInput(BaseModel):
    model_config = ConfigDict(extra="forbid")
    asset_id: int | None = None
    caption: str = Field(min_length=1, max_length=2200)
    media_type: Literal["IMAGE", "REELS", "STORIES"] = "IMAGE"
    ai_generated: bool = Field(default=False, strict=True)
    scheduled_at: datetime | None = None


def post_view(row: SocialPost) -> dict[str, object]:
    return {
        "id": row.id,
        "asset_id": row.asset_id,
        "caption": row.caption,
        "media_type": row.media_type,
        "ai_generated": row.ai_generated,
        "status": row.status,
        "media_id": row.media_id,
        "error": row.error,
        "approved": row.approved_at is not None,
        "scheduled_at": row.scheduled_at.isoformat() if row.scheduled_at else None,
        "published_at": row.published_at.isoformat() if row.published_at else None,
    }


def register(
    app: FastAPI,
    get_db: Callable[[], Iterator[Session]],
    current_user: Callable[..., User],
) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    def owned_config(user: User) -> instagram.Settings:
        config = instagram.Settings.from_env()
        if user.company_id != config.company_id:
            raise HTTPException(404, "Instagram hesabı bağlı değil")
        if not config.ready:
            raise HTTPException(409, "Instagram yapılandırması eksik")
        return config

    def settings_row(db: Session, user: User) -> SocialSettings:
        row = db.get(SocialSettings, user.company_id)
        if row is None:
            row = SocialSettings(
                company_id=user.company_id,
                dm_auto=False,
                publishing=False,
                daily_dm_limit=25,
                brand_context=social.DEFAULT_CONTEXT,
            )
            db.add(row)
            db.flush()
        return row

    def owned_post(db: Session, user: User, post_id: int) -> SocialPost:
        row = db.scalar(
            select(SocialPost)
            .where(SocialPost.id == post_id, SocialPost.company_id == user.company_id)
            .with_for_update()
        )
        if row is None:
            raise HTTPException(404, "Taslak bulunamadı")
        return row

    @app.get("/api/social/settings")
    def get_settings(db: Db, user: Patron) -> dict[str, object]:
        row = db.get(SocialSettings, user.company_id)
        config = instagram.Settings.from_env()
        return {
            "connected": config.ready and config.company_id == user.company_id,
            "dm_available": config.send_enabled
            and config.company_id == user.company_id,
            "publish_available": os.getenv("INSTAGRAM_PUBLISH_ENABLED") == "1"
            and config.company_id == user.company_id,
            "dm_auto": row.dm_auto if row else False,
            "publishing": row.publishing if row else False,
            "daily_dm_limit": row.daily_dm_limit if row else 25,
            "brand_context": row.brand_context if row else social.DEFAULT_CONTEXT,
        }

    @app.put("/api/social/settings")
    def change_settings(
        payload: SettingsInput, db: Db, user: Patron
    ) -> dict[str, object]:
        config = owned_config(user)
        if payload.dm_auto and not config.send_enabled:
            raise HTTPException(409, "Sunucuda Instagram gönderimi kapalı")
        if payload.publishing and os.getenv("INSTAGRAM_PUBLISH_ENABLED") != "1":
            raise HTTPException(409, "Sunucuda Instagram yayını kapalı")
        lock_operations(db)
        row = settings_row(db, user)
        if payload.dm_auto and not row.dm_auto:
            row.dm_enabled_at = datetime.now(UTC)
        row.dm_auto, row.publishing = payload.dm_auto, payload.publishing
        row.daily_dm_limit, row.brand_context = (
            payload.daily_dm_limit,
            payload.brand_context.strip(),
        )
        db.commit()
        return get_settings(db, user)

    @app.post("/api/social/assets", status_code=201)
    async def upload(request: Request, db: Db, user: Patron) -> dict[str, object]:
        owned_config(user)
        mime = request.headers.get("content-type", "").split(";")[0]
        limit = social.VIDEO_LIMIT if mime == "video/mp4" else social.IMAGE_LIMIT
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > limit:
                raise HTTPException(413, "Medya dosyası çok büyük")
        try:
            data, normalized_mime = social.normalize_asset(bytes(body), mime)
        except social.SocialError as error:
            raise HTTPException(422, str(error)) from None
        lock_operations(db)
        used = (
            db.scalar(
                select(
                    func.coalesce(func.sum(func.octet_length(SocialAsset.data)), 0)
                ).where(SocialAsset.company_id == user.company_id)
            )
            or 0
        )
        if used + len(data) > 250_000_000:
            raise HTTPException(409, "250 MB medya depolama sınırına ulaşıldı")
        asset = SocialAsset(
            company_id=user.company_id,
            token=secrets.token_hex(32),
            mime=normalized_mime,
            data=data,
        )
        db.add(asset)
        db.commit()
        return {
            "id": asset.id,
            "mime": asset.mime,
            "size": len(data),
            "preview": f"/api/social/assets/{asset.id}",
        }

    @app.get("/api/social/assets/{asset_id}")
    def preview(asset_id: int, db: Db, user: Patron) -> Response:
        row = db.scalar(
            select(SocialAsset).where(
                SocialAsset.id == asset_id, SocialAsset.company_id == user.company_id
            )
        )
        if row is None:
            raise HTTPException(404, "Medya bulunamadı")
        return Response(
            row.data,
            media_type=row.mime,
            headers={"Cache-Control": "private, no-store"},
        )

    @app.api_route(
        "/public/social-media/{token}", methods=["GET", "HEAD"], include_in_schema=False
    )
    def public_media(token: str, request: Request, db: Db) -> Response:
        if not re.fullmatch(r"[a-f0-9]{64}", token):
            raise HTTPException(404)
        row = db.scalar(
            select(SocialAsset).where(
                SocialAsset.token == token, SocialAsset.public_until > datetime.now(UTC)
            )
        )
        if row is None:
            raise HTTPException(404)
        data = row.data
        headers = {
            "Accept-Ranges": "bytes",
            "Cache-Control": "no-store",
            "Content-Length": str(len(data)),
        }
        code = 200
        requested = request.headers.get("range")
        if requested:
            match = re.fullmatch(r"bytes=(\d+)-(\d*)", requested)
            if not match:
                raise HTTPException(
                    416, headers={"Content-Range": f"bytes */{len(data)}"}
                )
            start, end = int(match[1]), int(match[2]) if match[2] else len(data) - 1
            end = min(end, len(data) - 1)
            if start > end:
                raise HTTPException(
                    416, headers={"Content-Range": f"bytes */{len(data)}"}
                )
            headers.update(
                {
                    "Content-Range": f"bytes {start}-{end}/{len(data)}",
                    "Content-Length": str(end - start + 1),
                }
            )
            data, code = data[start : end + 1], 206
        return Response(
            b"" if request.method == "HEAD" else data,
            status_code=code,
            media_type=row.mime,
            headers=headers,
        )

    @app.get("/api/social/posts")
    def posts(db: Db, user: Patron) -> list[dict[str, object]]:
        return [
            post_view(row)
            for row in db.scalars(
                select(SocialPost)
                .where(SocialPost.company_id == user.company_id)
                .order_by(SocialPost.id.desc())
                .limit(50)
            )
        ]

    def save_payload(
        db: Session, user: User, row: SocialPost, payload: PostInput
    ) -> None:
        if payload.asset_id is not None:
            asset = db.scalar(
                select(SocialAsset).where(
                    SocialAsset.id == payload.asset_id,
                    SocialAsset.company_id == user.company_id,
                )
            )
            if asset is None:
                raise HTTPException(404, "Medya bulunamadı")
            if (payload.media_type == "REELS") != (asset.mime == "video/mp4"):
                raise HTTPException(422, "Medya türü eşleşmiyor")
        if "\x00" in payload.caption or not payload.caption.strip():
            raise HTTPException(422, "Geçersiz açıklama")
        if payload.scheduled_at and (
            payload.scheduled_at.tzinfo is None
            or payload.scheduled_at <= datetime.now(UTC)
        ):
            raise HTTPException(
                422, "Zamanlama saat dilimi içeren ileri bir tarih olmalı"
            )
        row.asset_id, row.caption, row.media_type = (
            payload.asset_id,
            payload.caption.strip(),
            payload.media_type,
        )
        row.ai_generated, row.scheduled_at, row.approved_at = (
            payload.ai_generated,
            payload.scheduled_at,
            None,
        )

    @app.post("/api/social/posts", status_code=201)
    def create(payload: PostInput, db: Db, user: Patron) -> dict[str, object]:
        config = owned_config(user)
        row = SocialPost(
            company_id=user.company_id, account_id=config.account_id, status="draft"
        )
        save_payload(db, user, row, payload)
        db.add(row)
        db.commit()
        return post_view(row)

    @app.patch("/api/social/posts/{post_id}")
    def edit(
        post_id: int, payload: PostInput, db: Db, user: Patron
    ) -> dict[str, object]:
        owned_config(user)
        row = owned_post(db, user, post_id)
        if row.status != "draft":
            raise HTTPException(
                409, "Yalnız henüz işleme alınmamış taslak düzenlenebilir"
            )
        save_payload(db, user, row, payload)
        db.commit()
        return post_view(row)

    @app.post("/api/social/posts/{post_id}/approve")
    def approve(post_id: int, db: Db, user: Patron) -> dict[str, object]:
        config = owned_config(user)
        lock_operations(db)
        row = owned_post(db, user, post_id)
        if not social.can_publish(db, config):
            raise HTTPException(409, "İçerik yayını kapalı veya acil durdurma etkin")
        if row.status != "draft" or row.asset_id is None or not row.caption.strip():
            raise HTTPException(409, "Paylaşılacak görsel/video ve açıklama gerekli")
        try:
            social.public_origin()
        except social.SocialError:
            raise HTTPException(409, "Genel medya adresi yapılandırılmadı") from None
        row.approved_at = datetime.now(UTC)
        db.commit()
        return post_view(row)

    @app.post("/api/social/posts/{post_id}/cancel")
    def cancel(post_id: int, db: Db, user: Patron) -> dict[str, object]:
        row = owned_post(db, user, post_id)
        if row.status not in {"draft", "processing", "ready"}:
            raise HTTPException(
                409, "Bu aşamada iptal edilemez; Instagram hesabını kontrol et"
            )
        row.status, row.approved_at = "cancelled", None
        db.commit()
        return post_view(row)

    @app.get("/api/social/history")
    def history(user: Patron) -> list[dict[str, str]]:
        try:
            with httpx.Client() as client:
                return social.own_history(owned_config(user), client)
        except social.SocialError:
            raise HTTPException(
                502, "Instagram içerikleri alınamadı; hesap iznini kontrol et"
            ) from None

    @app.post("/api/social/content-plan", status_code=201)
    def content_plan(db: Db, user: Patron) -> dict[str, int]:
        owned_config(user)
        goal = create_goal(
            db,
            user.company_id,
            "butikai.app markası için web sitesi, WhatsApp randevu otomasyonu ve işletmelere AI desteği "
            "konularında üç Instagram içerik TASLAĞI hazırla. Her taslak için başlık, en fazla 800 karakter "
            "açıklama ve görsel/Reels sahne önerisi yaz. Yapılmış iş, müşteri yorumu, fiyat veya başarı "
            "oranı uydurma. Hiçbir içeriği yayımlama; yalnız metin taslağı üret.",
            max_agent_calls=4,
            max_tool_calls=0,
            token_budget=60000,
            max_messages=10,
            max_depth=1,
        )
        db.commit()
        return {"goal_id": goal.id}
