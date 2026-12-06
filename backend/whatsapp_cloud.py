"""Meta Cloud API adapter preparation. Disabled by default; no implicit sends/retries.

This adapter does not expose a public webhook or book a real calendar by itself.
The integration runbook records the remaining account, routing and calendar work.
"""

import hashlib
import hmac
import json
import os
import re
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

import httpx

MAX_BODY = 256_000
PHONE = re.compile(r"[1-9][0-9]{6,14}")


class CloudError(Exception):
    """Fixed, secret-free failure code."""


@dataclass(frozen=True)
class Settings:
    enabled: bool = False
    send_enabled: bool = False
    phone_id: str = ""
    access_token: str = field(default="", repr=False)
    app_secret: str = field(default="", repr=False)
    verify_token: str = field(default="", repr=False)
    graph_version: str = ""
    company_id: int = 0

    @classmethod
    def from_env(cls) -> "Settings":
        def env(*names: str) -> str:
            # WhatsApp shares the Meta app with Instagram, so the app secret and
            # verify token fall back to the shared META_* values.
            return next((value for name in names if (value := os.getenv(name, "").strip())), "")

        company = os.getenv("WHATSAPP_COMPANY_ID", "")
        return cls(os.getenv("WHATSAPP_ENABLED") == "1", os.getenv("WHATSAPP_SEND_ENABLED") == "1",
                   env("WHATSAPP_PHONE_NUMBER_ID"), env("WHATSAPP_ACCESS_TOKEN"),
                   env("WHATSAPP_APP_SECRET", "META_APP_SECRET"),
                   env("WHATSAPP_VERIFY_TOKEN", "META_WEBHOOK_VERIFY_TOKEN"),
                   env("WHATSAPP_GRAPH_VERSION") or "v27.0",
                   int(company) if company.isascii() and company.isdigit() and len(company) < 10 else 0)

    @property
    def ready(self) -> bool:
        return bool(self.enabled and self.phone_id.isdigit() and self.access_token and len(self.app_secret) >= 16
                    and len(self.verify_token) >= 16 and re.fullmatch(r"v\d{1,3}\.\d{1,2}", self.graph_version))


@dataclass(frozen=True)
class Incoming:
    message_id: str
    sender: str
    text: str
    received_at: datetime


def challenge(settings: Settings, mode: str, token: str, value: str) -> str:
    if not settings.ready:
        raise CloudError("not_configured")
    if (mode != "subscribe" or not hmac.compare_digest(token.encode(), settings.verify_token.encode())
            or not re.fullmatch(r"[0-9]{1,100}", value)):
        raise CloudError("verification_failed")
    return value


def parse_webhook(settings: Settings, body: bytes, signature: str) -> tuple[Incoming, ...]:
    if not settings.ready:
        raise CloudError("not_configured")
    if len(body) > MAX_BODY:
        raise CloudError("body_too_large")
    expected = "sha256=" + hmac.new(settings.app_secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected.encode(), signature.encode()):
        raise CloudError("invalid_signature")
    try:
        payload = json.loads(body)
    except (ValueError, UnicodeError):
        raise CloudError("invalid_payload") from None
    if not isinstance(payload, dict) or payload.get("object") != "whatsapp_business_account":
        raise CloudError("invalid_payload")
    out: dict[str, Incoming] = {}
    try:
        for entry in payload.get("entry", []):
            for change in entry.get("changes", []):
                value = change.get("value", {})
                if change.get("field") != "messages" or value.get("metadata", {}).get("phone_number_id") != settings.phone_id:
                    continue
                for message in value.get("messages", []):
                    sender, message_id = message.get("from", ""), message.get("id", "")
                    text = message.get("text", {}).get("body", "") if message.get("type") == "text" else ""
                    if message.get("type") == "interactive":
                        interactive = message.get("interactive", {})
                        text = interactive.get(interactive.get("type", ""), {}).get("id", "")
                    if not isinstance(sender, str) or not PHONE.fullmatch(sender) or not isinstance(message_id, str):
                        continue
                    if not 1 <= len(message_id) <= 300 or not isinstance(text, str) or not 1 <= len(text.strip()) <= 4096:
                        continue
                    stamp = datetime.fromtimestamp(int(message["timestamp"]), UTC)
                    out[message_id] = Incoming(message_id, sender, text.strip(), stamp)
                    if len(out) > 100:
                        raise CloudError("too_many_messages")
    except (AttributeError, KeyError, TypeError, ValueError, OverflowError, OSError):
        raise CloudError("invalid_payload") from None
    return tuple(out.values())


def send_reply(settings: Settings, incoming: Incoming, text: str, client: httpx.Client,
               now: datetime | None = None) -> str:
    """Explicit inbound reply only. Caller must persist deduplication and human consent.

    No marketing, reminders outside the window, templates, or automatic retries.
    """
    if not settings.ready or not settings.send_enabled:
        raise CloudError("sending_disabled")
    now = now or datetime.now(UTC)
    age = now - incoming.received_at
    if not timedelta(0) <= age < timedelta(hours=24):
        raise CloudError("reply_window_closed")
    if not PHONE.fullmatch(incoming.sender) or not 1 <= len(text.strip()) <= 4096:
        raise CloudError("invalid_reply")
    url = f"https://graph.facebook.com/{settings.graph_version}/{settings.phone_id}/messages"
    try:
        response = client.post(url, headers={"Authorization": "Bearer " + settings.access_token}, timeout=10,
                               follow_redirects=False,
                               json={"messaging_product": "whatsapp", "to": incoming.sender, "type": "text",
                                     "text": {"body": text.strip(), "preview_url": False}})
    except httpx.HTTPError:
        raise CloudError("delivery_unknown") from None
    if response.status_code >= 300:
        raise CloudError("provider_rejected")
    try:
        message_id = response.json()["messages"][0]["id"]
        if isinstance(message_id, str) and 1 <= len(message_id) <= 300:
            return message_id
    except (ValueError, KeyError, IndexError, TypeError):
        pass
    raise CloudError("delivery_unknown")
