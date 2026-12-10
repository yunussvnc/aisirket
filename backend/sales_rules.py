"""Satış hattının saf kuralları (veritabanı ve ağ yok): segment dönüşü, içerik süzgeci, yanıt sınıflandırma, metin şablonları.

Fiyat, indirim veya garanti vaadi yasaktır; süzgeç bunu kod ile zorlar (Atlas inceleme kapısı). Sınıflandırma önce
kurallarla yapılır; yanıta otomatik cevap verilmez.
"""

import re
from datetime import date

# Segmentler, butikai.online/ornekler altındaki sektör demolarıyla eşleşir; mesaj o demoya bağlanır.
SEGMENTS = ("Kafe", "Diş kliniği", "Güzellik salonu", "Restoran", "Pilates stüdyosu", "Kuaför",
            "Butik otel", "Veteriner kliniği", "Mimarlık ofisi")
# İlk 20 SaaS müşterisi için birincil ICP (KVKK m.6 sağlık verisi dışı, yüksek DM/randevu acısı).
PRIMARY_ICP_SEGMENTS = ("Güzellik salonu", "Kuaför", "Pilates stüdyosu")
SECONDARY_SEGMENTS = tuple(s for s in SEGMENTS if s not in PRIMARY_ICP_SEGMENTS)
DISTRICTS = ("Kadıköy", "Beşiktaş", "Şişli", "Üsküdar", "Ataşehir", "Maltepe", "Bakırköy", "Fatih", "Beyoğlu",
             "Sarıyer", "Kartal", "Pendik", "Esenyurt")  # 13 ilçe, 9 segmentle aralarında asal: 117 ayrı birleşim
SERVICES = ("Randevu otomasyonu, hasta/müşteri takibi, WhatsApp randevu asistanı ve web sitesi hizmetleri "
            "sunuyoruz.")


def lower_tr(text: str) -> str:
    return text.replace("İ", "i").replace("I", "ı").lower()


def workday_index(day: date) -> int:
    """Hafta içi günleri sürekli sayar (hafta sonu atlanır); segment ve ilçe bu sayıdan türetilir."""
    return (day.toordinal() - 1) // 7 * 5 + min(day.weekday(), 4)


def focus(day: date) -> tuple[str, str]:
    """(segment, ilçe): tarihe göre deterministik; her iş günü farklı segment, 117 iş gününde birleşim tekrarlanmaz."""
    index = workday_index(day)
    return SEGMENTS[index % len(SEGMENTS)], DISTRICTS[index % len(DISTRICTS)]


# Keşif konumları (il, ilçe). İstanbul ile diğer iller dönüşümlü: günün 4 aramasının ikisi İstanbul, ikisi
# Ankara/İzmir/Bursa olur. 25 konum, 9 segmentle aralarında asal: 225 ayrı birleşim.
LOCATIONS = (
    ("İstanbul", "Kadıköy"), ("Ankara", "Çankaya"), ("İstanbul", "Beşiktaş"), ("İzmir", "Konak"),
    ("İstanbul", "Şişli"), ("Bursa", "Nilüfer"), ("İstanbul", "Üsküdar"), ("Ankara", "Keçiören"),
    ("İstanbul", "Ataşehir"), ("İzmir", "Karşıyaka"), ("İstanbul", "Maltepe"), ("Bursa", "Osmangazi"),
    ("İstanbul", "Bakırköy"), ("Ankara", "Yenimahalle"), ("İstanbul", "Fatih"), ("İzmir", "Bornova"),
    ("İstanbul", "Beyoğlu"), ("Bursa", "Yıldırım"), ("İstanbul", "Sarıyer"), ("Ankara", "Etimesgut"),
    ("İstanbul", "Kartal"), ("İzmir", "Buca"), ("İstanbul", "Pendik"), ("Bursa", "Mudanya"),
    ("İstanbul", "Esenyurt"),
)


def daily_slices(day: date, count: int) -> list[tuple[str, str, str]]:
    """Takvim günü başına `count` ayrı (segment, il, ilçe).

    Her 4 dilimlik sürekli pencerede 3 birincil ICP (Güzellik salonu, Kuaför, Pilates stüdyosu) ve
    1 ikincil sektör döndürür. Böylece count=4 iken günlük keşfin %75'i ana ICP'ye gider;
    count != 4 durumunda da ikincil sektörler ve tüm 25 ilçe eksiksiz taranır.
    """
    if count < 1:
        return []
    ordinal = day.toordinal()
    start = ordinal * count
    loc_shift = ordinal if count % 5 == 0 else 0
    slices: list[tuple[str, str, str]] = []
    for offset in range(count):
        slot = start + offset
        cycle_pos = slot % 4
        if cycle_pos < len(PRIMARY_ICP_SEGMENTS):
            segment = PRIMARY_ICP_SEGMENTS[cycle_pos]
        else:
            segment = SECONDARY_SEGMENTS[(slot // 4) % len(SECONDARY_SEGMENTS)]
        city, district = LOCATIONS[(slot + loc_shift) % len(LOCATIONS)]
        slices.append((segment, city, district))
    return slices


# Fabrika B2B 14 günlük sprint keşif dilimleri (3/4 Denizli & Bursa havlu/tekstil, 1/4 Gaziantep fıstık kontrol grubu).
FACTORY_TEXTILE_SLICES: tuple[tuple[str, str, str], ...] = (
    ("Havlu üreticisi", "Denizli", "Merkezefendi"),
    ("Bornoz imalatı", "Denizli", "Pamukkale"),
    ("Otel tekstili toptan", "Denizli", "Denizli OSB"),
    ("Ev tekstili fabrikası", "Denizli", "Honaz"),
    ("Havlu fabrikası", "Denizli", "Pamukkale"),
    ("Otel havlusu üreticisi", "Denizli", "Merkezefendi"),
    ("Havlu üreticisi", "Bursa", "Nilüfer"),
    ("Otel tekstili toptan", "Bursa", "Osmangazi"),
    ("Bornoz toptan imalat", "Denizli", "Denizli OSB"),
    ("Ev tekstili ihracat", "Bursa", "Yıldırım"),
    ("Peştemal ve havlu üreticisi", "Denizli", "Babadağ"),
    ("Spa ve otel tekstili", "Denizli", "Merkezefendi"),
)
FACTORY_PISTACHIO_SLICES: tuple[tuple[str, str, str], ...] = (
    ("Antep fıstığı toptan", "Gaziantep", "Şehitkamil"),
    ("Kuruyemiş fabrikası", "Gaziantep", "Şahinbey"),
    ("Fıstık işleme tesisi", "Gaziantep", "Nizip"),
    ("Toptan kuruyemiş", "Gaziantep", "GATEM"),
)


def factory_slices(day: date, count: int) -> list[tuple[str, str, str]]:
    """Fabrika B2B sprinti için günde `count` ayrı (segment, il, ilçe): 3/4 Denizli-Bursa tekstil, 1/4 Gaziantep fıstık."""
    if count < 1:
        return []
    start = day.toordinal() * count
    result: list[tuple[str, str, str]] = []
    for offset in range(count):
        slot = start + offset
        if slot % 4 < 3:
            textile_idx = (slot - slot // 4) % len(FACTORY_TEXTILE_SLICES)
            result.append(FACTORY_TEXTILE_SLICES[textile_idx])
        else:
            pistachio_idx = (slot // 4) % len(FACTORY_PISTACHIO_SLICES)
            result.append(FACTORY_PISTACHIO_SLICES[pistachio_idx])
    return result


def focus_text(day: date) -> str:
    segment, district = focus(day)
    return f"Bugünün odağı: İstanbul / {district} ilçesinde '{segment}' işletmeleri."


# --- içerik süzgeci ----------------------------------------------------------------------------

FORBIDDEN = re.compile(r"₺|%|\btl\b|\blira\b|fiyat|ücret|indirim|garanti|kampanya|bedava|yüzde")


def forbidden_term(text: str) -> str | None:
    """Gövdede fiyat/indirim/garanti/kampanya/ücretsiz/TL/₺/yüzde vaadi varsa ilk eşleşen terimi döner."""
    found = FORBIDDEN.search(lower_tr(text))
    return found.group(0) if found else None


# --- yanıt sınıflandırma -----------------------------------------------------------------------

BOUNCE_SENDER = re.compile(r"mailer-daemon|postmaster|mail delivery subsystem")
BOUNCE_SUBJECT = re.compile(r"delivery status notification|undeliverable|mail delivery failed|returned mail|"
                            r"teslim edilemedi|delivery failure|failure notice")
AUTO_REPLY = re.compile(r"otomatik yanıt|otomatik cevap|out of office|auto-?reply|automatic reply|ofis dışında|"
                        r"ofiste değil|yıllık izin")
OPT_OUT = re.compile(r"istemiyorum|istemiyoruz|ilgilenmiyor|ilgimiz yok|ilgim yok|listeden çıkar|çıkarın|çıkar bizi|"
                     r"rahatsız etmeyin|rahatsız etme|yazmayın|mail atmayın|e-?posta atmayın|aramayın|ihtiyacımız yok|"
                     r"ihtiyacım yok|gerek yok|uygun değil|unsubscribe|remove me|\bstop\b|abonelikten")
INTERESTED = re.compile(r"ilgileniyor|ilgimi çekti|ilgi çekici|görüşelim|görüşebiliriz|görüşmek isteriz|görüşmek isterim|"
                        r"arayın|arayabilirsiniz|bilgi almak|bilgi verir|detay|teklif|toplantı|demo|sunum|"
                        r"merak ettim|\bevet\b|\bolur\b|uygunuz|müsaitiz")
QUESTION = re.compile(r"\?|nasıl|nedir|\bkaç\b|ne kadar|var mı|\bmı\b|\bmi\b|\bmu\b|\bmü\b")
QUOTE_BREAK = re.compile(r"^(on .+ wrote:|.+ tarihinde .+ yazdı|.+ yazdı:|-{2,}\s*(original message|orijinal mesaj)|"
                         r"from:|gönderen:|_{5,})")


def reply_text(body: str) -> str:
    """Yanıtın yalnız yeni yazılan kısmı: alıntı satırları, 'yazdı:' sonrası ve çıkış satırımız atılır."""
    kept: list[str] = []
    for line in body.splitlines():
        stripped = line.strip()
        if stripped.startswith(">"):
            continue
        if QUOTE_BREAK.match(lower_tr(stripped)) or "Bu mesajı almak istemiyorsanız" in stripped:
            break
        kept.append(stripped)
    return " ".join(part for part in kept if part)


def classify_reply(subject: str, body: str, sender: str, auto_submitted: bool = False) -> str:
    """bounce | auto_reply | opt_out | interested | question | other. Sıra önemlidir: olumsuz ifade olumludan önce."""
    sender_l, subject_l = lower_tr(sender), lower_tr(subject)
    if BOUNCE_SENDER.search(sender_l) or BOUNCE_SUBJECT.search(subject_l):
        return "bounce"
    text = lower_tr(reply_text(body))
    if auto_submitted or AUTO_REPLY.search(subject_l) or AUTO_REPLY.search(text[:300]):
        return "auto_reply"
    if OPT_OUT.search(text):
        return "opt_out"
    if INTERESTED.search(text):
        return "interested"
    if QUESTION.search(text):
        return "question"
    return "other"


# --- metin şablonları (LLM yok; deterministik) -------------------------------------------------

PITCH = (
    (("havlu", "bornoz", "peştemal", "ev tekstili", "otel tekstili", "tekstil"),
     "Havlu ve ev tekstili üreticilerine saat farkıyla gece WhatsApp'tan gelen İngilizce, Arapça ve Türkçe "
     "toptan ve numune taleplerini karşılayan, gramaj, ebat ve adet bilgilerini toplayıp sabah 08:30'da tek "
     "kişinin onayına hazır Proforma taslağı sunan sistem kuruyoruz."),
    (("fıstık", "fıstığ", "kuruyemiş", "baklava imalat", "baklava fabrik", "kayısı", "fındık", "fındığ"),
     "Fıstık ve kuruyemiş toptancılarına mesai dışında WhatsApp'tan gelen çuval, koli ve numune taleplerini "
     "toplayıp sabah tek tıkla yetkili onayına sunan sistem kuruyoruz; patronun tek sesli mesajıyla ürün "
     "listesi anında güncellenir."),
    (("diş",), "Diş hekimliği muayenehaneleri için randevu hatırlatma ve hasta takibini otomatikleştiriyoruz; "
               "boş kalan randevular ve unutulan kontroller azalıyor."),
    (("veteriner", "pet"), "Veteriner klinikleri için randevu ve aşı hatırlatmalarını otomatikleştiriyoruz; "
                           "hasta sahipleriyle iletişim daha az emek istiyor."),
    (("kafe", "cafe", "kahve", "restoran"), "Kafeler için WhatsApp üzerinden rezervasyon alan bir asistan ve "
                                            "düzenli müşterilere hatırlatma akışı kuruyoruz."),
    (("toptan",), "Toptancılar için sipariş ve müşteri takibini WhatsApp üzerinden düzenleyen bir asistan "
                  "kuruyoruz; tekrar eden siparişler daha az telefon trafiğiyle ilerliyor."),
    (("güzellik", "kuaför", "berber", "estetik", "spa"), "Güzellik salonları için WhatsApp randevu asistanı ve "
                                                          "müşteri hatırlatma akışı kuruyoruz; iptal ve boş "
                                                          "saatler azalıyor."),
    (("klinik", "poliklinik", "doktor", "sağlık"), "Klinikler için randevu otomasyonu ve hasta takibi kuruyoruz; "
                                                   "hatırlatmalar otomatik gidiyor."),
)
GENERIC = "İşletmenizin randevu ve müşteri takibini WhatsApp üzerinden otomatikleştiriyoruz."


def pitch_for(category: str) -> str:
    lowered = lower_tr(category)
    for keys, text in PITCH:
        if any(key in lowered for key in keys):
            return text
    return GENERIC


FACTORY_KEYS = (
    "havlu", "bornoz", "peştemal", "ev tekstili", "otel tekstili", "tekstil",
    "fıstık", "fıstığ", "kuruyemiş", "baklava imalat", "baklava fabrik", "kayısı", "fındık", "fındığ",
)
APPOINTMENT_KEYS = ("güzellik", "kuaför", "pilates", "reformer", "diş", "veteriner", "klinik", "doktor", "spa")


def is_factory_category(category: str) -> bool:
    lowered = lower_tr(category)
    return any(key in lowered for key in FACTORY_KEYS)


def demo_link_for(category: str) -> str:
    lowered = lower_tr(category)
    if any(key in lowered for key in FACTORY_KEYS):
        return "https://butikai.online/hizmetler/fabrika-b2b"
    if any(key in lowered for key in APPOINTMENT_KEYS):
        return "https://butikai.online/hizmetler/randevu"
    return "https://butikai.online/ornekler"


def first_message(name: str, category: str) -> tuple[str, str]:
    demo_url = demo_link_for(category)
    if is_factory_category(category):
        subject = f"{name} için 7/24 WhatsApp toptan satış ve sabah onay asistanı"
        body = (f"Merhaba {name} ekibi,\n\n{pitch_for(category)}\n\n"
                f"Çalışan canlı demoyu kayıt olmadan buradan inceleyebilirsiniz:\n{demo_url}\n\n"
                "Mevcut Excel ürün listenizle 48 saatte kendi hattınızda test edebileceğiniz kısa bir pilot "
                "görüşmesi yapmak isterim. Uygun olduğunuzda yanıtlamanız yeterli.\n\nİyi çalışmalar dilerim.")
        return subject[:200], body
    subject = f"{name} için randevu ve müşteri takibi"
    body = (f"Merhaba {name} ekibi,\n\n{pitch_for(category)}\n\n{SERVICES}\n\n"
            f"Çalışan canlı demoyu buradan inceleyebilirsiniz:\n{demo_url}\n\n"
            "İsterseniz işletmenize nasıl uyarlanabileceğini kısa bir görüşmede anlatmak isterim. "
            "Uygun olduğunuzda yanıtlamanız yeterli.\n\nİyi çalışmalar dilerim.")
    return subject[:200], body


def follow_up_message(name: str, first_subject: str) -> tuple[str, str]:
    subject = ("Re: " + first_subject)[:200]
    body = (f"Merhaba {name} ekibi,\n\nGeçen günlerde ilettiğim mesajı hatırlatmak istedim. "
            "Randevu otomasyonu, WhatsApp asistanı veya web sitesi konusunda ihtiyacınız varsa kısa bir "
            "görüşmeyle anlatabilirim. İlgilenmiyorsanız yanıtlamanız yeterli, tekrar yazmayacağım.\n\n"
            "İyi çalışmalar dilerim.")
    return subject, body
