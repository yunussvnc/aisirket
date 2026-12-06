"""Verified WhatsApp Cloud API ingress; the inbox and replies require the patron session."""

from collections.abc import Callable, Iterator
from datetime import UTC, datetime, timedelta
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from backend import whatsapp_cloud
from backend.models import Company, Operations, User, WhatsAppMessage
from backend.workflow import lock_operations

WEBHOOK_PATH = "/webhooks/whatsapp"


class Reply(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str = Field(min_length=1, max_length=4096)


def message_view(row: WhatsAppMessage) -> dict[str, object]:
    return {"id": row.id, "sender": row.sender, "text": row.text, "received_at": row.received_at.isoformat(),
            "reply_status": row.reply_status, "reply_text": row.reply_text, "reply_error": row.reply_error}


def register(app: FastAPI, get_db: Callable[[], Iterator[Session]], current_user: Callable[..., User]) -> None:
    Db = Annotated[Session, Depends(get_db)]
    Patron = Annotated[User, Depends(current_user)]

    def configured() -> whatsapp_cloud.Settings:
        config = whatsapp_cloud.Settings.from_env()
        if not config.ready or config.company_id <= 0:
            raise HTTPException(503, "WhatsApp yapılandırılmadı")
        return config

    def owned(db: Session, user: User, message_id: int) -> WhatsAppMessage:
        config = configured()
        row = db.scalar(select(WhatsAppMessage).where(
            WhatsAppMessage.id == message_id, WhatsAppMessage.company_id == user.company_id,
            WhatsAppMessage.company_id == config.company_id,
            WhatsAppMessage.phone_id == config.phone_id).with_for_update())
        if row is None:
            raise HTTPException(404, "Mesaj bulunamadı")
        return row

    @app.get(WEBHOOK_PATH, response_class=PlainTextResponse, include_in_schema=False)
    def verify(request: Request) -> str:
        config = configured()
        try:
            return whatsapp_cloud.challenge(config, request.query_params.get("hub.mode", ""),
                                            request.query_params.get("hub.verify_token", ""),
                                            request.query_params.get("hub.challenge", ""))
        except whatsapp_cloud.CloudError:
            raise HTTPException(403, "Doğrulama başarısız") from None

    @app.post(WEBHOOK_PATH, include_in_schema=False)
    async def receive(request: Request, db: Db) -> dict[str, str]:
        config = configured()
        if db.get(Company, config.company_id) is None:
            raise HTTPException(503, "WhatsApp şirket eşlemesi eksik")
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > whatsapp_cloud.MAX_BODY:
                raise HTTPException(413, "İstek çok büyük")
        try:
            messages = whatsapp_cloud.parse_webhook(config, bytes(body), request.headers.get("x-hub-signature-256", ""))
        except whatsapp_cloud.CloudError as error:
            raise HTTPException(403 if str(error) == "invalid_signature" else 400, "Geçersiz bildirim") from None
        for message in messages:
            db.execute(insert(WhatsAppMessage).values(
                company_id=config.company_id, phone_id=config.phone_id, message_id=message.message_id,
                sender=message.sender, text=message.text, received_at=message.received_at,
            ).on_conflict_do_nothing(index_elements=["phone_id", "message_id"]))
        # Never ACK until commit. A failure must let Meta retry delivery.
        db.commit()
        return {"status": "ok"}

    @app.get("/api/integrations/whatsapp")
    def status(db: Db, user: Patron) -> dict[str, object]:
        config = whatsapp_cloud.Settings.from_env()
        own = config.ready and config.company_id > 0 and user.company_id == config.company_id
        latest = db.scalar(select(WhatsAppMessage).where(WhatsAppMessage.company_id == user.company_id)
                           .order_by(WhatsAppMessage.stored_at.desc()).limit(1))
        return {"configured": own, "send_enabled": own and config.send_enabled,
                "phone_id": config.phone_id if own else None, "webhook_path": WEBHOOK_PATH,
                "last_received_at": latest.stored_at.isoformat() if latest else None}

    @app.get("/api/integrations/whatsapp/messages")
    def inbox(db: Db, user: Patron) -> list[dict[str, object]]:
        return [message_view(row) for row in db.scalars(select(WhatsAppMessage).where(
            WhatsAppMessage.company_id == user.company_id).order_by(WhatsAppMessage.id.desc()).limit(50))]

    @app.post("/api/integrations/whatsapp/messages/{message_id}/reply")
    def reply(message_id: int, payload: Reply, db: Db, user: Patron) -> dict[str, object]:
        config = configured()
        if not config.send_enabled:
            raise HTTPException(409, "WhatsApp gönderimi kapalı")
        text = payload.text.strip()
        if not text:
            raise HTTPException(422, "Yanıt boş olamaz")
        lock_operations(db)
        operation = db.get(Operations, user.company_id)
        if operation is not None and operation.stopped:
            raise HTTPException(409, "Acil durdurma etkin")
        row = owned(db, user, message_id)
        # Once a network attempt has started this message can never be resent here.
        if row.reply_status != "none":
            raise HTTPException(409, "Bu mesaj için gönderim zaten denendi; WhatsApp'ı kontrol edin")
        now = datetime.now(UTC)
        if not timedelta(0) <= now - row.received_at < timedelta(hours=24):
            raise HTTPException(409, "24 saatlik yanıt süresi dolmuş")
        incoming = whatsapp_cloud.Incoming(row.message_id, row.sender, row.text, row.received_at)
        row.reply_status, row.reply_text, row.reply_at = "sending", text, now
        db.commit()  # Reserve durably BEFORE network. Crash => sending; never auto-retry.
        try:
            with httpx.Client() as client:
                row.reply_id = whatsapp_cloud.send_reply(config, incoming, text, client, now)
            row.reply_status = "sent"
        except whatsapp_cloud.CloudError as error:
            row.reply_error = str(error)
            row.reply_status = "unknown" if str(error) == "delivery_unknown" else "failed"
        db.commit()
        return message_view(row)
