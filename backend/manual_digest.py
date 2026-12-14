"""Patrona günlük WhatsApp taslak paketi; müşteriye ağ isteği veya otomatik gönderim yapmaz."""

import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit

from sqlalchemy import Engine, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from backend import outreach, pipeline, sales_rules
from backend.models import Business, Lead, OutreachDraft, SalesPipelineRun
from backend.workflow import lock_operations

STAGE = "manual_whatsapp"
CREATOR = "manual_digest"
LIMIT = 10


def enabled_for(company_id: int) -> bool:
    return (os.getenv("MANUAL_WHATSAPP_DIGEST_ENABLED") == "1"
            and os.getenv("MANUAL_WHATSAPP_DIGEST_COMPANY_ID") == str(company_id))


def source_url(value: object) -> str:
    if not isinstance(value, str) or any(char.isspace() for char in value):
        return "Kaynak bağlantısı kayıtta yok"
    try:
        parts = urlsplit(value)
        if parts.scheme in ("http", "https") and parts.hostname and not parts.username and not parts.password:
            return value[:2000]
    except ValueError:
        pass
    return "Kaynak bağlantısı kayıtta yok"


EXAMPLES = "https://butikai.online/ornekler"
SERVICES = "https://butikai.online/hizmetler"
OPT_OUT = "İlgilenmiyorsanız belirtmeniz yeterli; tekrar yazmayacağım."
# Web sitesi olmayan işletmeye örnek sitenin yanında gösterilen hizmet demosu (butikai.online/hizmetler/<slug>).
SERVICE_LINES = {
    "randevu": "Randevu akışının nasıl işlediğini de buradan deneyebilirsiniz",
    "whatsapp-temsilci": "Müşteri sorularını yanıtlayan WhatsApp asistanını da buradan deneyebilirsiniz",
    "ai-ajanlar": "Gelen proje talebini teklif taslağına çeviren asistanı da buradan deneyebilirsiniz",
    "fabrika-b2b": "7/24 WhatsApp toptan teklif ve sabah tek tık onay akışını buradan deneyebilirsiniz",
}


@dataclass(frozen=True)
class Pitch:
    keys: tuple[str, ...]
    label: str
    demo: str | None  # /ornekler altındaki sektör demosu; yoksa galeri
    value: str
    service: str = "whatsapp-temsilci"  # SERVICE_LINES anahtarı


# Sıra önemlidir: ilk eşleşen kazanır ("diş kliniği" genel "klinik"ten önce gelir).
PITCHES = (
    Pitch(("havlu", "bornoz", "peştemal", "ev tekstili", "otel tekstili", "tekstil"),
          "havlu ve ev tekstili üreticileri", None,
          "Havlu ve ev tekstili üreticilerine saat farkıyla gece WhatsApp'tan gelen İngilizce, Arapça ve Türkçe "
          "toptan ve numune taleplerini karşılayan, gramaj, ebat ve adet bilgilerini toplayıp sabah tek tıkla "
          "Proforma onayına sunan asistan kuruyoruz.", "fabrika-b2b"),
    Pitch(("fıstık", "fıstığ", "kuruyemiş", "baklava imalat", "baklava fabrik", "kayısı", "fındık", "fındığ"),
          "fıstık ve kuruyemiş toptancıları", None,
          "Fıstık ve kuruyemiş toptancılarına mesai dışında WhatsApp'tan gelen çuval, koli ve numune taleplerini "
          "toplayıp sabah tek tıkla yetkili onayına sunan asistan kuruyoruz; patronun tek sesli mesajıyla ürün "
          "listesi anında güncellenir.", "fabrika-b2b"),
    Pitch(("diş", "dental", "ağız"), "diş klinikleri", "sektor-dis-klinigi",
          "Diş kliniklerine tedavileri, hekim kadrosunu ve randevu talebini tek sayfada toplayan siteler "
          "hazırlıyoruz; hastalar telefonda beklemeden randevu taleplerini doğrudan size iletir.", "randevu"),
    Pitch(("kafe", "cafe", "kahve", "coffee", "pastane"), "kafeler", "sektor-kafe",
          "Kafelere menüyü, çalışma saatlerini ve konumu tek dokunuşla açan siteler hazırlıyoruz; menü, "
          "rezervasyon ve sipariş talepleri doğrudan WhatsApp'ınıza düşer."),
    Pitch(("restoran", "restaurant", "lokanta", "meyhane", "kebap", "ocakbaşı"), "restoranlar", "sektor-restoran",
          "Restoranlara menüyü, rezervasyon talebini ve yol tarifini tek sayfada toplayan siteler hazırlıyoruz; "
          "misafiriniz aramadan masasını ayırtmak için size yazar."),
    Pitch(("otel", "hotel", "pansiyon", "konuk evi"), "butik oteller", "sektor-butik-otel",
          "Butik otellere odaları büyük fotoğraflarla anlatan siteler hazırlıyoruz; misafir aracı sitelere "
          "gitmeden doğrudan sizinle iletişime geçer."),
    Pitch(("pilates", "yoga", "fitness", "spor", "reformer"), "pilates ve hareket stüdyoları",
          "sektor-pilates", "Pilates ve reformer stüdyolarına IG DM ve WhatsApp'tan deneme dersi ve seans randevusu "
          "alan, otomatik hatırlatma gönderen asistan ve mobil vitrin kuruyoruz; yeni üyeler saniyeler içinde kayıt "
          "oluşturur.", "randevu"),
    Pitch(("güzellik", "kuaför", "berber", "salon", "estetik", "cilt", "tırnak", "nail", "lazer", "spa", "makyaj"),
          "güzellik salonları ve kuaförler", "sektor-kuafor-guzellik",
          "Güzellik salonları ve kuaförlere IG DM ve WhatsApp'tan 7/24 randevu talebi alan, otomatik hatırlatma ve "
          "Google yorum daveti gönderen asistan ile mobil vitrin kuruyoruz; kaçan DM'ler ve gelmeyen randevular "
          "azalır.", "randevu"),
    Pitch(("mimar", "iç mimar", "tasarım", "dekorasyon", "architect"), "mimarlık ofisleri", "sektor-mimarlik",
          "Mimarlık ofislerine projeleri büyük, etkileyici görsellerle sergileyen siteler hazırlıyoruz; yeni "
          "müşteri işinizin kalitesini ilk bakışta görür.", "ai-ajanlar"),
    Pitch(("veteriner", "pet", "vet"), "veteriner klinikleri", "sektor-veteriner",
          "Veteriner kliniklerine hizmetleri, acil iletişim bilgisini ve randevu talebini tek sayfada toplayan "
          "siteler hazırlıyoruz; hayvan sahipleri randevu taleplerini telefonda beklemeden iletir.", "randevu"),
    # Diş, veteriner ve estetikten sonra gelir: kalan klinik/doktor kayıtları için.
    Pitch(("klinik", "doktor", "doctor", "hekim", "muayene", "sağlık", "tıp merkezi", "fizik tedavi"),
          "klinikler", "sektor-klinik",
          "Kliniklere hizmetlerini ve randevu talebini tek sayfada toplayan siteler hazırlıyoruz; hastalar "
          "telefonda beklemeden taleplerini doğrudan size iletir, hatırlatmalar otomatik gider.", "randevu"),
)
DEFAULT_PITCH = Pitch((), "farklı sektörlerden işletmeler", None,
                      "İşletmelere kendi kimliklerini taşıyan, telefonda hızlı açılan siteler hazırlıyoruz; "
                      "müşteri talepleri doğrudan WhatsApp'ınıza gelir.")


def pitch_for(category: str) -> Pitch:
    folded = sales_rules.lower_tr(category)
    return next((pitch for pitch in PITCHES if any(key in folded for key in pitch.keys)), DEFAULT_PITCH)


def hook_for(business: Business) -> str:
    """Yalnız kayıttaki gerçek Google verisinden kişisel bir açılış; hiçbir bilgi uydurulmaz."""
    data = business.data
    rating, reviews = data.get("rating"), data.get("reviews_count")
    district = outreach.clean_line(str(data.get("district") or ""), 60)
    if (isinstance(rating, (int, float)) and not isinstance(rating, bool) and isinstance(reviews, int)
            and not isinstance(reviews, bool) and rating >= 4.5 and reviews >= 20):
        shown = f"{rating:.1f}".replace(".", ",")
        opening = f"Google'da {reviews} yorumla {shown} puanınızı gördüm; müşterileriniz sizden çok memnun."
    elif district:
        opening = f"{district} bölgesinde işletmenizi Google'da gördüm."
    else:
        opening = "İşletmenizi Google'da gördüm."
    if website_missing(business):
        opening += " Bir web siteniz görünmüyor; sizi arayan biri bilgiye ulaşmakta zorlanıyor olabilir."
    return opening


def website_missing(business: Business) -> bool:
    """Google kaydında site alanı boşsa bu bir eksik bilgisidir; başka kaynakta boş alan "site yok" demek değildir."""
    return business.source == "serpapi" and not business.data.get("website")


def short_name(name: str) -> str:
    """Google adındaki ' | ' / ' - ' ekleri ve parantezli açıklama selamlamada atılır; boş kalırsa ad olduğu gibi."""
    short = re.split(r"\s[|\-–]\s", name, maxsplit=1)[0]
    short = re.sub(r"\s*\([^)]*\)\s*$", "", short).strip()
    return short or name.strip()


def message_for(business: Business) -> str:
    name = short_name(outreach.clean_line(str(business.data.get("name") or "İşletme"), 150))
    pitch = pitch_for(str(business.data.get("category") or ""))
    if pitch.service == "fabrika-b2b":
        links = f"{SERVICE_LINES[pitch.service]}: {SERVICES}/{pitch.service}\n"
        closing = (
            f"İsterseniz {name} ürün listenizle 60 saniyelik bir ön izleme hazırlayıp buradan "
            "gönderebilirim; beğenmezseniz hiçbir yükümlülüğünüz olmaz."
        )
    else:
        link = f"{EXAMPLES}/{pitch.demo}" if pitch.demo else EXAMPLES
        what = "örnek siteye" if pitch.demo else "örneklere"
        links = f"{pitch.label[0].upper()}{pitch.label[1:]} için hazırladığımız {what} bakabilirsiniz: {link}\n"
        if website_missing(business):
            links += f"{SERVICE_LINES[pitch.service]}: {SERVICES}/{pitch.service}\n"
        closing = (
            f"İsterseniz {name} için de kendi fotoğraf ve bilgilerinizle bir ön izleme hazırlayıp buradan "
            "gönderebilirim; beğenmezseniz hiçbir yükümlülüğünüz olmaz."
        )
    return (f"Merhaba {name} ekibi,\n\n"
            f"{hook_for(business)}\n\n"
            f"Ben ButikAI'den yazıyorum. {pitch.value}\n\n"
            f"{links}\n"
            f"{closing}\n\n"
            f"ButikAI · butikai.online\n{OPT_OUT}")


def maps_url(business: Business) -> str | None:
    """Google Haritalar kaydı; yalnız SerpAPI'den gelen place_id için."""
    place = business.external_id or ""
    if business.source == "serpapi" and place.startswith("ChI") and place.replace("_", "").replace("-", "").isalnum():
        return f"https://www.google.com/maps/place/?q=place_id:{place}"
    return None


def phone_line(business: Business, contact: tuple[str, str]) -> str:
    """Numara işletmenin sitesinden geldiyse Google kaydındaki numarayla yan yana yazılır; patron göndermeden karşılaştırır."""
    if contact[1] == "kayıt":
        return f"Telefon: {contact[0]} (Google kaydı)"
    google = outreach.clean_line(str(business.data.get("phone") or "yok"), 40)
    return (f"Telefon: {contact[0]} (işletmenin sitesinden; Google kaydındaki numara: {google}) "
            "— KONTROL ET: göndermeden önce numaranın bu işletmeye ait olduğunu doğrula.")


PRIMARY_ICP_DEMOS = frozenset({"sektor-kuafor-guzellik", "sektor-pilates"})


def prepare(db: Session, company_id: int) -> tuple[str, list[int]]:
    """Kayıtlı gerçek mobil numaralardan en çok 10 yeni taslak. Telefonun WhatsApp üyeliği doğrulanmış sayılmaz."""
    raw_candidates = list(db.scalars(select(Business).where(
        Business.company_id == company_id, Business.source != "mock").order_by(Business.id).limit(2000)))
    factory_first = os.getenv("FACTORY_B2B_SPRINT_ENABLED") == "1"

    def _priority(business: Business) -> tuple[int, int]:
        pitch = pitch_for(str(business.data.get("category") or ""))
        if factory_first and pitch.service == "fabrika-b2b":
            return (0, business.id)
        if pitch.demo in PRIMARY_ICP_DEMOS:
            return (1, business.id)
        return (2, business.id)

    candidates = sorted(raw_candidates, key=_priority)
    lines = ["BUTIKAI — ELLE GÖNDERİLECEK WHATSAPP TASLAKLARI",
             "Müşterilere otomatik mesaj gönderilmedi. Göndermeden önce alıcıyı ve iletişime uygunluğunu kontrol et.",
             "Numaralar işletme kayıtlarından gelir; WhatsApp hesabı olduğu doğrulanmış değildir."]
    ids: list[int] = []
    seen_phones: set[str] = set()
    for business in candidates:
        # Kanal değiştirmek daha önce iletişim kurulan veya ret vermiş adaya yeniden yazma gerekçesi değildir.
        if pipeline.reply_exists(db, business.id):
            continue
        if db.scalar(select(OutreachDraft.id).where(
            OutreachDraft.company_id == company_id, OutreachDraft.business_id == business.id,
            ((OutreachDraft.channel == "whatsapp") | OutreachDraft.status.in_(
                ("sending", "sent", "sent_manual", "unknown")))).limit(1)) is not None:
            continue
        contact = outreach.resolve_contact(db, business, "whatsapp")
        if contact is None or contact[0] in seen_phones:
            continue
        if db.scalar(select(OutreachDraft.id).where(
            OutreachDraft.company_id == company_id, OutreachDraft.channel == "whatsapp",
            OutreachDraft.recipient == contact[0]).limit(1)) is not None:
            continue
        body = message_for(business)
        if sales_rules.forbidden_term(body):
            continue
        code, draft = outreach.create_draft(db, company_id, CREATOR, business.id, None, "whatsapp", None, body)
        if code is not None or draft is None:
            continue
        # Bu paketin kendi marka imzası vardır; eski e-posta göndereni imzası eklenmez.
        draft.body = body
        draft.source = "PIPELINE"
        ids.append(draft.id)
        seen_phones.add(contact[0])
        name = outreach.clean_line(str(business.data.get("name") or "İşletme"), 150)
        location = outreach.clean_line(" / ".join(str(business.data.get(k) or "")
                                                  for k in ("city", "district", "category")), 250)
        lines.extend(["", f"--- {len(ids)}. {name} | Taslak #{draft.id} ---", location,
                      phone_line(business, contact),
                      f"Google Haritalar: {maps_url(business) or 'Harita bağlantısı kayıtta yok'}",
                      f"Kaynak: {source_url(business.data.get('source_url'))}",
                      "KOPYALANACAK MESAJ:", body, "",
                      f"WhatsApp'ta aç (göndermek için senin dokunman gerekir): {outreach.whatsapp_url(contact[0], body)}"])
        if len(ids) >= LIMIT:
            break
    if not ids:
        lines.append("\nBugün pakete eklenecek yeni ve uygun mobil numaralı aday bulunamadı.")
    lines.extend(["", "Sistem, telefonundan yaptığın gönderimleri otomatik göremez.",
                  "Aynı aday sonraki günlük pakete tekrar eklenmez.", f"Panel: {pipeline.panel_link()}"])
    return "\n".join(lines), ids


# Sıcak listenin 3 dokunuşu: ilk mesaj zaten gönderilmiş (sent / sent_manual) adaylara
# 3. ve 7. günde bir hatırlatma. Opt-out veya yanıt veren adaya yazılmaz; hiçbir şey otomatik gönderilmez.
FOLLOW_UP_DAYS = {2: 3, 3: 7}
FOLLOW_UP_LIMIT = 10


def _age_days(value: datetime | None, now: datetime) -> int:
    if value is None:
        return 0
    created = value.replace(tzinfo=UTC) if value.tzinfo is None else value
    return max(0, int((now - created).total_seconds() // 86400))


def follow_up_body(business: Business, step: int) -> str:
    """Yalnız kayıttaki sektör/demo bilgisinden, fiyat vaadi içermeyen kısa hatırlatma."""
    name = short_name(outreach.clean_line(str(business.data.get("name") or "İşletme"), 150))
    pitch = pitch_for(str(business.data.get("category") or ""))
    demo = f"{EXAMPLES}/{pitch.demo}" if pitch.demo else EXAMPLES
    if step == 2:
        return (
            f"Merhaba {name} ekibi,\n\n"
            f"Birkaç gün önce {pitch.label} için hazırladığımız örnek sayfayı göndermiştik. "
            f"İsterseniz tekrar bakabilirsiniz: {demo}\n\n"
            "İşletmenizin kendi fotoğraflarıyla benzer bir ön izleme hazırlayabiliriz. "
            f"{OPT_OUT}"
        )
    return (
        f"Merhaba {name} ekibi,\n\n"
        "Son mesajım: Müşterileriniz WhatsApp'tan yazdığında soruların yanıtsız kalmaması için "
        "küçük bir yanıt akışı kuruyoruz. Uygunsa 10 dakika konuşalım.\n\n"
        f"Örnek hizmet akışı: {SERVICES}/{pitch.service}\n\n"
        f"{OPT_OUT}"
    )


def prepare_follow_ups(
    db: Session, company_id: int, now: datetime, limit: int = FOLLOW_UP_LIMIT,
) -> tuple[str, list[int]]:
    """Gönderilmiş ilk mesajlara 3./7. günde tek tek hatırlatma taslağı açar."""
    lines = ["", "--- TAKİP TASLAKLARI (3 dokunuşun 2. ve 3. adımı) ---",
             "Müşteriye otomatik mesaj gönderilmez; göndermeden önce alıcıyı ve uygunluğu kontrol et."]
    ids: list[int] = []
    originals = list(db.scalars(select(OutreachDraft).where(
        OutreachDraft.company_id == company_id,
        OutreachDraft.channel == "whatsapp",
        OutreachDraft.status.in_(("sent", "sent_manual")),
        OutreachDraft.step == 1,
        OutreachDraft.recipient.is_not(None),
    ).order_by(OutreachDraft.id)))
    for original in originals:
        for step in (2, 3):
            if len(ids) >= limit:
                break
            if _age_days(original.created_at, now) < FOLLOW_UP_DAYS[step]:
                continue
            exists = db.scalar(select(OutreachDraft.id).where(
                OutreachDraft.company_id == company_id,
                OutreachDraft.follow_up_of == original.id,
                OutreachDraft.step == step,
            ).limit(1))
            if exists is not None:
                continue
            business = db.get(Business, original.business_id) if original.business_id else None
            if business is None or pipeline.reply_exists(db, business.id):
                continue
            lead = db.scalar(select(Lead).where(Lead.business_id == business.id))
            if lead is not None and lead.status == "opted_out":
                continue
            body = follow_up_body(business, step)
            if sales_rules.forbidden_term(body):
                continue
            # Doğrudan ekleme: 2. dokunuş açık taslak olduğu için genel create_draft
            # 3. dokunuşu "mükerrer" sayardı. Tekillik burada step + follow_up_of ile sağlanır.
            contact = outreach.resolve_contact(db, business, "whatsapp")
            if contact is None:
                continue
            draft = OutreachDraft(
                company_id=company_id,
                business_id=business.id,
                lead_id=lead.id if lead is not None else None,
                channel="whatsapp",
                subject="",
                body=outreach.compose_body(body),
                source="PIPELINE",
                opt_out_line=outreach.OPT_OUT_LINE,
                status="awaiting_approval",
                consent_confirmed=False,
                recipient=contact[0],
                recipient_source=contact[1],
                created_by=CREATOR,
                step=step,
                follow_up_of=original.id,
            )
            db.add(draft)
            db.flush()
            ids.append(draft.id)
            name = outreach.clean_line(str(business.data.get("name") or "İşletme"), 150)
            lines.extend([
                "", f"--- TAKİP {len(ids)}. {name} | Taslak #{draft.id} | {step}. dokunuş ---",
                "KOPYALANACAK MESAJ:", body, "",
                f"WhatsApp'ta aç: {outreach.whatsapp_url(str(original.recipient), body)}",
            ])
    if not ids:
        lines.append("\nBugün eklenecek uygun takip taslağı yok (3./7. gün koşulu veya opt-out).")
    return "\n".join(lines), ids


def run_digest(engine: Engine, company_id: int, now: datetime) -> dict[str, Any] | None:
    """Şirket/gün başına tek SMTP denemesi. Belirsiz durumda yeniden göndermez; sır veya müşteri gövdesi loglanmaz."""
    if not enabled_for(company_id) or not pipeline.enabled():
        return None
    if not outreach.email_configured() or outreach.valid_email(pipeline.boss_address()) is None:
        return None
    day = pipeline.local(now).date()
    with Session(engine) as db, db.begin():
        lock_operations(db)
        state = pipeline.get_state(db, company_id)
        if pipeline.operations_stopped(db, company_id) or pipeline.paused(state):
            return None
        run_id = db.execute(pg_insert(SalesPipelineRun).values(
            company_id=company_id, stage=STAGE, day=day, status="running", updated_at=now,
            result={"delivery": "preparing"}).on_conflict_do_nothing(
                index_elements=["company_id", "stage", "day"]).returning(SalesPipelineRun.id)).scalar()
        if run_id is None:
            return None
        body, ids = prepare(db, company_id)
        follow_body, follow_ids = prepare_follow_ups(db, company_id, now)
        if follow_ids:
            body = f"{body}\n\n{follow_body}"
            ids = [*ids, *follow_ids]
        result: dict[str, Any] = {"draft_ids": ids, "count": len(ids), "emailed": False,
                                  "delivery": "sending"}
        db.execute(update(SalesPipelineRun).where(SalesPipelineRun.id == run_id).values(result=result))
    # 'sending' kaydı SMTP'den önce kalıcıdır. Worker çökmesi aynı gün otomatik tekrar başlatmaz.
    emailed = pipeline.notify_boss(f"ButikAI WhatsApp mesaj taslakları — {day.isoformat()}", body)
    result.update(emailed=emailed, delivery="smtp_accepted" if emailed else "unknown")
    with Session(engine) as db, db.begin():
        db.execute(update(SalesPipelineRun).where(SalesPipelineRun.id == run_id).values(
            status="done" if emailed else "unknown", result=result, updated_at=now))
    return result
