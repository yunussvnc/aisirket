"""Otonom Instagram içerik üretici ve haftalık zamanlayıcı (SOCIAL-AUTO-01 + UGC-01).

`SOCIAL_AUTO_SCHEDULE_ENABLED=1` etkinse, `can_publish` kurallarını (acil durdurma,
`INSTAGRAM_PUBLISH_ENABLED=1`, `social_settings.publishing`) ve 250 MB medya kotasını
koruyarak haftada 3 kez (Pazartesi 12:30, Çarşamba 18:30, Cuma 13:00 — Europe/Istanbul)
sıcak editoryal 1080×1350 JPEG kart üretir ve `social_posts` tablosuna onaylı planlı
gönderi olarak yazar. `SOCIAL_AUTO_UGC_ENABLED=1` (öntanımlı) ise JPEG kartlarla
sırayla, `backend/media/ugc/` altındaki hazır UGC tarzı Reels videoları da
`video/mp4` varlığı olarak yüklenip `REELS` gönderisi olarak zamanlanır. Video
yoksa veya kota yetmezse o slot editoryal karta düşer. Yayın zamanı gelince mevcut
`social.publish_due` yayımlar. UGC görselleri simülasyondur, müşteri yorumu değildir.

`top_up_stories` ayrıca her gün 11:30 ve 20:00 (Europe/Istanbul) için 1080×1920
`STORIES` gönderileri hazırlar; bunlar da `approved_at` ile doğrudan onaylı yazılır
ve patron onayı beklenmeden `social.publish_due` tarafından yayımlanır.

Kart ve hikâye arka planları, sunucuda Gemini görsel anahtarı varsa
`backend.image_gen` ile üretilir (`SOCIAL_AUTO_AI_IMAGES=1`, öntanımlı); anahtar
yoksa veya üretim başarısız olursa mevcut Pillow tasarımına düşülür. Metin her
zaman Pillow ile bindirilir; modelden yazı istenmez.
"""

from __future__ import annotations

import io
import os
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont, ImageOps, UnidentifiedImageError
from sqlalchemy import func, select
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from backend import image_gen, instagram, social
from backend.models import SocialAsset, SocialPost
from backend.workflow import lock_operations

DEFAULT_TIMEZONE = "Europe/Istanbul"
BUNDLED_FONT = Path(__file__).resolve().parent / "fonts" / "Figtree-VF.ttf"


def _tz() -> ZoneInfo:
    return ZoneInfo(DEFAULT_TIMEZONE)
# (weekday: 0=Pzt, 2=Çar, 4=Cum, hour, minute)
WEEKLY_SLOTS: tuple[tuple[int, int, int], ...] = (
    (0, 12, 30),
    (2, 18, 30),
    (4, 13, 0),
)
SLOT_COLLISION_HOURS = 6
DEFAULT_BUFFER_POSTS = 3
ASSET_QUOTA_BYTES = 250_000_000

CARD_W, CARD_H = 1080, 1350
COLOR_BG = (13, 11, 10)
COLOR_BG_GLOW = (29, 23, 19)
COLOR_PANEL = (23, 19, 17)
COLOR_INK = (244, 239, 232)
COLOR_INK_SOFT = (196, 190, 182)
COLOR_INK_FAINT = (146, 140, 132)
COLOR_LINE = (54, 48, 44)
COLOR_ACCENT = (240, 165, 122)

FORBIDDEN_TERMS = (
    "₺",
    "%",
    "fiyat",
    "ücret",
    "indirim",
    "kampanya",
    "garanti",
    "bedava",
    "yüzde",
)


@dataclass(frozen=True)
class AutoPostTemplate:
    key: str
    kicker: str
    headline: str
    subline: str
    caption: str


TEMPLATES: tuple[AutoPostTemplate, ...] = (
    AutoPostTemplate(
        key="vitrin-genel",
        kicker="BUTİKAI · DİJİTAL VİTRİN",
        headline="İşletmenizin dijital vitrini hazır mı?",
        subline="Mobil uyumlu özel web sitesi ve düzenli talep akışı tek sayfada buluşur.",
        caption=(
            "İşletmeniz için sade, mobil uyumlu bir web sitesi ve düzenli talep akışı tek yerde.\n"
            "Müşterileriniz hizmetlerinizi kolayca inceler, taleplerini beklemeden iletir.\n"
            "Kendi işletmeniz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online\n\n"
            "#butikai #webtasarım #işletme #dijitalvitrin #mobiluyumlu #otomasyon #kurumsalsite"
        ),
    ),
    AutoPostTemplate(
        key="dis-klinigi",
        kicker="DİŞ KLİNİĞİ · ÖRNEK VİTRİN",
        headline="Telefon meşgulken randevu talebi kaçmasın.",
        subline="Danışanlar branş ve uygun zaman talebini beklemeden iletebilir.",
        caption=(
            "Kliniğinizi arayan danışanlar hatta beklemeden uygun zaman talebini kendileri iletebilir.\n"
            "Branş, tercih ve iletişim notları düzenli biçimde önünüzde toplanır.\n"
            "Kendi kliniğiniz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-dis-klinigi\n\n"
            "#butikai #dişkliniği #klinik #randevu #webtasarım #sağlıkiletişimi #dijitalvitrin"
        ),
    ),
    AutoPostTemplate(
        key="kuafor-guzellik",
        kicker="KUAFÖR & GÜZELLİK",
        headline="DM'lerde kaybolan randevu taleplerine son.",
        subline="Salonunuzun tarzını yansıtan mobil vitrin ve hızlı talep formu bir arada.",
        caption=(
            "DM kutusunda kaybolan randevu taleplerini geride bırakın.\n"
            "Salonunuzun atmosferini yansıtan mobil vitrin ve sade talep akışı tek sayfada.\n"
            "Salonunuz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-kuafor-guzellik\n\n"
            "#butikai #kuaför #güzelliksalonu #saçtasarım #ciltbakımı #randevu #webtasarım"
        ),
    ),
    AutoPostTemplate(
        key="kafe-restoran",
        kicker="KAFE & RESTORAN",
        headline="Aynı soruları her gün tek tek yanıtlamayın.",
        subline="Menü, çalışma saatleri ve masa talebi tek sakin akışta toplanır.",
        caption=(
            "Çalışma saatleri, menü ve masa talebi gibi sık sorular her gün zaman almasın.\n"
            "Mekânınıza özel site ve anında ilk yanıt akışıyla misafirlerinize odaklanın.\n"
            "Mekânınız için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-kafe\n\n"
            "#butikai #kafe #restoran #gastronomi #rezervasyon #webtasarım #whatsappasistan"
        ),
    ),
    AutoPostTemplate(
        key="pilates-studyo",
        kicker="PİLATES & STÜDYO",
        headline="Yeni üyeler stüdyonuzu nasıl tanıyor?",
        subline="Ders programı, stüdyo atmosferi ve deneme dersi talebi tek sayfada.",
        caption=(
            "Ders programı, stüdyo atmosferi ve deneme dersi talebi tek sakin sayfada buluşur.\n"
            "Yeni üyeler ilk adımı zahmetsizce atar, talepler düzenli biçimde önünüze gelir.\n"
            "Stüdyonuz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-pilates\n\n"
            "#butikai #pilates #pilatesstüdyosu #stüdyo #denemedersi #webtasarım #dijitalvitrin"
        ),
    ),
    AutoPostTemplate(
        key="veteriner-klinigi",
        kicker="VETERİNER KLİNİĞİ",
        headline="Evcil dostlar için sakin ve düzenli ilk temas.",
        subline="Muayene, aşı takibi ve bakım talepleri düzenli biçimde toplanır.",
        caption=(
            "Kedi ve köpek sahipleri kliniğinizin hizmetlerini inceleyip ön talep notunu kolayca iletir.\n"
            "Sakin tasarım ve düzenli iletişim akışı bir arada.\n"
            "Kliniğiniz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-veteriner\n\n"
            "#butikai #veteriner #veterinerkliniği #evcilhayvan #webtasarım #randevu #dijitalvitrin"
        ),
    ),
    AutoPostTemplate(
        key="genel-klinik",
        kicker="GENEL KLİNİK · SAĞLIK",
        headline="Önce dinleyen bir dijital klinik deneyimi.",
        subline="Branş bilgileri ve görüşme talepleri karmaşa olmadan tek yerde.",
        caption=(
            "Danışanlarınız kliniğinizin branşlarını sade bir sayfada inceler, görüşme talebini iletir.\n"
            "Açık iletişim ve güven veren mobil tasarım bir arada.\n"
            "Kliniğiniz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-klinik\n\n"
            "#butikai #klinik #sağlıkiletişimi #hekim #randevu #webtasarım #dijitalvitrin"
        ),
    ),
    AutoPostTemplate(
        key="whatsapp-temsilci",
        kicker="WHATSAPP TEMSİLCİ",
        headline="WhatsApp mesajlarına anında ilk yanıt.",
        subline="Sık sorulan sorular yanıtlanır, talepler ekibinize düzenli aktarılır.",
        caption=(
            "Mesai dışında ya da yoğun saatlerde gelen WhatsApp sorularını anında karşılayın.\n"
            "Müşteri talepleri düzenli özetle ekibinize ulaşır.\n"
            "Canlı simülasyonu incelemek için DM'den 'DEMO' yazın.\n"
            "butikai.online/hizmetler/whatsapp-temsilci\n\n"
            "#butikai #whatsappasistan #otomasyon #müşteriiletişimi #işletme #yapayzeka"
        ),
    ),
    AutoPostTemplate(
        key="butik-otel",
        kicker="BUTİK OTEL · KONAKLAMA",
        headline="Odalarınız ve atmosferiniz ilk ekranda hissedilsin.",
        subline="Giriş-çıkış tarih tercihi ve konaklama talebi tek sakin sayfada.",
        caption=(
            "Misafirleriniz odalarınızı ve atmosferinizi mobilde zahmetsizce inceler.\n"
            "Tarih tercihli konaklama talepleri düzenli biçimde önünüze düşer.\n"
            "Oteliniz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-butik-otel\n\n"
            "#butikai #butikotel #konaklama #turizm #rezervasyon #webtasarım #dijitalvitrin"
        ),
    ),
    AutoPostTemplate(
        key="mimarlik-ofisi",
        kicker="MİMARLIK & İÇ MİMARLIK",
        headline="Projelerinizi ölçülü ve sakin bir sahnede sunun.",
        subline="Çalışma süreciniz ve yeni proje talepleri tek düzenli sayfada.",
        caption=(
            "İlk eskizden malzeme seçimine kadar yaklaşımınızı sade, editoryal bir web sitesinde anlatın.\n"
            "Yeni proje fikirleri düzenli görüşme taslağıyla size ulaşsın.\n"
            "Ofisiniz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-mimarlik\n\n"
            "#butikai #mimarlık #içmimarlık #tasarım #portfolyo #webtasarım #dijitalvitrin"
        ),
    ),
    AutoPostTemplate(
        key="instagram-dm",
        kicker="INSTAGRAM DM AKIŞI",
        headline="Gelen DM'ler yanıtsız kalmasın.",
        subline="İlk bilgi anında paylaşılır, detay gerektiren sorular ekibinize devredilir.",
        caption=(
            "Instagram DM kutusunda biriken soruları düzenli bir akışla karşılayın.\n"
            "Bilgi soranlara ilk yanıt anında gider, özel talepler ekibinize özetlenir.\n"
            "Canlı simülasyonu görmek için DM'den 'DEMO' yazın.\n"
            "butikai.online/hizmetler/instagram-dm\n\n"
            "#butikai #instagramdm #sosyalmedya #otomasyon #işletme #yapayzeka #dijitalvitrin"
        ),
    ),
    AutoPostTemplate(
        key="randevu-otomasyonu",
        kicker="RANDEVU TALEBİ AKIŞI",
        headline="Randevu talepleri tek ekranda düzenli kalsın.",
        subline="Hizmet tercihi, uygun zaman notu ve ekip takibi tek akışta.",
        caption=(
            "Farklı kanallardan gelen randevu taleplerini tek düzenli akışta toplayın.\n"
            "Müşterileriniz beklemeden talebini iletir, ekibiniz kolayca teyit eder.\n"
            "Canlı simülasyonu görmek için DM'den 'DEMO' yazın.\n"
            "butikai.online/hizmetler/randevu\n\n"
            "#butikai #randevu #randevuyönetimi #otomasyon #işletme #webtasarım #dijitalvitrin"
        ),
    ),
)

UGC_DIR = Path(__file__).resolve().parent / "media" / "ugc"
UGC_ENABLED_ENV = "SOCIAL_AUTO_UGC_ENABLED"
AI_IMAGES_ENV = "SOCIAL_AUTO_AI_IMAGES"

# Şablon anahtarı -> Gemini görsel istemi. Metin, logo, insan yüzü ve marka adı istenmez;
# başlık ve CTA her zaman Pillow ile bindirilir. Anahtar yoksa mevcut Pillow kartı kullanılır.
IMAGE_PROMPTS: dict[str, str] = {
    "vitrin-genel": (
        "Warm editorial photograph of a small boutique shop interior at golden hour, wooden shelves, "
        "soft apricot and terracotta light, shallow depth of field, calm premium atmosphere. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no signage, no watermark."
    ),
    "dis-klinigi": (
        "Warm editorial photograph of a calm modern dental clinic reception, soft natural window light, "
        "light wood and cream tones, one green plant, clean minimal interior. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no signage, no watermark."
    ),
    "kuafor-guzellik": (
        "Warm editorial photograph of an elegant hair and beauty salon interior, soft apricot light, "
        "rounded mirrors and wooden details, one styling chair, calm luxurious mood. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no signage, no watermark."
    ),
    "kafe-restoran": (
        "Warm editorial photograph of a cozy cafe table with a latte and a small pastry, morning window light, "
        "terracotta and wood tones, shallow depth of field. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no signage, no watermark."
    ),
    "pilates-studyo": (
        "Warm editorial photograph of a calm boutique pilates studio, reformer equipment, soft natural light, "
        "beige and wood interior, a few plants. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no signage, no watermark."
    ),
    "veteriner-klinigi": (
        "Warm editorial photograph of a gentle veterinary clinic waiting corner, soft daylight, light wood, "
        "a sleepy cat resting on a cushion, clean calm interior. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no signage, no watermark."
    ),
    "genel-klinik": (
        "Warm editorial photograph of a calm modern medical clinic corridor, soft daylight, light wood and "
        "cream walls, one green plant, minimal clean interior. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no signage, no watermark."
    ),
    "whatsapp-temsilci": (
        "Warm editorial still life of a smartphone lying on a wooden desk next to a coffee cup and a small "
        "notebook, soft window light, shallow depth of field, blank dark screen. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no watermark."
    ),
    "butik-otel": (
        "Warm editorial photograph of a boutique hotel room at dusk, linen bed, warm bedside lamp, "
        "wooden details, soft inviting atmosphere. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no signage, no watermark."
    ),
    "mimarlik-ofisi": (
        "Warm editorial photograph of an architect's desk with material samples, tracing paper, a small scale "
        "model and pencils, soft daylight, terracotta and charcoal tones. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no watermark."
    ),
    "instagram-dm": (
        "Warm editorial still life of a smartphone on a cafe table, soft morning light, blurred warm "
        "background, blank dark screen. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no faces, no text, no letters, no logos, no watermark."
    ),
    "randevu-otomasyonu": (
        "Warm editorial photograph of a minimal wall calendar and an open notebook with a pen on a wooden "
        "desk, soft daylight, calm organized mood. "
        "Vertical composition with empty darker space in the upper third for text overlay. "
        "No people, no text, no letters, no logos, no watermark."
    ),
}

STORY_W, STORY_H = 1080, 1920
# (saat, dakika) — Europe/Istanbul; her gün iki hikâye
STORY_SLOTS: tuple[tuple[int, int], ...] = ((11, 30), (20, 0))
DEFAULT_STORY_BUFFER = 2


@dataclass(frozen=True)
class StoryTemplate:
    key: str
    kicker: str
    headline: str
    subline: str
    caption: str
    image_prompt: str


STORY_TEMPLATES: tuple[StoryTemplate, ...] = (
    StoryTemplate(
        key="story-vitrin",
        kicker="BUTİKAI",
        headline="Dijital vitrininiz 7/24 açık olsun.",
        subline="Mobil uyumlu site ve WhatsApp talep akışı tek yerde.",
        caption="Dijital vitrininiz 7/24 açık olsun. butikai.online — DM'den DEMO yazın.",
        image_prompt=IMAGE_PROMPTS["vitrin-genel"],
    ),
    StoryTemplate(
        key="story-kafe",
        kicker="KAFE & RESTORAN",
        headline="Menünüz hâlâ DM'de mi?",
        subline="Fotoğraflı menü ve masa talebi tek sakin sayfada.",
        caption="Menünüz hâlâ DM'de mi? butikai.online/ornekler/sektor-kafe — DM'den DEMO yazın.",
        image_prompt=IMAGE_PROMPTS["kafe-restoran"],
    ),
    StoryTemplate(
        key="story-kuafor",
        kicker="KUAFÖR & GÜZELLİK",
        headline="Randevu talebi DM'de kaybolmasın.",
        subline="Salonunuza özel vitrin ve hızlı talep formu.",
        caption="Randevu talebi DM'de kaybolmasın. butikai.online — DM'den DEMO yazın.",
        image_prompt=IMAGE_PROMPTS["kuafor-guzellik"],
    ),
    StoryTemplate(
        key="story-dis",
        kicker="DİŞ KLİNİĞİ",
        headline="Telefon meşgulken danışan bekliyor mu?",
        subline="Uygun zaman talebi kendiliğinden toplanır.",
        caption="Telefon meşgulken danışan bekliyor mu? butikai.online — DM'den DEMO yazın.",
        image_prompt=IMAGE_PROMPTS["dis-klinigi"],
    ),
    StoryTemplate(
        key="story-pilates",
        kicker="PİLATES & STÜDYO",
        headline="Yeni üyeler ilk adımı nasıl atıyor?",
        subline="Ders programı ve deneme dersi talebi tek sayfada.",
        caption="Yeni üyeler ilk adımı nasıl atıyor? butikai.online — DM'den DEMO yazın.",
        image_prompt=IMAGE_PROMPTS["pilates-studyo"],
    ),
    StoryTemplate(
        key="story-veteriner",
        kicker="VETERİNER KLİNİĞİ",
        headline="Evcil dostlar için sakin ilk temas.",
        subline="Muayene ve aşı talebi düzenli biçimde toplanır.",
        caption="Evcil dostlar için sakin ilk temas. butikai.online — DM'den DEMO yazın.",
        image_prompt=IMAGE_PROMPTS["veteriner-klinigi"],
    ),
    StoryTemplate(
        key="story-otel",
        kicker="BUTİK OTEL",
        headline="Odanız ilk ekranda hissedilsin.",
        subline="Tarih tercihli konaklama talebi tek sayfada.",
        caption="Odanız ilk ekranda hissedilsin. butikai.online — DM'den DEMO yazın.",
        image_prompt=IMAGE_PROMPTS["butik-otel"],
    ),
    StoryTemplate(
        key="story-yorum",
        kicker="YORUM ASİSTANI",
        headline="Yorumlarınız marka sesinizle yanıtlansın.",
        subline="Google, Instagram ve mağaza yorumları tek kutuda.",
        caption="Yorumlarınız marka sesinizle yanıtlansın. butikai.online/yorum-asistani",
        image_prompt=(
            "Warm editorial still life of a laptop and a cup of coffee on a wooden desk in a small shop, "
            "soft morning light, terracotta tones, blank screen. "
            "Vertical composition with empty darker space in the upper third for text overlay. "
            "No people, no text, no letters, no logos, no watermark."
        ),
    ),
)


@dataclass(frozen=True)
class UgcReel:
    """Bundled, pre-rendered UGC-style ad (AI presenter + real demo screen capture)."""

    key: str
    filename: str
    caption: str


UGC_REELS: tuple[UgcReel, ...] = (
    UgcReel(
        key="ugc-kafe",
        filename="ugc-kafe.mp4",
        caption=(
            "Kafenin menüsü hâlâ DM'de mi?\n"
            "Bu örnek tanıtımda kafenin atmosferi, fotoğraflı menü ve WhatsApp'tan masa talebi tek sayfada.\n"
            "Bu bir örnek tanıtımdır; gerçek bir işletme veya müşteri yorumu değildir. "
            "Görsel yapay zekâ ile üretilmiştir; seslendirme yok, müzik + altyazı.\n"
            "Kendi kafeniz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler\n\n"
            "#butikai #kafe #kafesahibi #webtasarım #dijitalvitrin #küçükişletme"
        ),
    ),
    UgcReel(
        key="ugc-kuafor",
        filename="ugc-kuafor.mp4",
        caption=(
            "Randevu talepleri DM'de mi kayboluyor?\n"
            "Bu örnek tanıtımda salonunuzun havasını yansıtan mobil vitrin ve tek dokunuşla gelen randevu talebi.\n"
            "Bu bir örnek tanıtımdır; gerçek bir işletme veya müşteri yorumu değildir. "
            "Görsel yapay zekâ ile üretilmiştir; seslendirme yok, müzik + altyazı.\n"
            "Salonunuz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-kuafor-guzellik\n\n"
            "#butikai #kuaför #güzelliksalonu #randevu #webtasarım #dijitalvitrin"
        ),
    ),
    UgcReel(
        key="ugc-klinik",
        filename="ugc-klinik.mp4",
        caption=(
            "Telefon meşgulken danışan bekliyor mu?\n"
            "Bu örnek tanıtımda sakin bir klinik vitrini ve danışanın kendi ilettiği randevu talebi.\n"
            "Bu bir örnek tanıtımdır; gerçek bir klinik veya müşteri yorumu değildir. "
            "Tedavi vaadi içermez. Görsel yapay zekâ ile üretilmiştir; seslendirme yok, müzik + altyazı.\n"
            "Kliniğiniz için örnek görmek isterseniz DM'den 'DEMO' yazın.\n"
            "butikai.online/ornekler/sektor-klinik\n\n"
            "#butikai #klinik #dişkliniği #randevu #sağlıkiletişimi #webtasarım"
        ),
    ),
)


def enabled() -> bool:
    return os.getenv("SOCIAL_AUTO_SCHEDULE_ENABLED") == "1"


def ugc_enabled() -> bool:
    """UGC video rotation can be turned off without disabling editorial cards."""
    return os.getenv(UGC_ENABLED_ENV, "1") == "1"


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    if BUNDLED_FONT.is_file():
        try:
            font = ImageFont.truetype(str(BUNDLED_FONT), size=size)
            font.set_variation_by_axes([700 if bold else 400])
            return font
        except OSError:
            pass
    candidates = (
        [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/segoeuib.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/segoeui.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    )
    for raw_path in candidates:
        if Path(raw_path).is_file():
            try:
                return ImageFont.truetype(raw_path, size=size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def _wrap_px(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    lines: list[str] = []
    current = ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if not current or draw.textlength(candidate, font=font) <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def ai_images_enabled() -> bool:
    """Gemini arka planları açık mı? Anahtar yoksa image_gen zaten None döner."""
    return os.getenv(AI_IMAGES_ENV, "1") == "1"


def _background(prompt: str, aspect: str) -> bytes | None:
    """Gemini'den arka plan dener; herhangi bir hata gönderi üretimini durdurmaz."""
    if not prompt or not ai_images_enabled():
        return None
    try:
        return image_gen.generate_image(prompt, aspect=aspect)
    except Exception:  # görsel üretimi asla zamanlayıcıyı durdurmamalı
        return None


def _base_canvas(size: tuple[int, int], background: bytes | None, scrim: float) -> Image.Image:
    """Arka plan fotoğrafını karartıp metin okunur tuvale yerleştirir; yoksa degrade zemin."""
    if background:
        try:
            with Image.open(io.BytesIO(background)) as source:
                photo = ImageOps.fit(ImageOps.exif_transpose(source).convert("RGB"), size)
                dark = Image.new("RGB", size, COLOR_BG)
                return Image.blend(photo, dark, scrim)
        except (UnidentifiedImageError, OSError, ValueError):
            pass
    img = Image.new("RGB", size, COLOR_BG)
    draw = ImageDraw.Draw(img)
    # Subtle warm top-left vertical gradient bands
    for y in range(0, min(620, size[1]), 4):
        t = 1.0 - (y / 620.0)
        r = int(COLOR_BG[0] + (COLOR_BG_GLOW[0] - COLOR_BG[0]) * t)
        g = int(COLOR_BG[1] + (COLOR_BG_GLOW[1] - COLOR_BG[1]) * t)
        b = int(COLOR_BG[2] + (COLOR_BG_GLOW[2] - COLOR_BG[2]) * t)
        draw.rectangle([(0, y), (size[0], y + 4)], fill=(r, g, b))
    return img


def render_editorial_card(template: AutoPostTemplate, background: bytes | None = None) -> bytes:
    """Render a 1080x1350 (4:5) warm obsidian ButikAI editorial JPEG card.

    `background` verilirse (Gemini fotoğrafı) tam kanama arka plan olarak kullanılır;
    yoksa mevcut koyu sıcak degrade zemin çizilir. Metin her iki durumda da Pillow ile bindirilir.
    """
    img = _base_canvas((CARD_W, CARD_H), background, 0.58)
    draw = ImageDraw.Draw(img)

    # Architectural hairline frame + apricot accent bar (pear.no editorial language)
    draw.rectangle([(48, 48), (CARD_W - 48, CARD_H - 48)], outline=COLOR_LINE, width=2)
    draw.rectangle([(48, 120), (52, 460)], fill=COLOR_ACCENT)

    font_kicker = _load_font(24, bold=True)
    font_headline = _load_font(74, bold=True)
    font_subline = _load_font(34, bold=False)
    font_cta = _load_font(32, bold=True)
    font_brand = _load_font(44, bold=True)
    font_footer = _load_font(22, bold=False)

    # Kicker pill
    kicker_x, kicker_y = 96, 128
    kb = draw.textbbox((0, 0), template.kicker, font=font_kicker)
    kw, kh = kb[2] - kb[0], kb[3] - kb[1]
    draw.rounded_rectangle(
        [(kicker_x, kicker_y), (kicker_x + kw + 44, kicker_y + kh + 26)],
        radius=26,
        fill=COLOR_PANEL,
        outline=COLOR_LINE,
        width=2,
    )
    draw.text((kicker_x + 22, kicker_y + 12), template.kicker, fill=COLOR_ACCENT, font=font_kicker)

    # Pixel-width wrapped headline (strictly inside x: 96..984)
    max_text_w = CARD_W - 192
    y_cursor = 260
    for line in _wrap_px(draw, template.headline, font_headline, max_text_w)[:4]:
        draw.text((96, y_cursor), line, fill=COLOR_INK, font=font_headline)
        y_cursor += 92

    # Accent divider
    y_cursor += 28
    draw.rectangle([(96, y_cursor), (240, y_cursor + 4)], fill=COLOR_ACCENT)
    y_cursor += 44

    # Subline
    for line in _wrap_px(draw, template.subline, font_subline, max_text_w)[:4]:
        draw.text((96, y_cursor), line, fill=COLOR_INK_SOFT, font=font_subline)
        y_cursor += 50

    # Editorial CTA panel
    cta_top = 930
    draw.rounded_rectangle(
        [(96, cta_top), (CARD_W - 96, cta_top + 148)],
        radius=24,
        fill=COLOR_PANEL,
        outline=COLOR_ACCENT,
        width=2,
    )
    draw.text(
        (132, cta_top + 32),
        "Örnek sitenizi görmek için DM'den 'DEMO' yazın.",
        fill=COLOR_INK,
        font=font_cta,
    )
    draw.text((132, cta_top + 86), "butikai.online", fill=COLOR_ACCENT, font=font_subline)

    # Footer row
    draw.line([(96, 1170), (CARD_W - 96, 1170)], fill=COLOR_LINE, width=2)
    draw.text((96, 1198), "ButikAI", fill=COLOR_INK, font=font_brand)
    label = "YAPAY ZEKÂ GÖRSELİ" if background else "ÖRNEK TASARIM"
    draw.text((CARD_W - 350, 1214), label, fill=COLOR_INK_FAINT, font=font_footer)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92, optimize=True)
    return buf.getvalue()


def render_story_card(story: StoryTemplate, background: bytes | None = None) -> bytes:
    """Render a 1080x1920 (9:16) Instagram story JPEG with safe-area text placement."""
    img = _base_canvas((STORY_W, STORY_H), background, 0.52)
    draw = ImageDraw.Draw(img)

    draw.rectangle([(44, 44), (STORY_W - 44, STORY_H - 44)], outline=COLOR_LINE, width=2)
    draw.rectangle([(44, 150), (48, 420)], fill=COLOR_ACCENT)

    font_kicker = _load_font(28, bold=True)
    font_headline = _load_font(84, bold=True)
    font_subline = _load_font(40, bold=False)
    font_cta = _load_font(38, bold=True)
    font_brand = _load_font(48, bold=True)
    font_footer = _load_font(24, bold=False)

    kicker_x, kicker_y = 100, 168
    kb = draw.textbbox((0, 0), story.kicker, font=font_kicker)
    kw, kh = kb[2] - kb[0], kb[3] - kb[1]
    draw.rounded_rectangle(
        [(kicker_x, kicker_y), (kicker_x + kw + 48, kicker_y + kh + 28)],
        radius=28,
        fill=COLOR_PANEL,
        outline=COLOR_LINE,
        width=2,
    )
    draw.text((kicker_x + 24, kicker_y + 13), story.kicker, fill=COLOR_ACCENT, font=font_kicker)

    max_text_w = STORY_W - 200
    y_cursor = 600
    for line in _wrap_px(draw, story.headline, font_headline, max_text_w)[:4]:
        draw.text((100, y_cursor), line, fill=COLOR_INK, font=font_headline)
        y_cursor += 104

    y_cursor += 30
    draw.rectangle([(100, y_cursor), (250, y_cursor + 5)], fill=COLOR_ACCENT)
    y_cursor += 50
    for line in _wrap_px(draw, story.subline, font_subline, max_text_w)[:4]:
        draw.text((100, y_cursor), line, fill=COLOR_INK_SOFT, font=font_subline)
        y_cursor += 58

    cta_top = 1400
    draw.rounded_rectangle(
        [(100, cta_top), (STORY_W - 100, cta_top + 156)],
        radius=26,
        fill=COLOR_PANEL,
        outline=COLOR_ACCENT,
        width=2,
    )
    draw.text((136, cta_top + 34), "DM'den 'DEMO' yazın.", fill=COLOR_INK, font=font_cta)
    draw.text((136, cta_top + 92), "butikai.online", fill=COLOR_ACCENT, font=font_subline)

    draw.line([(100, 1632), (STORY_W - 100, 1632)], fill=COLOR_LINE, width=2)
    draw.text((100, 1660), "ButikAI", fill=COLOR_INK, font=font_brand)
    label = "YAPAY ZEKÂ GÖRSELİ" if background else "ÖRNEK TASARIM"
    draw.text((STORY_W - 390, 1676), label, fill=COLOR_INK_FAINT, font=font_footer)

    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=92, optimize=True)
    return buf.getvalue()


def upcoming_slots(now: datetime, count: int = 6) -> list[datetime]:
    """Return upcoming Mon 12:30, Wed 18:30, Fri 13:00 (Europe/Istanbul) slots in UTC."""
    tz = _tz()
    local_now = now.astimezone(tz)
    base_day = local_now.date()
    slots: list[datetime] = []
    for offset in range(0, 28):
        day = base_day + timedelta(days=offset)
        for weekday, hour, minute in WEEKLY_SLOTS:
            if day.weekday() == weekday:
                candidate = datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz).astimezone(UTC)
                if candidate > now + timedelta(minutes=30):
                    slots.append(candidate)
                    if len(slots) >= count:
                        return slots
    return slots


def _pick_template(recent_captions: list[str]) -> AutoPostTemplate:
    used = set(recent_captions)
    for tpl in TEMPLATES:
        if tpl.caption not in used:
            return tpl
    # Least-recently-used template (largest index in newest-first recent_captions)
    return max(TEMPLATES, key=lambda tpl: recent_captions.index(tpl.caption))


def _pick_ugc(recent_captions: list[str]) -> UgcReel:
    used = set(recent_captions)
    for reel in UGC_REELS:
        if reel.caption not in used:
            return reel
    if not recent_captions:
        return UGC_REELS[0]
    # Least-recently-used reel (largest index in newest-first recent_captions)
    return max(UGC_REELS, key=lambda reel: recent_captions.index(reel.caption))


def _load_ugc_video(reel: UgcReel) -> bytes | None:
    """Read and validate a bundled MP4; never publish an invalid or missing asset."""
    try:
        data = (UGC_DIR / reel.filename).read_bytes()
        normalized, _mime = social.normalize_asset(data, "video/mp4")
    except (OSError, social.SocialError):
        return None
    return normalized


def _video_asset(db: Session, company_id: int, data: bytes) -> tuple[SocialAsset, int]:
    """Reuse the same asset row for repeated bundled reels (protects the 250 MB quota)."""
    existing = db.scalar(
        select(SocialAsset)
        .where(
            SocialAsset.company_id == company_id,
            SocialAsset.mime == "video/mp4",
            func.length(SocialAsset.data) == len(data),
            SocialAsset.data == data,
        )
        .limit(1)
    )
    if existing is not None:
        return existing, 0
    asset = SocialAsset(
        company_id=company_id,
        token=secrets.token_hex(32),
        mime="video/mp4",
        data=data,
    )
    db.add(asset)
    db.flush()
    return asset, len(data)


def top_up_schedule(
    engine: Engine,
    now: datetime | None = None,
    *,
    target_future: int = DEFAULT_BUFFER_POSTS,
) -> int:
    """Ensure at least `target_future` approved posts are scheduled ahead on Mon/Wed/Fri."""
    if not enabled():
        return 0
    config = instagram.Settings.from_env()
    if not config.ready:
        return 0
    try:
        social.public_origin()
    except social.SocialError:
        return 0
    stamp = now or datetime.now(UTC)
    created = 0

    with Session(engine) as db, db.begin():
        lock_operations(db)
        if not social.can_publish(db, config):
            return 0

        existing_future = list(
            db.scalars(
                select(SocialPost).where(
                    SocialPost.company_id == config.company_id,
                    SocialPost.media_type != "STORIES",
                    SocialPost.status == "draft",
                    SocialPost.approved_at.is_not(None),
                    SocialPost.scheduled_at.is_not(None),
                    SocialPost.scheduled_at > stamp,
                )
            )
        )
        if len(existing_future) >= target_future:
            return 0

        # Check all non-cancelled feed posts near or after now (published, processing, unapproved drafts)
        collision_floor = stamp - timedelta(hours=SLOT_COLLISION_HOURS)
        nearby_posts = list(
            db.scalars(
                select(SocialPost).where(
                    SocialPost.company_id == config.company_id,
                    SocialPost.media_type != "STORIES",
                    SocialPost.status != "cancelled",
                    SocialPost.scheduled_at.is_not(None),
                    SocialPost.scheduled_at >= collision_floor,
                )
            )
        )
        occupied = [
            p.scheduled_at.replace(tzinfo=UTC) if p.scheduled_at.tzinfo is None else p.scheduled_at
            for p in nearby_posts
            if p.scheduled_at is not None
        ]

        used_bytes = int(
            db.scalar(
                select(func.coalesce(func.sum(func.length(SocialAsset.data)), 0)).where(
                    SocialAsset.company_id == config.company_id
                )
            )
            or 0
        )
        recent_captions = list(
            db.scalars(
                select(SocialPost.caption)
                .where(
                    SocialPost.company_id == config.company_id,
                    SocialPost.media_type != "STORIES",
                )
                .order_by(SocialPost.id.desc())
                .limit(20)
            )
        )
        # Alternate editorial cards and UGC reels. An empty history starts with a card.
        last_media = db.scalar(
            select(SocialPost.media_type)
            .where(
                SocialPost.company_id == config.company_id,
                SocialPost.media_type != "STORIES",
                SocialPost.status != "cancelled",
            )
            .order_by(SocialPost.id.desc())
            .limit(1)
        )
        next_media = "REELS" if (ugc_enabled() and last_media == "IMAGE") else "IMAGE"

        for slot in upcoming_slots(stamp, count=target_future * 3):
            if len(existing_future) + created >= target_future:
                break
            if any(abs((slot - occ).total_seconds()) < SLOT_COLLISION_HOURS * 3600 for occ in occupied):
                continue

            reel: UgcReel | None = None
            video: bytes | None = None
            if next_media == "REELS":
                reel = _pick_ugc(recent_captions)
                video = _load_ugc_video(reel)
                # Missing/invalid MP4 or a full media quota silently falls back to a card.
                if video is not None and used_bytes + len(video) > ASSET_QUOTA_BYTES:
                    video = None

            if video is not None and reel is not None:
                asset, added_bytes = _video_asset(db, config.company_id, video)
                caption, media_type = reel.caption, "REELS"
            else:
                tpl = _pick_template(recent_captions)
                background = _background(IMAGE_PROMPTS.get(tpl.key, ""), "portrait")
                jpeg = render_editorial_card(tpl, background)
                if used_bytes + len(jpeg) > ASSET_QUOTA_BYTES:
                    break
                asset = SocialAsset(
                    company_id=config.company_id,
                    token=secrets.token_hex(32),
                    mime="image/jpeg",
                    data=jpeg,
                )
                db.add(asset)
                db.flush()
                added_bytes = len(jpeg)
                caption, media_type = tpl.caption, "IMAGE"

            post = SocialPost(
                company_id=config.company_id,
                account_id=config.account_id,
                asset_id=asset.id,
                caption=caption,
                media_type=media_type,
                ai_generated=True,
                status="draft",
                scheduled_at=slot,
                approved_at=stamp,
            )
            db.add(post)
            occupied.append(slot)
            recent_captions.insert(0, caption)
            used_bytes += added_bytes
            last_media = media_type
            next_media = "REELS" if (ugc_enabled() and last_media == "IMAGE") else "IMAGE"
            created += 1

    return created


def upcoming_story_slots(now: datetime, count: int = 4) -> list[datetime]:
    """Return upcoming daily 11:30 and 20:00 (Europe/Istanbul) story slots in UTC."""
    tz = _tz()
    local_now = now.astimezone(tz)
    base_day = local_now.date()
    slots: list[datetime] = []
    for offset in range(0, 14):
        day = base_day + timedelta(days=offset)
        for hour, minute in STORY_SLOTS:
            candidate = datetime(day.year, day.month, day.day, hour, minute, tzinfo=tz).astimezone(UTC)
            if candidate > now + timedelta(minutes=30):
                slots.append(candidate)
                if len(slots) >= count:
                    return slots
    return slots


def _pick_story(recent_captions: list[str]) -> StoryTemplate:
    used = set(recent_captions)
    for story in STORY_TEMPLATES:
        if story.caption not in used:
            return story
    if not recent_captions:
        return STORY_TEMPLATES[0]
    return max(STORY_TEMPLATES, key=lambda story: recent_captions.index(story.caption))


def top_up_stories(
    engine: Engine,
    now: datetime | None = None,
    *,
    target_future: int = DEFAULT_STORY_BUFFER,
) -> int:
    """Ensure at least `target_future` approved STORIES are scheduled ahead.

    Hikâyeler de doğrudan `approved_at` ile yazılır; patron onayı beklenmez.
    Yayın zamanı gelince `social.publish_due` bunları `STORIES` olarak yayımlar.
    """
    if not enabled():
        return 0
    config = instagram.Settings.from_env()
    if not config.ready:
        return 0
    try:
        social.public_origin()
    except social.SocialError:
        return 0
    stamp = now or datetime.now(UTC)
    created = 0

    with Session(engine) as db, db.begin():
        lock_operations(db)
        if not social.can_publish(db, config):
            return 0

        existing_future = list(
            db.scalars(
                select(SocialPost).where(
                    SocialPost.company_id == config.company_id,
                    SocialPost.media_type == "STORIES",
                    SocialPost.status == "draft",
                    SocialPost.approved_at.is_not(None),
                    SocialPost.scheduled_at.is_not(None),
                    SocialPost.scheduled_at > stamp,
                )
            )
        )
        if len(existing_future) >= target_future:
            return 0

        collision_floor = stamp - timedelta(hours=SLOT_COLLISION_HOURS)
        nearby_stories = list(
            db.scalars(
                select(SocialPost).where(
                    SocialPost.company_id == config.company_id,
                    SocialPost.media_type == "STORIES",
                    SocialPost.status != "cancelled",
                    SocialPost.scheduled_at.is_not(None),
                    SocialPost.scheduled_at >= collision_floor,
                )
            )
        )
        occupied = [
            p.scheduled_at.replace(tzinfo=UTC) if p.scheduled_at.tzinfo is None else p.scheduled_at
            for p in nearby_stories
            if p.scheduled_at is not None
        ]
        used_bytes = int(
            db.scalar(
                select(func.coalesce(func.sum(func.length(SocialAsset.data)), 0)).where(
                    SocialAsset.company_id == config.company_id
                )
            )
            or 0
        )
        recent_story_captions = list(
            db.scalars(
                select(SocialPost.caption)
                .where(
                    SocialPost.company_id == config.company_id,
                    SocialPost.media_type == "STORIES",
                )
                .order_by(SocialPost.id.desc())
                .limit(20)
            )
        )

        for slot in upcoming_story_slots(stamp, count=target_future * 4):
            if len(existing_future) + created >= target_future:
                break
            if any(abs((slot - occ).total_seconds()) < SLOT_COLLISION_HOURS * 3600 for occ in occupied):
                continue
            story = _pick_story(recent_story_captions)
            background = _background(story.image_prompt, "story")
            jpeg = render_story_card(story, background)
            if used_bytes + len(jpeg) > ASSET_QUOTA_BYTES:
                break
            asset = SocialAsset(
                company_id=config.company_id,
                token=secrets.token_hex(32),
                mime="image/jpeg",
                data=jpeg,
            )
            db.add(asset)
            db.flush()
            db.add(
                SocialPost(
                    company_id=config.company_id,
                    account_id=config.account_id,
                    asset_id=asset.id,
                    caption=story.caption,
                    media_type="STORIES",
                    ai_generated=True,
                    status="draft",
                    scheduled_at=slot,
                    approved_at=stamp,
                )
            )
            occupied.append(slot)
            recent_story_captions.insert(0, story.caption)
            used_bytes += len(jpeg)
            created += 1

    return created
