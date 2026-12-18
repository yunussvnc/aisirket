"""Otomatik satış hattı çekirdeği: durum, aşama kaydı, keşif, e-posta zenginleştirme, taslak, Atlas inceleme kapısı ve gönderici.

Hat yalnız `SALES_PIPELINE_ENABLED=1` iken ve acil durdurma anahtarı kapalıyken çalışır. Patron mesaj başına onay vermez;
yerine Atlas'ın kural kapısı (`review`) vardır: kural dışı taslak reddedilir ve gönderilmez. Kimlik bilgileri yalnız
ortam değişkeninden okunur ve hiçbir yere yazılmaz.
"""

import html
import logging
import os
import random
import re
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from email.message import EmailMessage
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import Engine, and_, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from backend import outreach, sales_rules, site_service, tools
from backend.discovery import parse_serpapi_maps, save_listings
from backend.models import (
    Business, Lead, Operations, OutreachDraft, SalesPipelineRun, SalesPipelineState, SalesReply,
)
from backend.site_texts import OPT_OUT_LINE, SENDER_PLACEHOLDER
from backend.workflow import lock_operations

log = logging.getLogger("pipeline")

TURKEY = outreach.TURKEY
SEND_START, SEND_END = (11, 30), (17, 0)  # İstanbul saati; hafta içi
SEARCH_PAGES, PAGE_SIZE = 2, 20
RESEARCH_SLICES = 4  # günde 4 ayrı segment+ilçe; ücretsiz SerpAPI (ayda 250) için SERPAPI_DAILY_LIMIT=8 önerilir
ENRICH_LIMIT = 40
CONTACT_PATHS = ("/iletisim", "/contact", "/bize-ulasin")
FOLLOW_UP_AFTER = timedelta(days=3)
RETRY_DELAY = timedelta(minutes=30)
RETRYABLE = ("smtp_auth", "smtp_connect")
SAMPLE, MIN_SAMPLE, MAX_BAD_RATIO = 20, 10, 0.2  # son 20 gönderim; en az 10 örnek; %20'den fazlası sorunluysa duraklat
STUCK_RUN = timedelta(hours=2)
MAX_ATTEMPTS = 3
PENDING_FACTOR = 2  # bekleyen taslak sayısı en çok günlük sınırın 2 katı


def spacing() -> float:
    """İki gönderim arası rastgele bekleme (saniye); testler değiştirir."""
    return random.uniform(180, 540)


SPACING: Callable[[], float] = spacing


def enabled() -> bool:
    return os.environ.get("SALES_PIPELINE_ENABLED") == "1"


def local(now: datetime) -> datetime:
    return now.astimezone(TURKEY)


def is_workday(now: datetime) -> bool:
    return local(now).weekday() < 5


def in_send_window(now: datetime) -> bool:
    moment = local(now)
    return is_workday(now) and SEND_START <= (moment.hour, moment.minute) < SEND_END


def local_day_bounds(now: datetime) -> tuple[datetime, datetime]:
    start = local(now).replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


# --- durum ve aşama kaydı ----------------------------------------------------------------------

def get_state(db: Session, company_id: int) -> SalesPipelineState:
    db.execute(pg_insert(SalesPipelineState).values(company_id=company_id).on_conflict_do_nothing())
    return db.scalars(select(SalesPipelineState).where(SalesPipelineState.company_id == company_id)
                      .with_for_update()).one()


def auto_send_on(state: SalesPipelineState) -> bool:
    """Otomatik gönderim ayrı anahtardır (varsayılan KAPALI): panel bayrağı veya SALES_AUTO_SEND_ENABLED=1."""
    return state.auto_send or os.environ.get("SALES_AUTO_SEND_ENABLED") == "1"


def paused(state: SalesPipelineState) -> bool:
    return state.kill_switch or state.auto_paused


def operations_stopped(db: Session, company_id: int) -> bool:
    return bool(db.scalar(select(Operations.stopped).where(Operations.company_id == company_id)))


def claim_stage(db: Session, company_id: int, stage: str, day: date, now: datetime) -> bool:
    """Günde bir kez çalışma hakkı; başarısız veya takılı kalmış aşama en çok 3 denemeye kadar yeniden alınır."""
    inserted = db.execute(pg_insert(SalesPipelineRun).values(
        company_id=company_id, stage=stage, day=day, status="running", result={}, updated_at=now)
        .on_conflict_do_nothing(index_elements=["company_id", "stage", "day"]).returning(SalesPipelineRun.id)).scalar()
    if inserted is not None:
        return True
    retried = db.execute(update(SalesPipelineRun).where(
        SalesPipelineRun.company_id == company_id, SalesPipelineRun.stage == stage, SalesPipelineRun.day == day,
        SalesPipelineRun.attempts < MAX_ATTEMPTS,
        or_(SalesPipelineRun.status == "failed",
            and_(SalesPipelineRun.status == "running", SalesPipelineRun.updated_at < now - STUCK_RUN)))
        .values(status="running", attempts=SalesPipelineRun.attempts + 1, updated_at=now)
        .returning(SalesPipelineRun.id)).scalar()
    return retried is not None


def run_stage(engine: Engine, company_id: int, stage: str, now: datetime,
              work: Callable[[], dict[str, Any]]) -> dict[str, Any] | None:
    """Aşamayı günde bir kez çalıştırır ve sonucu kaydeder. Hata hatta sınırı aşmaz; yalnız tür adı saklanır."""
    day = local(now).date()
    with Session(engine) as db, db.begin():
        if not claim_stage(db, company_id, stage, day, now):
            return None
    status, result = "done", {}
    try:
        result = work()
        if result.get("skipped"):
            status = "skipped"
    except Exception as error:  # tek aşamanın hatası worker'ı durdurmaz
        log.warning("pipeline stage %s failed (%s)", stage, type(error).__name__)
        status, result = "failed", {"error": type(error).__name__}
    with Session(engine) as db, db.begin():
        db.execute(update(SalesPipelineRun).where(
            SalesPipelineRun.company_id == company_id, SalesPipelineRun.stage == stage, SalesPipelineRun.day == day)
            .values(status=status, result=result, updated_at=now))
    return result


# --- patrona e-posta ---------------------------------------------------------------------------

def boss_address() -> str:
    return outreach.env_text("BOSS_NOTIFY_EMAIL") or outreach.env_text("GMAIL_ADDRESS")


def panel_link() -> str:
    return outreach.env_text("PANEL_URL") or "(PANEL_URL tanımlı değil)"


def notify_boss(subject: str, body: str) -> bool:
    """Patrona düz metin e-posta (aynı Gmail hesabından). Başarısızlıkta yalnız tür loglanır; sır asla yazılmaz."""
    to = boss_address()
    if not outreach.email_configured() or not to:
        return False
    message = EmailMessage()
    message["From"] = outreach.env_text("GMAIL_ADDRESS")
    message["To"] = to
    message["Subject"] = outreach.clean_line(subject, 200)
    message.set_content(body, charset="utf-8")
    try:
        with outreach.SMTP_FACTORY() as smtp:
            smtp.login(outreach.env_text("GMAIL_ADDRESS"), os.environ.get("GMAIL_APP_PASSWORD", "").strip())
            smtp.send_message(message)
        return True
    except Exception as error:
        log.warning("boss notify failed (%s)", type(error).__name__)
        return False


# --- 09:00 keşif -------------------------------------------------------------------------------

def research(engine: Engine, company_id: int, now: datetime) -> dict[str, Any]:
    """Günün RESEARCH_SLICES ayrı segment+ilçe dilimini SerpAPI (Google Maps) ile arar.

    Her sayfa `tools.reserve_quota` ile günlük kotadan düşer; kota bitince arama durur. Bir dilimin
    hatası diğer dilimleri durdurmaz.
    """
    cfg = tools.config("serpapi")
    if not cfg.ready:
        return {"skipped": True, "reason": "serpapi_not_configured"}
    slices = sales_rules.daily_slices(local(now).date(), RESEARCH_SLICES)
    if os.environ.get("FACTORY_B2B_SPRINT_ENABLED") == "1":
        slices = sales_rules.factory_slices(local(now).date(), RESEARCH_SLICES) + slices
    found = imported = 0
    report: list[dict[str, Any]] = []
    for segment, city, district in slices:
        slice_found = slice_imported = 0
        for page in range(SEARCH_PAGES):
            with Session(engine) as db, db.begin():
                lock_operations(db)
                if not tools.reserve_quota(db, "serpapi"):
                    report.append({"segment": segment, "city": city, "district": district, "found": slice_found,
                                   "imported": slice_imported, "quota": "exhausted"})
                    return {"segment": slices[0][0], "district": slices[0][2], "found": found + slice_found,
                            "imported": imported + slice_imported, "slices": report}
            try:
                payload = tools.serpapi_call({
                    "engine": "google_maps", "type": "search", "q": f"{segment} {district}, {city}, Türkiye",
                    "hl": "tr", "start": str(page * PAGE_SIZE)})
                listings = parse_serpapi_maps(payload, city, segment)
            except (tools.FetchError, ValueError):
                break
            listings = [item.model_copy(update={"district": district}) for item in listings]
            with Session(engine) as db, db.begin():
                result = save_listings(db, company_id, "serpapi", listings)
            slice_found += len(listings)
            slice_imported += result["imported"]
            if len(listings) < PAGE_SIZE:
                break
        found += slice_found
        imported += slice_imported
        report.append({"segment": segment, "city": city, "district": district, "found": slice_found,
                       "imported": slice_imported})
    return {"segment": slices[0][0], "district": slices[0][2], "found": found, "imported": imported, "slices": report}


# --- 10:00 e-posta zenginleştirme --------------------------------------------------------------

MAILTO = re.compile(r"mailto:([^\"'?>\s]+)", re.I)
ANY_EMAIL = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]+(?:\.[A-Za-z0-9\-]+)*\.[A-Za-z]{2,24}")
JUNK = re.compile(r"(sentry|wixpress|example\.|domain\.com|\.(png|jpe?g|gif|svg|webp|js|css)$)", re.I)


def extract_emails(text: str) -> list[str]:
    """Metin/HTML içindeki geçerli, tekrarsız adresler (küçük harfe çevrilmiş); görsel/şablon artıkları atılır."""
    unescaped = html.unescape(text)
    found: list[str] = []
    for raw in MAILTO.findall(unescaped) + ANY_EMAIL.findall(unescaped):
        mail = outreach.valid_email(raw.strip().lower())
        if mail and not JUNK.search(mail) and mail not in found:
            found.append(mail)
    return found


def pick_email(host: str, home: list[str], contact: list[str], extra: list[str]) -> tuple[str, str] | None:
    """(adres, kaynak). Yalnız işletmenin kendi alan adı; ya da iletişim sayfasında açıkça yazılı adres."""
    for mail in home + contact + extra:
        if outreach.same_site(mail, host):
            return mail, "site"
    for mail in contact:
        return mail, "iletişim sayfası"
    return None


def contact_emails(url: str) -> list[str]:
    parts = urlsplit(url)
    origin = f"{parts.scheme}://{parts.netloc}"
    fetcher = site_service.FETCHER_FACTORY()
    found: list[str] = []
    for path in CONTACT_PATHS:
        result = fetcher.fetch(origin + path)
        if result.status == "fetched" and result.html:
            found += [mail for mail in extract_emails(result.html) if mail not in found]
        if found:
            break
    return found


def firecrawl_emails(engine: Engine, url: str) -> list[str]:
    if not tools.config("firecrawl").ready:
        return []
    with Session(engine) as db, db.begin():
        lock_operations(db)
        if not tools.reserve_quota(db, "firecrawl"):  # FIRECRAWL_DAILY_LIMIT
            return []
    try:
        payload = tools._firecrawl(url)
    except tools.FetchError:
        return []
    data = payload.get("data") if isinstance(payload, dict) else None
    markdown = data.get("markdown") if isinstance(data, dict) else None
    return extract_emails(markdown) if isinstance(markdown, str) else []


def enrich_business(engine: Engine, business_id: int) -> str | None:
    """Bulunan adresin kaynağını döner (bulunamazsa None). Ağ çağrıları açık işlem dışındadır."""
    with Session(engine) as db:
        business = db.get_one(Business, business_id)
        url = site_service.business_website(business)
        host = outreach.site_host(business)
    assert url is not None
    home: list[str] = []
    try:
        with Session(engine) as db:  # audit_business işlemi kendisi yönetir (ağ öncesi rollback)
            audit, _ = site_service.audit_business(db, db.get_one(Business, business_id))
            db.commit()
            facts = audit.facts if isinstance(audit.facts, dict) else {}
            items = facts.get("emails")
            home = [str(item["value"]).lower() for item in items
                    if isinstance(item, dict) and isinstance(item.get("value"), str)] if isinstance(items, list) else []
    except Exception as error:
        log.warning("enrich audit failed (%s)", type(error).__name__)
    contact: list[str] = []
    if not any(outreach.same_site(mail, host) for mail in home):
        try:
            contact = contact_emails(url)
        except Exception as error:
            log.warning("enrich contact failed (%s)", type(error).__name__)
    extra: list[str] = []
    if pick_email(host, home, contact, []) is None:
        extra = [mail for mail in firecrawl_emails(engine, url) if outreach.same_site(mail, host)]
    chosen = pick_email(host, home, contact, extra)
    if chosen is not None and chosen[0] in extra and chosen[0] not in home + contact:
        chosen = (chosen[0], "firecrawl")
    with Session(engine) as db, db.begin():
        business = db.get_one(Business, business_id)
        update_data = {**business.data, "email_checked_at": datetime.now(UTC).isoformat()}
        if chosen is not None:
            update_data.update(email=chosen[0], email_source=chosen[1])
        business.data = update_data
    return chosen[1] if chosen else None


def enrich(engine: Engine, company_id: int, now: datetime, limit: int = ENRICH_LIMIT) -> dict[str, Any]:
    with Session(engine) as db:
        todo = [row.id for row in db.scalars(select(Business).where(Business.company_id == company_id)
                                             .order_by(Business.id.desc()).limit(500))
                if site_service.business_website(row) and not row.data.get("email_checked_at")
                and not outreach.valid_email(row.data.get("email"))][:limit]
    found = 0
    for business_id in todo:
        if enrich_business(engine, business_id) is not None:
            found += 1
    return {"checked": len(todo), "emails_found": found}


# --- 11:00 taslak ------------------------------------------------------------------------------

def reply_exists(db: Session, business_id: int) -> bool:
    """Otomatik yanıt dışındaki herhangi bir yanıt dizisini durdurur."""
    return db.scalar(select(SalesReply.id).where(
        SalesReply.business_id == business_id, SalesReply.classification != "auto_reply").limit(1)) is not None


def pending_count(db: Session, company_id: int) -> int:
    return int(db.scalar(select(func.count()).select_from(OutreachDraft).where(
        OutreachDraft.company_id == company_id, OutreachDraft.channel == "email",
        OutreachDraft.created_by.in_(("pipeline",)), OutreachDraft.status.in_(("awaiting_approval", "approved")))) or 0)


def add_draft(db: Session, company_id: int, business: Business, subject: str, body: str,
              follow_up_of: OutreachDraft | None) -> bool:
    code, row = outreach.create_draft(db, company_id, "pipeline", business.id, None, "email", subject, body)
    if code is not None or row is None:
        return False
    if follow_up_of is not None:
        row.step, row.follow_up_of = 2, follow_up_of.id
    return True


def due_follow_ups(db: Session, company_id: int, now: datetime) -> list[tuple[OutreachDraft, Business]]:
    firsts = db.scalars(select(OutreachDraft).where(
        OutreachDraft.company_id == company_id, OutreachDraft.created_by == "pipeline", OutreachDraft.step == 1,
        OutreachDraft.status == "sent", OutreachDraft.sent_at <= now - FOLLOW_UP_AFTER).order_by(OutreachDraft.id))
    due: list[tuple[OutreachDraft, Business]] = []
    for first in firsts:
        if first.business_id is None or db.scalar(select(OutreachDraft.id).where(
                OutreachDraft.follow_up_of == first.id).limit(1)) is not None:
            continue
        lead = db.scalar(select(Lead).where(Lead.business_id == first.business_id))
        if (lead is not None and lead.status in ("opted_out", "hot")) or reply_exists(db, first.business_id):
            continue
        due.append((first, db.get_one(Business, first.business_id)))
    return due


def draft(engine: Engine, company_id: int, now: datetime) -> dict[str, Any]:
    """Takipleri ve yeni ilk mesajları şablondan üretir (LLM yok). Kapıdan geçene kadar hiçbiri gönderilmez."""
    created_new = created_follow = 0
    with Session(engine) as db, db.begin():
        limit = outreach.daily_limit()
        # Sınır yoksa (OUTREACH_DAILY_LIMIT=0) bulunan her uygun işletme için taslak üretilir.
        room = (limit * PENDING_FACTOR if limit is not None else 10_000) - pending_count(db, company_id)
        for first, business in due_follow_ups(db, company_id, now):
            if room <= 0:
                break
            name = str(business.data.get("name") or "İşletme")
            subject, body = sales_rules.follow_up_message(name, first.subject)
            if add_draft(db, company_id, business, subject, body, first):
                created_follow += 1
                room -= 1
        factory_first = os.environ.get("FACTORY_B2B_SPRINT_ENABLED") == "1"
        candidates = sorted(
            (row for row in db.scalars(select(Business).where(Business.company_id == company_id).limit(2000))
             if outreach.valid_email(row.data.get("email"))),
            key=lambda row: (
                0 if factory_first and sales_rules.is_factory_category(str(row.data.get("category") or "")) else 1,
                -int(str(row.data.get("score") or 0)),
                row.id,
            ))
        for business in candidates:
            if room <= 0:
                break
            has_email_draft = db.scalar(select(OutreachDraft.id).where(
                OutreachDraft.business_id == business.id, OutreachDraft.channel == "email").limit(1)) is not None
            if has_email_draft or reply_exists(db, business.id):
                continue
            name = str(business.data.get("name") or "İşletme")
            subject, body = sales_rules.first_message(name, str(business.data.get("category") or ""))
            if add_draft(db, company_id, business, subject, body, None):
                created_new += 1
                room -= 1
    return {"new": created_new, "follow_up": created_follow}


# --- Atlas inceleme kapısı ---------------------------------------------------------------------

def check_draft(db: Session, row: OutreachDraft) -> str | None:
    """Reddetme nedeni (Türkçe) veya None. Tamamen deterministik kurallar."""
    term = sales_rules.forbidden_term(f"{row.subject}\n{row.body}")
    if term is not None:
        return f"yasak ifade: '{term}'"
    if OPT_OUT_LINE not in row.body:
        return "çıkış (opt-out) satırı yok"
    if outreach.signature()[:outreach.SIGNATURE_MAX] not in row.body and SENDER_PLACEHOLDER not in row.body:
        return "imza yok"
    if not row.subject.strip():
        return "konu boş"
    if outreach.valid_email(row.recipient) is None:
        return "alıcı geçersiz"
    lead = db.get(Lead, row.lead_id) if row.lead_id else None
    if lead is not None and lead.status == "opted_out":
        return "aday iletişimden çıkmış"
    if row.step > 1 and row.business_id is not None and reply_exists(db, row.business_id):
        return "yanıt geldiği için takip durduruldu"
    if row.business_id is not None and db.scalar(select(SalesReply.id).where(
            SalesReply.business_id == row.business_id, SalesReply.classification == "bounce").limit(1)) is not None:
        return "adres geri döndü (bounce)"
    duplicate = db.scalar(select(OutreachDraft.id).where(
        OutreachDraft.business_id == row.business_id, OutreachDraft.channel == "email", OutreachDraft.step == row.step,
        OutreachDraft.id < row.id, OutreachDraft.status.not_in(("rejected", "failed"))).limit(1))
    if duplicate is not None:
        return f"işletmeye {row.step}. adım mesajı zaten var"
    return None


def reviewable(row: OutreachDraft) -> bool:
    return row.channel == "email" and row.status == "awaiting_approval" and bool(
        row.created_by and (row.created_by == "pipeline" or row.created_by.startswith("employee")))


def review(engine: Engine, company_id: int, now: datetime) -> dict[str, int]:
    """Bekleyen çalışan/hat taslaklarını kurallardan geçirir: onay (approved_by='atlas') veya gerekçeli ret."""
    if not outreach.email_configured() or outreach.sender_identity() is None:
        return {"approved": 0, "rejected": 0, "held": 1}  # gönderen/kanal yokken karar verilmez, taslak bekler
    with Session(engine) as db:
        ids = list(db.scalars(select(OutreachDraft.id).where(
            OutreachDraft.company_id == company_id, OutreachDraft.status == "awaiting_approval",
            OutreachDraft.channel == "email").order_by(OutreachDraft.id)))
    approved = rejected = 0
    for draft_id in ids:
        with Session(engine) as db, db.begin():
            row = db.scalar(select(OutreachDraft).where(OutreachDraft.id == draft_id).with_for_update())
            if row is None or not reviewable(row):
                continue
            reason = check_draft(db, row)
            row.decided_at = now
            if reason is None:
                row.status, row.approved_by, row.consent_confirmed = "approved", "atlas", True
                row.decision_note = "Atlas kural denetimi geçti"
                approved += 1
            else:
                row.status, row.decision_note = "rejected", f"Atlas reddetti: {reason}"[:500]
                rejected += 1
    return {"approved": approved, "rejected": rejected, "held": 0}


# --- otomatik duraklatma -----------------------------------------------------------------------

def bad_ratio(db: Session, company_id: int, since: datetime | None = None) -> tuple[int, int]:
    """(sorunlu, örnek): son 20 otomatik gönderimden başarısız/belirsiz olanlar ve geri dönenler.
    `since` verilirse yalnız o andan sonra gönderilenler sayılır."""
    query = select(OutreachDraft.id, OutreachDraft.status).where(
        OutreachDraft.company_id == company_id, OutreachDraft.approved_by == "atlas",
        OutreachDraft.sending_at.is_not(None), OutreachDraft.status.in_(("sent", "failed", "unknown")))
    if since is not None:
        query = query.where(OutreachDraft.sending_at >= since)
    rows = db.execute(query.order_by(OutreachDraft.sending_at.desc()).limit(SAMPLE)).all()
    bounced = set(db.scalars(select(SalesReply.draft_id).where(
        SalesReply.draft_id.in_([row[0] for row in rows]), SalesReply.classification == "bounce")))
    bad = sum(1 for draft_id, status in rows if status != "sent" or draft_id in bounced)
    return bad, len(rows)


def check_auto_pause(engine: Engine, company_id: int) -> bool:
    """Oran %20'yi aşarsa hattı duraklatır ve patrona bildirir. Duraklatıldıysa True."""
    reason = None
    with Session(engine) as db, db.begin():
        state = get_state(db, company_id)
        # Patron hattı elle devam ettirdiğinde `updated_at` tazelenir; eski bounce örneği
        # aynı anda yeniden duraklatma yaratmasın diye yalnız o andan sonraki gönderimler sayılır.
        bad, total = bad_ratio(db, company_id, since=state.updated_at)
        if total >= MIN_SAMPLE and bad / total > MAX_BAD_RATIO and not state.auto_paused:
            reason = f"Son {total} gönderimin {bad} tanesi başarısız/geri döndü (sınır %{int(MAX_BAD_RATIO * 100)})."
            state.auto_paused, state.pause_reason = True, reason[:300]
    if reason is not None:
        notify_boss("Satış hattı otomatik duraklatıldı", f"{reason}\nPanelden kontrol edip devam ettirebilirsiniz: {panel_link()}")
    return reason is not None


# --- gönderici ---------------------------------------------------------------------------------

def send_block(db: Session, state: SalesPipelineState, company_id: int, now: datetime) -> str | None:
    if paused(state):
        return "paused"
    if operations_stopped(db, company_id):
        return "stopped"
    if not auto_send_on(state):
        return "auto_send_off"  # Atlas onaylı taslaklar 'approved' olarak bekler
    if not in_send_window(now):
        return "outside_window"
    if state.next_send_at is not None and state.next_send_at > now:
        return "spacing"
    limit = outreach.daily_limit()
    if limit is not None and outreach.sent_today(db, company_id) >= limit:
        return "daily_limit"
    return None


def send_next(engine: Engine, company_id: int, now: datetime) -> str:
    """Pencere ve sınır içinde onaylı (atlas) tek bir taslağı gönderir. Dönüş: sonuç kodu (gönderildiyse 'sent')."""
    with Session(engine) as db, db.begin():
        state = get_state(db, company_id)
        blocked = send_block(db, state, company_id, now)
        if blocked is not None:
            return blocked
        outreach.expire_stuck(db, company_id)
        row = db.scalar(select(OutreachDraft).where(
            OutreachDraft.company_id == company_id, OutreachDraft.channel == "email", OutreachDraft.status == "approved",
            OutreachDraft.approved_by == "atlas").order_by(OutreachDraft.id).limit(1).with_for_update(skip_locked=True))
        if row is None:
            return "empty"
        reason = check_draft(db, row)
        if reason is not None:
            row.status, row.decision_note = "rejected", f"Atlas reddetti: {reason}"[:500]
            return "rejected"
        try:
            outreach.reserve_send(db, row)
        except outreach.SendRefused as error:
            if error.code in ("opted_out", "bad_recipient"):
                row.status, row.decision_note = "rejected", f"Atlas: gönderim reddedildi ({error.code})"
            return error.code
        message = outreach.build_message(row)
        first = db.get(OutreachDraft, row.follow_up_of) if row.follow_up_of else None
        if first is not None and first.message_id:
            message["In-Reply-To"] = message["References"] = first.message_id
        state.next_send_at = now + timedelta(seconds=SPACING())
        draft_id = row.id
    status, code = outreach.deliver(message)  # SMTP: açık işlem ve kilit yok
    with Session(engine) as db, db.begin():
        state = get_state(db, company_id)
        final = db.scalar(select(OutreachDraft).where(OutreachDraft.id == draft_id).with_for_update())
        assert final is not None
        if final.status == "sending":
            if status == "failed" and code in RETRYABLE:  # kesin gitmedi: sıraya geri al, 30 dk sonra tekrar dene
                final.status, final.error_code = "approved", code
                state.next_send_at, state.last_error = now + RETRY_DELAY, code
                return "retry"
            final.status, final.error_code = status, code
            if status == "sent":
                final.sent_at, state.last_error = datetime.now(UTC), None
            else:
                state.last_error = code
    check_auto_pause(engine, company_id)
    return status
