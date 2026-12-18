"""Onaylı dış iletişim (aşama 1): genel iletişim taslağı, e-posta gönderimi (Gmail SMTP) ve WhatsApp tıkla-gönder bağlantısı.

İlkeler: HER mesaj patron onayıyla gider; otomatik gönderim yoktur. Alıcı yalnız işletme/aday kaydından alınır (model adres
veya numara veremez). Kimlik bilgisi (GMAIL_APP_PASSWORD) yalnız ortam değişkeninden okunur; log, DB, yanıt ve hata
kodlarında bulunmaz (hatalar yalnız sabit kodla kaydedilir). Ağ erişimi yalnız `SMTP_FACTORY()` üzerindendir; testler
sahte istemci enjekte eder.
"""

import html
import logging
import os
import re
import smtplib
import ssl
from collections.abc import Callable
from datetime import UTC, datetime, timedelta, timezone
from email.message import EmailMessage
from email.utils import formataddr, formatdate, make_msgid
from typing import Any, Literal
from urllib.parse import quote, urlsplit

from sqlalchemy import func, select, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.models import Business, Lead, OutreachDraft, SiteAudit
from backend.site_texts import OPT_OUT_LINE, SENDER_PLACEHOLDER

log = logging.getLogger("outreach")

Channel = Literal["email", "whatsapp"]
MAX_BODY = 1500  # çalışanın yazdığı gövde; imza ve çıkış satırı kod tarafından eklenir
MAX_STORED_BODY = 4000
SIGNATURE_MAX = 300
TURKEY = timezone(timedelta(hours=3), "Europe/Istanbul")  # 2016'dan beri yaz saati yok; tzdata gerekmez
SMTP_HOST, SMTP_PORT, SMTP_TIMEOUT = "smtp.gmail.com", 465, 20
STUCK_AFTER = timedelta(minutes=5)  # 'sending' bu kadar sürerse süreç çökmüş sayılır → 'unknown'
OPEN_STATUSES = ("draft", "awaiting_approval", "approved", "sending", "unknown")  # tekrar taslağı engelleyenler
ADVISORY_NS = 731531

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,24}$")

SmtpFactory = Callable[[], Any]


def _default_smtp() -> Any:
    return smtplib.SMTP_SSL(SMTP_HOST, SMTP_PORT, timeout=SMTP_TIMEOUT, context=ssl.create_default_context())


SMTP_FACTORY: SmtpFactory = _default_smtp  # testler sahte istemciyle değiştirir


# --- alıcı doğrulama ---------------------------------------------------------------------------

def valid_email(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    candidate = value.strip()
    return candidate if len(candidate) <= 254 and EMAIL_RE.fullmatch(candidate) else None


def normalize_phone(value: object) -> str | None:
    """E.164 (`+905321234567`) döndürür; geçersizse None. Türk cep numaraları: 0532…, 532…, 90532…, +90 532…"""
    if not isinstance(value, str):
        return None
    raw = value.strip()
    if re.search(r"[^\d\s+()\-./]", raw) or "+" in raw[1:]:
        return None
    digits = re.sub(r"\D", "", raw)
    if not raw.startswith("+"):
        if digits.startswith("00"):
            digits = digits[2:]
        elif digits.startswith("0") and len(digits) == 11:
            digits = "90" + digits[1:]
        elif len(digits) == 10 and digits.startswith("5"):
            digits = "90" + digits
        elif not (digits.startswith("90") and len(digits) == 12):
            return None
    if digits.startswith("90"):
        return "+" + digits if re.fullmatch(r"905\d{9}", digits) else None
    return "+" + digits if 8 <= len(digits) <= 15 and not digits.startswith("0") else None


def whatsapp_url(recipient: str, body: str) -> str:
    return f"https://wa.me/{recipient.lstrip('+')}?text={quote(body, safe='')}"


# --- yapılandırma ------------------------------------------------------------------------------

def env_text(name: str) -> str:
    return " ".join(os.environ.get(name, "").split())  # satır sonu/boşluk temizliği (başlık enjeksiyonu yok)


def sender_identity() -> tuple[str, str, str] | None:
    """(ad, şirket, telefon). Ad ve şirket zorunlu; telefon isteğe bağlıdır."""
    name, company = env_text("OUTREACH_SENDER_NAME"), env_text("OUTREACH_COMPANY")
    return (name, company, env_text("OUTREACH_PHONE")) if name and company else None


def signature() -> str:
    identity = sender_identity()
    if identity is None:
        return SENDER_PLACEHOLDER
    name, company, phone = identity
    return "\n".join([name, company] + ([phone] if phone else []))


def email_configured() -> bool:
    return bool(env_text("GMAIL_ADDRESS") and os.environ.get("GMAIL_APP_PASSWORD", "").strip())


def daily_limit() -> int | None:
    """Günlük e-posta gönderim sınırı. 0 veya negatif değer sınırsız demektir (patron: kota olmasın)."""
    try:
        value = int(os.environ.get("OUTREACH_DAILY_LIMIT", "20"))
    except ValueError:
        return 20
    return value if value > 0 else None


def channel_status() -> dict[str, object]:
    return {
        "email": {"configured": email_configured(), "sender_ready": sender_identity() is not None,
                  "daily_limit": daily_limit(),
                  "note": None if email_configured() else "E-posta kanalı yapılandırılmadı (GMAIL_ADDRESS, GMAIL_APP_PASSWORD)."},
        "whatsapp": {"configured": True, "sender_ready": True, "daily_limit": None, "note": None},
    }


# --- taslak oluşturma --------------------------------------------------------------------------

def latest_facts(db: Session, business: Business) -> dict[str, object]:
    audit = db.scalar(select(SiteAudit).where(SiteAudit.business_id == business.id, SiteAudit.status == "fetched")
                      .order_by(SiteAudit.id.desc()).limit(1))
    return audit.facts if audit is not None and isinstance(audit.facts, dict) else {}


def same_site(mail: str, host: str) -> bool:
    """Adresin alan adı sitenin kendisi veya alt alan adı mı (nokta sınırıyla: kotuornek.com ≠ ornek.com)."""
    domain = mail.rsplit("@", 1)[-1].lower().removeprefix("www.")
    return bool(host) and (domain == host or domain.endswith("." + host))


def site_host(business: Business) -> str:
    website = business.data.get("website")
    try:
        host = (urlsplit(website).hostname or "") if isinstance(website, str) else ""
    except ValueError:
        host = ""
    return host.lower().removeprefix("www.")


def fact_values(facts: dict[str, object], key: str) -> list[str]:
    """Denetim olguları `{"value","source","confidence"}` sözlükleridir; yalnız güveni yüksek olanlar alınır."""
    items = facts.get(key)
    return [str(item["value"]) for item in items
            if isinstance(item, dict) and item.get("confidence") == "high" and isinstance(item.get("value"), str)]         if isinstance(items, list) else []


def resolve_contact(db: Session, business: Business, channel: Channel) -> tuple[str, str] | None:
    """(alıcı, kaynak). Kaynak "kayıt" (işletme kaydı) veya "site" (işletmenin kendi sitesinden çıkarılan, güveni yüksek
    denetim olgusu). E-postada işletme sitesinin alan adıyla eşleşen adres tercih edilir."""
    data = business.data
    if channel == "email":
        if (found := valid_email(data.get("email"))) is not None:
            return found, "kayıt"
        emails = [mail for item in fact_values(latest_facts(db, business), "emails") if (mail := valid_email(item))]
        host = site_host(business)
        emails.sort(key=lambda mail: not same_site(mail, host))
        return (emails[0], "site") if emails else None
    if (phone := normalize_phone(data.get("phone"))) is not None:
        return phone, "kayıt"
    phones = [num for item in fact_values(latest_facts(db, business), "phones") if (num := normalize_phone(item))]
    return (phones[0], "site") if phones else None


def compose_body(body: str) -> str:
    """Çalışanın gövdesine kod tarafından gönderen imzası ve çıkış satırı eklenir. Kırpma yalnız model gövdesine uygulanır;
    imza en çok SIGNATURE_MAX karakter, çıkış satırı asla kesilmez."""
    tail = "\n\n" + signature()[:SIGNATURE_MAX] + "\n\n" + OPT_OUT_LINE
    return body.strip()[:MAX_STORED_BODY - len(tail)] + tail


def clean_line(value: str, limit: int) -> str:
    return " ".join(value.split())[:limit]


def lock_company_outreach(db: Session, company_id: int) -> None:
    db.execute(text("SELECT pg_advisory_xact_lock(:ns, :id)"), {"ns": ADVISORY_NS, "id": company_id})


def open_duplicate(db: Session, lead_id: int, channel: str) -> OutreachDraft | None:
    return db.scalar(select(OutreachDraft).where(
        OutreachDraft.lead_id == lead_id, OutreachDraft.channel == channel,
        OutreachDraft.status.in_(OPEN_STATUSES)).limit(1))


def check_target(db: Session, company_id: int, business_id: int | None, lead_id: int | None, channel: Channel,
                 lock: bool = False) -> tuple[str | None, Business | None, Lead | None, tuple[str, str] | None]:
    """(ret_kodu, işletme, aday, (alıcı, kaynak)). Aday henüz yoksa None döner; kayıt `create_draft` içinde açılır."""
    lead: Lead | None = None
    if lead_id is not None:
        query = select(Lead, Business).join(Business, Business.id == Lead.business_id).where(
            Lead.id == lead_id, Business.company_id == company_id)
        found = db.execute(query.with_for_update(of=Lead) if lock else query).first()
        if found is None:
            return "not_found", None, None, None
        lead, business = found
    else:
        owned = db.scalar(select(Business).where(Business.id == business_id, Business.company_id == company_id))
        if owned is None:
            return "not_found", None, None, None
        business = owned
        lead_query = select(Lead).where(Lead.business_id == business.id)
        lead = db.scalar(lead_query.with_for_update() if lock else lead_query)
    if lead is not None and lead.status == "opted_out":
        return "opted_out", business, lead, None
    contact = resolve_contact(db, business, channel)
    if contact is None:
        return "no_contact", business, lead, None
    if lead is not None and open_duplicate(db, lead.id, channel) is not None:
        return "duplicate", business, lead, contact
    return None, business, lead, contact


def create_draft(db: Session, company_id: int, created_by: str, business_id: int | None, lead_id: int | None,
                 channel: Channel, subject: str | None, body: str) -> tuple[str | None, OutreachDraft | None]:
    """(ret_kodu, taslak). Taslak `awaiting_approval` olur; hiçbir şey gönderilmez."""
    code, business, lead, contact = check_target(db, company_id, business_id, lead_id, channel, lock=True)
    if code is not None or business is None or contact is None:
        return code or "not_found", None
    if lead is None:
        try:
            with db.begin_nested():
                lead = Lead(business_id=business.id)
                db.add(lead)
                db.flush()
        except IntegrityError:  # eşzamanlı ekleme: mevcut kaydı kilitleyip kuralları yeniden uygula
            code, business, lead, contact = check_target(db, company_id, business.id, None, channel, lock=True)
            if code is not None or business is None or lead is None or contact is None:
                return code or "not_found", None
    name = str(business.data.get("name") or "İşletme")
    row = OutreachDraft(
        company_id=company_id, redesign_id=None, business_id=business.id, lead_id=lead.id, channel=channel,
        subject=clean_line(subject or f"{name} için iletişim", 200) if channel == "email" else "",
        body=compose_body(body), source="EMPLOYEE" if created_by.startswith("employee") else "PIPELINE" if created_by == "pipeline" else "PATRON",
        opt_out_line=OPT_OUT_LINE, status="awaiting_approval", consent_confirmed=False, recipient=contact[0],
        recipient_source=contact[1], created_by=created_by[:40])
    db.add(row)
    db.flush()
    return None, row


# --- gönderim ----------------------------------------------------------------------------------

def start_of_day() -> datetime:
    """Günlük sınır Türkiye gününe (UTC+3) göre sayılır."""
    return datetime.now(TURKEY).replace(hour=0, minute=0, second=0, microsecond=0)


def sent_today(db: Session, company_id: int) -> int:
    return int(db.scalar(select(func.count()).select_from(OutreachDraft).where(
        OutreachDraft.company_id == company_id, OutreachDraft.channel == "email", OutreachDraft.sending_at >= start_of_day(),
        OutreachDraft.status.in_(("sending", "sent", "unknown")))) or 0)


def expire_stuck(db: Session, company_id: int) -> None:
    """Çökme sonrası 'sending' kalan taslaklar belirsiz ('unknown') sayılır; otomatik tekrar gönderilmez."""
    for row in db.scalars(select(OutreachDraft).where(
            OutreachDraft.company_id == company_id, OutreachDraft.status == "sending",
            OutreachDraft.sending_at < datetime.now(UTC) - STUCK_AFTER).with_for_update()):
        row.status, row.error_code = "unknown", "crash_unknown"


class SendRefused(Exception):
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code, self.message = code, message


REFUSALS = {
    "not_configured": "E-posta kanalı yapılandırılmadı (GMAIL_ADDRESS ve GMAIL_APP_PASSWORD gerekli).",
    "sender_missing": "Gönderen kimliği eksik (OUTREACH_SENDER_NAME ve OUTREACH_COMPANY gerekli).",
    "daily_limit": "Günlük e-posta gönderim sınırına ulaşıldı.",
    "opted_out": "İletişim kapalı: aday iletişimden çıkmış.",
    "bad_recipient": "Alıcı adresi geçersiz.",
    "reconfirm": "Taslak eski akışla, alıcı gösterilmeden onaylanmış; alıcıyı kontrol edip yeniden onaylayın.",
}


def needs_reconfirm(row: OutreachDraft) -> bool:
    """Yeni onay ucundan geçmemiş (approved_by boş) onaylı taslak gönderilemez; patron alıcıyı görerek yeniden onaylar."""
    return row.status == "approved" and row.approved_by is None


def reserve_send(db: Session, row: OutreachDraft) -> None:
    """approved → sending (kilit altında). Yapılandırma, kimlik, çıkış ve günlük sınır kontrolleri burada; ağ yok."""
    if not email_configured():
        raise SendRefused("not_configured", REFUSALS["not_configured"])
    if sender_identity() is None:
        raise SendRefused("sender_missing", REFUSALS["sender_missing"])
    lead = db.scalar(select(Lead).where(Lead.id == row.lead_id).with_for_update()) if row.lead_id else None
    if lead is not None and lead.status == "opted_out":
        raise SendRefused("opted_out", REFUSALS["opted_out"])
    if valid_email(row.recipient) is None:
        raise SendRefused("bad_recipient", REFUSALS["bad_recipient"])
    lock_company_outreach(db, row.company_id)
    limit = daily_limit()
    if limit is not None and sent_today(db, row.company_id) >= limit:
        raise SendRefused("daily_limit", REFUSALS["daily_limit"])
    address = env_text("GMAIL_ADDRESS")
    row.status, row.sending_at, row.error_code = "sending", datetime.now(UTC), None
    row.body = row.body.replace(SENDER_PLACEHOLDER, signature()[:SIGNATURE_MAX])  # gönderilen tam metin kayıtta kalır
    row.message_id = make_msgid(domain=address.rsplit("@", 1)[-1] or "localhost")[:300]


_DEMO_LINK_RE = re.compile(r"https://butikai\.online(?:/[A-Za-z0-9._~:/?#\[\]@!$&'()*+,;=%-]*)?")


def render_html_body(body: str, identity: tuple[str, str, str]) -> str:
    """ButikAI kurumsal HTML e-posta şablonu (düz metin yedeğiyle multipart/alternative; sıfır dış görsel)."""
    paragraphs = [block.strip() for block in body.strip().split("\n\n") if block.strip()]
    cta_url: str | None = None
    body_blocks: list[str] = []
    opt_out_html = ""
    for block in paragraphs:
        if OPT_OUT_LINE in block:
            opt_out_html = html.escape(block).replace("\n", "<br>")
            continue
        match = _DEMO_LINK_RE.search(block)
        if match and cta_url is None:
            cta_url = match.group(0).rstrip(".,;:!?)")
        escaped = html.escape(block)
        linked = _DEMO_LINK_RE.sub(
            lambda m: f'<a href="{m.group(0)}" style="color:#B4532A;text-decoration:underline;">{m.group(0)}</a>',
            escaped,
        )
        body_blocks.append(
            f'<p style="margin:0 0 16px 0;font-size:15px;line-height:1.65;color:#27221E;">'
            f'{linked.replace(chr(10), "<br>")}</p>'
        )

    cta_html = ""
    if cta_url:
        cta_label = "Canlı Demoyu İnceleyin &rarr;" if "/hizmetler/" in cta_url else "Örnekleri İnceleyin &rarr;"
        cta_html = (
            '<div style="margin:24px 0 26px 0;">'
            f'<a href="{html.escape(cta_url, quote=True)}" '
            'style="display:inline-block;background:#14110F;color:#FAF7F2;font-size:14px;font-weight:600;'
            'text-decoration:none;padding:13px 24px;border-radius:999px;letter-spacing:0.01em;">'
            f"{cta_label}</a></div>"
        )

    sender_name, sender_company, sender_phone = (html.escape(x) for x in identity)
    phone_part = f" &middot; {sender_phone}" if sender_phone else ""
    footer_opt = (
        f'<p style="margin:14px 0 0 0;font-size:12px;line-height:1.5;color:#8A8179;">{opt_out_html}</p>'
        if opt_out_html
        else ""
    )

    return (
        '<!doctype html><html lang="tr"><body style="margin:0;padding:0;background:#F3EFEA;'
        'font-family:-apple-system,BlinkMacSystemFont,\'Segoe UI\',Roboto,Helvetica,Arial,sans-serif;">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="background:#F3EFEA;padding:28px 12px;">'
        '<tr><td align="center">'
        '<table role="presentation" width="100%" cellspacing="0" cellpadding="0" '
        'style="max-width:600px;background:#FFFFFF;border:1px solid #E6DFD5;border-radius:16px;overflow:hidden;">'
        '<tr><td style="background:#14110F;padding:20px 28px;">'
        '<span style="font-size:16px;font-weight:700;letter-spacing:0.04em;color:#FAF7F2;">ButikAI</span>'
        '<span style="float:right;font-size:12px;color:#E5A177;">butikai.online</span>'
        "</td></tr>"
        '<tr><td style="padding:28px 28px 20px 28px;">'
        + "".join(body_blocks)
        + cta_html
        + '<div style="margin-top:24px;padding-top:16px;border-top:1px solid #ECE6DE;'
        'font-size:13px;line-height:1.55;color:#5C534B;">'
        f'<strong style="color:#14110F;">{sender_name}</strong><br>'
        f'{sender_company}{phone_part} &middot; '
        '<a href="https://butikai.online" style="color:#B4532A;text-decoration:none;">butikai.online</a>'
        "</div>"
        + footer_opt
        + "</td></tr></table></td></tr></table></body></html>"
    )


def build_message(row: OutreachDraft) -> EmailMessage:
    address, identity = env_text("GMAIL_ADDRESS"), sender_identity()
    assert identity is not None and row.recipient is not None and row.message_id is not None
    message = EmailMessage()
    message["From"] = formataddr((identity[0], address))
    message["To"] = row.recipient
    message["Subject"] = clean_line(row.subject, 200)
    message["Date"] = formatdate(localtime=False)
    message["Message-ID"] = row.message_id
    message["List-Unsubscribe"] = f"<mailto:{address}?subject={quote('ÇIKIŞ')}>"
    message.set_content(row.body, charset="utf-8")
    if os.environ.get("OUTREACH_HTML_ENABLED") == "1":
        message.add_alternative(render_html_body(row.body, identity), subtype="html", charset="utf-8")
    return message


def classify(error: BaseException, phase: str) -> tuple[Literal["failed", "unknown"], str]:
    """(durum, sabit hata kodu). Bağlantı/oturum aşamasındaki ve sunucunun zarfı reddettiği hatalarda mesaj kesin
    gitmemiştir (`failed`); veri aktarımı sırasındaki diğer hatalar belirsizdir (`unknown`). Hata metni saklanmaz."""
    timed_out = isinstance(error, TimeoutError)
    if isinstance(error, smtplib.SMTPAuthenticationError):
        return "failed", "smtp_auth"
    if isinstance(error, smtplib.SMTPRecipientsRefused | smtplib.SMTPSenderRefused):
        return "failed", "smtp_refused"
    if phase != "send":
        return "failed", "smtp_timeout" if timed_out else "smtp_connect"
    return "unknown", "smtp_timeout" if timed_out else "smtp_unknown"


def deliver(message: EmailMessage) -> tuple[Literal["sent", "failed", "unknown"], str | None]:
    """SMTP çağrısı; açık veritabanı işlemi DIŞINDA çalışır. (durum, hata_kodu)."""
    phase = "connect"
    try:
        with SMTP_FACTORY() as smtp:
            phase = "login"
            smtp.login(env_text("GMAIL_ADDRESS"), os.environ.get("GMAIL_APP_PASSWORD", "").strip())
            phase = "send"
            smtp.send_message(message)
        return "sent", None
    except Exception as error:  # hata metni loglanmaz/saklanmaz: yalnız tür ve sabit kod
        status, code = classify(error, phase)
        log.warning("outreach send %s (%s, %s)", status, code, type(error).__name__)
        return status, code


# --- görünüm -----------------------------------------------------------------------------------

def view(row: OutreachDraft, business_name: str | None = None) -> dict[str, object]:
    body = row.body.replace(SENDER_PLACEHOLDER, signature()[:SIGNATURE_MAX]) if row.status in ("draft", "awaiting_approval", "approved") \
        else row.body
    out: dict[str, object] = {
        "id": row.id, "redesign_id": row.redesign_id, "business_id": row.business_id, "business_name": business_name,
        "lead_id": row.lead_id, "channel": row.channel, "recipient": row.recipient, "subject": row.subject, "body": body,
        "source": row.source, "status": row.status, "created_by": row.created_by, "approved_by": row.approved_by,
        "decision_note": row.decision_note, "message_id": row.message_id if row.status == "sent" else None,
        "error_code": row.error_code, "consent_confirmed": row.consent_confirmed,
        "created_at": row.created_at.isoformat(),
        "decided_at": row.decided_at.isoformat() if row.decided_at else None,
        "sent_at": row.sent_at.isoformat() if row.sent_at else None,
        "sent_manual_at": row.sent_manual_at.isoformat() if row.sent_manual_at else None,
        "whatsapp_url": None, "recipient_source": row.recipient_source,
        "legacy_no_recipient": row.recipient is None,
    }
    out["needs_reconfirm"] = needs_reconfirm(row)
    if row.channel == "whatsapp" and row.status == "approved" and row.recipient and not needs_reconfirm(row):
        out["whatsapp_url"] = whatsapp_url(row.recipient, body)
    return out
