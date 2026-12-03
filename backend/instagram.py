"""Owned-account Unified/Instagram Login adapter. No OAuth secrets in browser/DB."""

import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import httpx

MAX_BODY = 256_000
ID = re.compile(r"[0-9]{1,40}")


class InstagramError(Exception):
    """Only fixed secret-free error codes may leave this module."""


@dataclass(frozen=True)
class Settings:
    enabled: bool = False
    send_enabled: bool = False
    company_id: int = 0
    account_id: str = ""
    access_token: str = field(default="", repr=False)
    app_secret: str = field(default="", repr=False)
    verify_token: str = field(default="", repr=False)
    graph_version: str = "v27.0"
    api_mode: str = "unified"

    @classmethod
    def from_env(cls) -> "Settings":
        company = os.getenv("INSTAGRAM_COMPANY_ID", "")
        return cls(os.getenv("INSTAGRAM_ENABLED") == "1", os.getenv("INSTAGRAM_SEND_ENABLED") == "1",
                   int(company) if company.isascii() and company.isdigit() and len(company) < 10 else 0,
                   os.getenv("INSTAGRAM_ACCOUNT_ID", "").strip(),
                   os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip(),
                   os.getenv("META_APP_SECRET", "").strip(),
                   os.getenv("META_WEBHOOK_VERIFY_TOKEN", "").strip(),
                   os.getenv("INSTAGRAM_GRAPH_VERSION", "v27.0").strip(),
                   os.getenv("INSTAGRAM_API_MODE", "unified").strip())

    @property
    def ready(self) -> bool:
        return self.token_ready and len(self.app_secret) >= 16 and len(self.verify_token) >= 32

    @property
    def token_ready(self) -> bool:
        return bool(self.enabled and self.company_id > 0 and ID.fullmatch(self.account_id)
                    and self.access_token
                    and re.fullmatch(r"v\d{1,3}\.\d{1,2}", self.graph_version)
                    and self.api_mode in {"unified", "instagram"})

    @property
    def graph_host(self) -> str:
        return "graph.facebook.com" if self.api_mode == "unified" else "graph.instagram.com"


@dataclass(frozen=True)
class Incoming:
    message_id: str
    sender_id: str
    text: str
    received_at: datetime
    kind: str = "text"


def challenge(settings: Settings, mode: str, token: str, value: str) -> str:
    if not settings.ready:
        raise InstagramError("not_configured")
    if (mode != "subscribe" or not hmac.compare_digest(token.encode(), settings.verify_token.encode())
            or not re.fullmatch(r"[0-9]{1,100}", value)):
        raise InstagramError("verification_failed")
    return value


def parse_webhook(settings: Settings, body: bytes, signature: str) -> tuple[Incoming, ...]:
    if not settings.ready:
        raise InstagramError("not_configured")
    if len(body) > MAX_BODY:
        raise InstagramError("body_too_large")
    expected = "sha256=" + hmac.new(settings.app_secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected.encode(), signature.encode()):
        raise InstagramError("invalid_signature")
    try:
        payload = json.loads(body)
        if not isinstance(payload, dict) or payload.get("object") != "instagram":
            raise InstagramError("invalid_payload")
        result: dict[str, Incoming] = {}
        for entry in payload.get("entry", []):
            if str(entry.get("id")) != settings.account_id:
                continue
            for event in entry.get("messaging", []):
                message = event.get("message", {})
                sender = event.get("sender", {}).get("id", "")
                if (event.get("recipient", {}).get("id") != settings.account_id or sender == settings.account_id
                        or message.get("is_echo") or message.get("is_deleted") or message.get("is_unsupported")):
                    continue
                mid, text = message.get("mid", ""), message.get("text", "")
                if not isinstance(sender, str) or not ID.fullmatch(sender):
                    continue
                if not isinstance(mid, str) or not 1 <= len(mid) <= 300:
                    continue
                kind = "text"
                if not text and message.get("attachments"):
                    text, kind = "[Medya mesajı — Instagram uygulamasından görüntüleyin]", "attachment"
                if not isinstance(text, str) or not 1 <= len(text.strip()) <= 4096 or "\x00" in text or "\x00" in mid:
                    continue
                timestamp = event["timestamp"]
                if not isinstance(timestamp, (int, float)) or isinstance(timestamp, bool):
                    raise InstagramError("invalid_payload")
                stamp = datetime.fromtimestamp(timestamp / 1000, UTC)
                if stamp > datetime.now(UTC) + timedelta(minutes=5):
                    raise InstagramError("invalid_payload")
                result[mid] = Incoming(mid, sender, text.strip(), stamp, kind)
                if len(result) > 100:
                    raise InstagramError("too_many_messages")
        return tuple(result.values())
    except (ValueError, UnicodeError, TypeError, AttributeError, KeyError, OverflowError, OSError):
        raise InstagramError("invalid_payload") from None


def send_reply(settings: Settings, incoming: Incoming, text: str, client: httpx.Client,
               now: datetime | None = None) -> str:
    if not settings.ready or not settings.send_enabled:
        raise InstagramError("sending_disabled")
    if not timedelta(0) <= (now or datetime.now(UTC)) - incoming.received_at < timedelta(hours=24):
        raise InstagramError("reply_window_closed")
    if not ID.fullmatch(incoming.sender_id) or not 1 <= len(text.strip().encode()) <= 1000:
        raise InstagramError("invalid_reply")
    try:
        response = client.post(f"https://{settings.graph_host}/{settings.graph_version}/{settings.account_id}/messages",
                               headers={"Authorization": "Bearer " + settings.access_token},
                               json={"recipient": {"id": incoming.sender_id}, "message": {"text": text.strip()}},
                               timeout=10, follow_redirects=False)
    except httpx.HTTPError:
        raise InstagramError("delivery_unknown") from None
    # A server failure can follow acceptance; never automatically retry it.
    if response.status_code >= 500 or response.status_code in {408, 429}:
        raise InstagramError("delivery_unknown")
    if response.status_code >= 300:
        raise InstagramError("provider_rejected")
    try:
        message_id = response.json()["message_id"]
        if isinstance(message_id, str) and 1 <= len(message_id) <= 300:
            return message_id
    except (ValueError, KeyError, TypeError):
        pass
    raise InstagramError("delivery_unknown")


def check_account(settings: Settings, client: httpx.Client) -> str:
    """Read-only token/account test; never expose provider response or follow its links."""
    if not settings.token_ready:
        raise InstagramError("not_configured")
    suffix = "me/assigned_instagram_accounts" if settings.api_mode == "unified" else "me"
    fields = "id,username" if settings.api_mode == "unified" else "user_id,username"
    try:
        response = client.get(f"https://{settings.graph_host}/{settings.graph_version}/{suffix}",
                              params={"fields": fields}, headers={"Authorization": "Bearer " + settings.access_token},
                              timeout=10, follow_redirects=False)
    except httpx.HTTPError:
        raise InstagramError("connection_failed") from None
    if response.status_code >= 300:
        raise InstagramError("token_or_permissions_rejected")
    try:
        payload = response.json()
        rows = payload.get("data", [payload])
        for row in rows:
            key = "id" if settings.api_mode == "unified" else "user_id"
            username = row.get("username", "")
            if str(row.get(key)) == settings.account_id and isinstance(username, str) and re.fullmatch(r"[A-Za-z0-9_.]{1,30}", username):
                return username
    except (ValueError, AttributeError, TypeError):
        raise InstagramError("invalid_account_response") from None
    raise InstagramError("account_not_granted")
