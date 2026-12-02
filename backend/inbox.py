"""Gelen kutusu okuyucu (IMAP, imap.gmail.com): yanıtları gönderilen taslaklara eşler, sınıflar ve patrona haber verir.

Aynı GMAIL_ADDRESS/GMAIL_APP_PASSWORD kullanılır; kimlik bilgisi hiçbir yere yazılmaz. Posta kutusu yalnız okunur
(readonly + BODY.PEEK). Yanıtlara OTOMATİK CEVAP VERİLMEZ: ilgi ve sorular patrona e-postayla iletilir.
"""

import html
import imaplib
import logging
import os
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from email import message_from_bytes, policy
from email.message import EmailMessage, Message
from email.utils import parseaddr
from typing import Any

from sqlalchemy import Engine, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from backend import outreach, pipeline, sales_rules
from backend.models import Business, Lead, OutreachDraft, SalesReply

log = logging.getLogger("inbox")

IMAP_HOST = "imap.gmail.com"
INTERVAL = timedelta(minutes=30)
LOOKBACK_DAYS, MAX_MESSAGES, SENT_WINDOW = 7, 200, timedelta(days=60)
NOTIFY = ("interested", "question", "other")  # patrona hemen haber verilen sınıflar
LABELS = {"interested": "İLGİ GÖSTERDİ", "question": "SORU SORDU", "other": "YANIT VERDİ"}
MESSAGE_ID = re.compile(r"<[^<>\s]+>")


def _default_imap() -> Any:
    return imaplib.IMAP4_SSL(IMAP_HOST, timeout=30)


IMAP_FACTORY: Callable[[], Any] = _default_imap  # testler sahte istemciyle değiştirir


@dataclass
class Index:
    """Gönderilmiş taslaklar: Message-ID ve alıcı adresine göre (draft_id, business_id)."""
    by_message: dict[str, tuple[int, int | None]] = field(default_factory=dict)
    by_recipient: dict[str, tuple[int, int | None]] = field(default_factory=dict)


def load_index(engine: Engine, company_id: int, now: datetime) -> Index:
    index = Index()
    with Session(engine) as db:
        rows = db.execute(select(OutreachDraft.id, OutreachDraft.business_id, OutreachDraft.message_id,
                                 OutreachDraft.recipient).where(
            OutreachDraft.company_id == company_id, OutreachDraft.channel == "email",
            OutreachDraft.status.in_(("sent", "unknown")),
            func.coalesce(OutreachDraft.sent_at, OutreachDraft.sending_at) >= now - SENT_WINDOW)
            .order_by(OutreachDraft.id).limit(2000)).all()
    for draft_id, business_id, message_id, recipient in rows:
        if message_id:
            index.by_message[message_id.strip().lower()] = (draft_id, business_id)
        if recipient:
            index.by_recipient[recipient.strip().lower()] = (draft_id, business_id)  # sonraki (daha yeni) taslak kazanır
    return index


def sender_of(msg: Message) -> str:
    return parseaddr(str(msg.get("From", "")))[1].lower()


def is_bounce_like(msg: Message) -> bool:
    return bool(sales_rules.BOUNCE_SENDER.search(sales_rules.lower_tr(sender_of(msg)))
                or sales_rules.BOUNCE_SUBJECT.search(sales_rules.lower_tr(str(msg.get("Subject", "")))))


def match(msg: Message, index: Index, raw: str | None = None) -> tuple[int, int | None] | None:
    """Önce In-Reply-To/References, sonra gönderen adresi; geri dönen postada özgün Message-ID veya alıcı gövdede aranır."""
    refs = MESSAGE_ID.findall(f"{msg.get('In-Reply-To', '')} {msg.get('References', '')}")
    for ref in reversed(refs):
        if ref.lower() in index.by_message:
            return index.by_message[ref.lower()]
    if is_bounce_like(msg):
        if raw is None:
            return None
        lowered = raw.lower()
        for message_id, found in index.by_message.items():
            if message_id in lowered:
                return found
        for recipient, found in index.by_recipient.items():
            if recipient in lowered:
                return found
        return None
    return index.by_recipient.get(sender_of(msg))


def body_text(msg: Message) -> str:
    part = msg.get_body(preferencelist=("plain", "html")) if isinstance(msg, EmailMessage) else None
    if part is None:
        return ""
    try:
        content = str(part.get_content())
    except (LookupError, ValueError, KeyError):
        return ""
    if part.get_content_type() == "text/html":
        content = html.unescape(re.sub(r"<[^>]+>", " ", content))
    return content


def fetch_recent(wanted: Callable[[Message], bool], now: datetime) -> list[Message]:
    """IMAP'ten son günlerin postasını salt okunur çeker; önce başlık, yalnız ilgili iletinin tamamı."""
    connection = IMAP_FACTORY()
    out: list[Message] = []
    try:
        connection.login(outreach.env_text("GMAIL_ADDRESS"), os.environ.get("GMAIL_APP_PASSWORD", "").strip())
        connection.select("INBOX", readonly=True)
        since = (now - timedelta(days=LOOKBACK_DAYS)).strftime("%d-%b-%Y")
        _, data = connection.search(None, "SINCE", since)
        for num in (data[0].split() if data and data[0] else [])[-MAX_MESSAGES:]:
            _, parts = connection.fetch(num, "(BODY.PEEK[HEADER])")
            header = message_from_bytes(parts[0][1], policy=policy.default)
            if not wanted(header):
                continue
            _, parts = connection.fetch(num, "(BODY.PEEK[])")
            out.append(message_from_bytes(parts[0][1], policy=policy.default))
    finally:
        try:
            connection.logout()
        except Exception:  # bağlantı zaten kopmuş olabilir
            pass
    return out


def store_reply(db: Session, company_id: int, msg: Message, found: tuple[int, int | None]) -> SalesReply | None:
    """Yanıtı kaydeder ve sınıfın gerektirdiği durum değişikliğini uygular. Tekrar eden ileti None döner."""
    message_id = str(msg.get("Message-ID", "")).strip()[:300] or f"<no-id-{hash(str(msg.get('Date')))}>"
    text = body_text(msg)
    auto = str(msg.get("Auto-Submitted", "no")).lower() != "no" or str(msg.get("Precedence", "")).lower() in (
        "auto_reply", "bulk", "junk")
    kind = sales_rules.classify_reply(str(msg.get("Subject", "")), text, sender_of(msg), auto)
    inserted = db.execute(pg_insert(SalesReply).values(
        company_id=company_id, draft_id=found[0], business_id=found[1], message_id=message_id,
        from_address=sender_of(msg)[:254], subject=" ".join(str(msg.get("Subject", "")).split())[:300],
        excerpt=(sales_rules.reply_text(text) or text)[:1500], classification=kind)
        .on_conflict_do_nothing(index_elements=["company_id", "message_id"]).returning(SalesReply.id)).scalar()
    if inserted is None:
        return None
    lead = db.scalar(select(Lead).where(Lead.business_id == found[1]).with_for_update()) if found[1] else None
    if lead is not None:
        if kind == "opt_out":
            lead.status = "opted_out"
        elif kind == "interested" and lead.status != "opted_out":
            lead.status = "hot"
    return db.get_one(SalesReply, inserted)


def notify_reply(engine: Engine, reply_id: int) -> bool:
    with Session(engine) as db:
        reply = db.get_one(SalesReply, reply_id)
        business = db.get(Business, reply.business_id) if reply.business_id else None
        name = outreach.clean_line(str(business.data.get("name")) if business else reply.from_address, 120)
        kind, sender, excerpt, subject = reply.classification, reply.from_address, reply.excerpt, reply.subject
    label = LABELS[kind]
    title = ("SICAK ADAY: " if kind == "interested" else "Yanıt: ") + f"{name} {label.lower()}"
    body = (f"İşletme: {name}\nDurum: {label}\nGönderen: {sender}\nKonu: {subject}\n\nMesajı:\n{excerpt}\n\n"
            f"Bu yanıta otomatik cevap verilmedi; dönüşü siz yapın.\nPanel: {pipeline.panel_link()}")
    if not pipeline.notify_boss(title, body):
        return False
    with Session(engine) as db, db.begin():
        db.get_one(SalesReply, reply_id).notified_at = datetime.now(UTC)
    return True


def flush_notifications(engine: Engine, company_id: int) -> int:
    with Session(engine) as db:
        pending = list(db.scalars(select(SalesReply.id).where(
            SalesReply.company_id == company_id, SalesReply.notified_at.is_(None),
            SalesReply.classification.in_(NOTIFY)).order_by(SalesReply.id)))
    return sum(1 for reply_id in pending if notify_reply(engine, reply_id))


def process(engine: Engine, company_id: int, now: datetime) -> dict[str, int]:
    index = load_index(engine, company_id, now)
    own = outreach.env_text("GMAIL_ADDRESS").lower()
    if not index.by_message and not index.by_recipient:
        return {"stored": 0}

    def wanted(header: Message) -> bool:
        return sender_of(header) != own and (is_bounce_like(header) or match(header, index) is not None)

    stored = 0
    for msg in fetch_recent(wanted, now):
        try:
            raw = msg.as_string() + "\n" + body_text(msg)  # gövde aktarım kodlamalı olabilir
        except (LookupError, ValueError):
            raw = None
        found = match(msg, index, raw)
        if found is None:
            continue
        with Session(engine) as db, db.begin():
            if store_reply(db, company_id, msg, found) is not None:
                stored += 1
    flush_notifications(engine, company_id)
    pipeline.check_auto_pause(engine, company_id)  # bounce oranı değişmiş olabilir
    return {"stored": stored}


def run_inbox(engine: Engine, company_id: int, now: datetime) -> dict[str, int] | None:
    """30 dakikada bir çalışır; son deneme önce kaydedilir, hata durumunda IMAP'e sürekli yüklenilmez."""
    if not outreach.email_configured():
        return None
    with Session(engine) as db, db.begin():
        state = pipeline.get_state(db, company_id)
        if state.last_inbox_at is not None and now - state.last_inbox_at < INTERVAL:
            return None
        state.last_inbox_at = now
    try:
        return process(engine, company_id, now)
    except Exception as error:
        log.warning("inbox failed (%s)", type(error).__name__)
        return {"error": 1}
