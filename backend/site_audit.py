"""Deterministik web sitesi analizcisi (Faz 11). LLM yok, yalnız stdlib `html.parser`.

Girdi: çekilmiş HTML ve son URL. Çıktı: bulgular (kanıt sayfadan çıkarılmış gerçek metindir), 0-100 kalite
puanı (yüksek = iyi; Faz 3 fırsat puanından farklıdır) ve yeniden tasarım için GERÇEK olguların listesi.
Hiçbir fiyat, saat, yorum veya hizmet çıkarım/uydurma yoluyla eklenmez; sayfada olmayan olgu yoktur.

Kanıt metinleri düz metindir (kontrol/biçim karakterleri ve çift yönlü işaretler temizlenir, en çok 200 karakter);
HTML'e yazılırken her zaman kaçışlanır. Sınırlama: JavaScript çalıştırılmaz, yalnız statik HTML okunur.
"""

import json
import re
import unicodedata
from dataclasses import dataclass
from typing import Any
from html.parser import HTMLParser
from urllib.parse import unquote, urljoin, urlsplit

MAX_EVIDENCE = 200
MAX_TEXT = 200_000
MAX_LD = 100_000
VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source",
                  "track", "wbr"})
SOCIAL_HOSTS = {
    "facebook.com": "facebook", "fb.com": "facebook", "instagram.com": "instagram", "twitter.com": "x", "x.com": "x",
    "linkedin.com": "linkedin", "youtube.com": "youtube", "youtu.be": "youtube", "tiktok.com": "tiktok",
    "pinterest.com": "pinterest", "t.me": "telegram",
}
SHARE_WORDS = ("sharer", "share", "intent/", "dialog/", "login", "plugins/")
BOOKING_HOSTS = ("calendly.com", "simplybook.me", "setmore.com", "booksy.com", "acuityscheduling.com", "tidycal.com",
                 "appointy.com", "reservio.com", "opentable.com", "bookings.", "randevu", "resmio.com", "fresha.com")
MAP_MARKERS = ("google.com/maps", "maps.google.", "maps.app.goo.gl", "goo.gl/maps", "openstreetmap.org",
               "yandex.com.tr/harita", "yandex.com/maps")
LOCAL_TYPE = re.compile(r"Business|Organization|Salon|Restaurant|Shop|Store|Dentist|Clinic|Physician|Spa|Hotel|Gym|Cafe|"
                        r"Bakery|Barber|Pharmacy|Lawyer|Attorney", re.IGNORECASE)
GENERIC_HEADINGS = frozenset({
    "iletişim", "hakkımızda", "bize ulaşın", "bize ulasin", "contact", "about", "about us", "anasayfa", "ana sayfa",
    "menü", "menu", "randevu al", "randevu", "sosyal medya", "bizi takip edin", "adres", "çalışma saatleri",
    "hizmetlerimiz", "hizmetler", "services", "our services", "footer", "arama", "ara", "search", "yorumlar", "blog", "haberler", "bülten", "newsletter", "home",
})
PHONE_RE = re.compile(r"(?<!\d)(?:(?:\+|00)\s?90[\s.\-]*|0[\s.\-]*)?\(?\s*([2-5]\d{2})\s*\)?[\s.\-]*(\d{3})[\s.\-]*(\d{2})"
                      r"[\s.\-]*(\d{2})(?!\d)")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){1,5}")
IMAGE_TLDS = frozenset({"png", "jpg", "jpeg", "gif", "webp", "svg", "css", "js", "ico", "avif"})
OBFUSCATED_EMAIL_RE = re.compile(r"[A-Za-z0-9._\-]{1,40}\s*[\[(]\s*(?:at|ät|@)\s*[\])]\s*[A-Za-z0-9\-]{1,40}", re.IGNORECASE)
ADDRESS_HINT_RE = re.compile(r"\b(?:mah\.|mahallesi|sok\.|sokak|cad\.|caddesi|bulvar[ıi]|no\s*:\s*\d+)", re.IGNORECASE)
HOURS_RE = re.compile(r"(?<!\d)([01]?\d|2[0-3])[:.]([0-5]\d)\s*[-–—]\s*([01]?\d|2[0-3])[:.]([0-5]\d)(?!\d)")
HOURS_WORDS_RE = re.compile(r"çalışma saatleri|açılış saat|mesai saat|opening hours|working hours", re.IGNORECASE)

SEVERITIES = ("high", "medium", "low")

# Sabit Türkçe başlık/öneri metinleri: model veya sayfa metni bunlara karışmaz.
CATALOG: dict[str, tuple[str, str, str, str]] = {
    # id: (kategori, önem, başlık, öneri)
    "https_missing": ("security", "high", "Site güvenli bağlantı (HTTPS) kullanmıyor",
                      "Siteyi HTTPS üzerinden sunun ve http adreslerini https'e yönlendirin."),
    "noindex": ("seo", "high", "Sayfa arama motorlarına kapalı (noindex)",
                "Robots meta etiketindeki noindex yönergesini kaldırın."),
    "js_only": ("technical", "medium", "İçerik betikle yükleniyor, analiz sınırlı",
                "Önemli içerik (ad, iletişim, hizmetler) sunucudan gelen HTML'de de bulunmalıdır."),
    "title_missing": ("seo", "high", "Sayfa başlığı (title) yok", "Her sayfaya işletmeyi anlatan 15-65 karakterlik bir başlık ekleyin."),
    "title_length": ("seo", "low", "Sayfa başlığı uygunsuz uzunlukta", "Başlığı yaklaşık 15-65 karakter arasında tutun."),
    "description_missing": ("seo", "medium", "Meta açıklama yok",
                            "Arama sonuçlarında görünecek 50-170 karakterlik bir meta açıklama ekleyin."),
    "description_length": ("seo", "low", "Meta açıklama uygunsuz uzunlukta", "Açıklamayı yaklaşık 50-170 karakter tutun."),
    "viewport_missing": ("mobile", "high", "Mobil uyumluluk etiketi (viewport) yok",
                         "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"> ekleyin."),
    "viewport_fixed": ("mobile", "medium", "Viewport cihaz genişliğine uyumlu değil",
                       "Viewport değerini width=device-width olacak şekilde düzeltin."),
    "viewport_zoom": ("accessibility", "low", "Yakınlaştırma engellenmiş", "user-scalable=no ve maximum-scale=1 kullanmayın."),
    "lang_missing": ("accessibility", "medium", "Sayfa dili (lang) tanımlı değil", "<html lang=\"tr\"> ekleyin."),
    "h1_missing": ("seo", "medium", "Sayfada ana başlık (h1) yok", "Sayfaya işletmeyi anlatan tek bir h1 ekleyin."),
    "h1_multiple": ("seo", "low", "Sayfada birden fazla h1 var", "Sayfada yalnız bir h1 kullanın."),
    "images_alt": ("accessibility", "medium", "Alternatif metni olmayan görseller var",
                   "Her anlamlı görsele açıklayıcı alt metni ekleyin; süs görsellerine boş alt=\"\" verin."),
    "contact_missing": ("contact", "high", "Telefon veya e-posta bilgisi bulunamadı",
                        "Telefon ve e-postayı sayfada görünür biçimde ve düz metin olarak yayımlayın."),
    "phone_not_clickable": ("contact", "low", "Telefon numarası tıklanabilir değil",
                            "Telefonu tel: bağlantısına çevirin; mobilde tek dokunuşla aranabilsin."),
    "address_missing": ("contact", "low", "Adres bilgisi bulunamadı", "Açık adresi sayfada yayımlayın (mümkünse <address> etiketiyle)."),
    "hours_missing": ("contact", "low", "Çalışma saatleri bulunamadı", "Çalışma saatlerini sayfada yayımlayın."),
    "maps_missing": ("contact", "low", "Harita veya konum bağlantısı yok", "Konumu gösteren bir harita bağlantısı ekleyin."),
    "whatsapp_missing": ("conversion", "medium", "WhatsApp iletişim bağlantısı yok",
                         "wa.me tabanlı bir WhatsApp bağlantısı ekleyin."),
    "booking_missing": ("conversion", "medium", "Randevu/rezervasyon yolu bulunamadı",
                        "Randevu için form, WhatsApp veya harici randevu bağlantısı ekleyin."),
    "social_missing": ("conversion", "low", "Sosyal medya bağlantısı yok", "Aktif sosyal medya hesaplarına bağlantı verin."),
    "og_missing": ("seo", "low", "Open Graph (paylaşım) etiketleri eksik",
                   "og:title, og:description ve og:image etiketlerini ekleyin."),
    "canonical_missing": ("seo", "low", "Canonical bağlantı yok", "Sayfanın asıl adresini rel=\"canonical\" ile belirtin."),
    "jsonld_missing": ("seo", "low", "Yapılandırılmış işletme verisi (JSON-LD) yok",
                       "LocalBusiness türünde gerçek bilgilerle bir JSON-LD ekleyin."),
    "favicon_missing": ("technical", "low", "Favicon tanımlı değil", "Bir favicon bağlantısı ekleyin."),
    "page_weight": ("technical", "medium", "Sayfa ağır görünüyor (sezgisel)",
                    "Görselleri ve betikleri azaltın/küçültün. Bu bir sezgisel ölçümdür, gerçek hız testi değildir."),
    "many_resources": ("technical", "low", "Çok sayıda kaynak etiketi var (sezgisel)",
                       "Betik, stil ve görsel sayısını azaltın. Bu bir sezgisel ölçümdür."),
    "outdated_markup": ("technical", "medium", "Eski HTML işaretlemesi kullanılıyor",
                        "Tablo ile yerleşim, <font>, <marquee> yerine modern CSS kullanın."),
    "flash_embed": ("technical", "high", "Flash/eski gömülü içerik var", "Flash ve eklenti tabanlı içeriği modern HTML ile değiştirin."),
    "email_obfuscated": ("contact", "low", "E-posta adresi gizlenmiş görünüyor",
                         "Ziyaretçiler için e-postayı okunabilir ve mailto: bağlantısı olarak sunun."),
}
POINTS = {"high": 12, "medium": 6, "low": 2}
PASSED_TITLES = {
    "https": "HTTPS kullanılıyor", "title": "Sayfa başlığı uygun", "description": "Meta açıklama uygun",
    "viewport": "Mobil uyumluluk etiketi var", "lang": "Sayfa dili tanımlı", "h1": "Tek ana başlık (h1) var",
    "images_alt": "Görsellerin alt metni var", "contact": "Telefon/e-posta bulundu", "whatsapp": "WhatsApp bağlantısı var",
    "booking": "Randevu/iletişim yolu var", "social": "Sosyal medya bağlantısı var", "og": "Open Graph etiketleri var",
    "canonical": "Canonical bağlantı var", "jsonld": "JSON-LD işletme verisi var", "favicon": "Favicon tanımlı",
    "maps": "Harita/konum bağlantısı var", "address": "Adres bulundu", "hours": "Çalışma saatleri ipucu bulundu",
    "indexable": "Sayfa indekslenebilir",
}


def clean(text: object, limit: int = MAX_EVIDENCE) -> str:
    """Düz metne indirger: kontrol/biçim (bidi dahil) karakterleri atılır, boşluklar tek boşluk olur, sınırlanır."""
    value = "".join(" " if char.isspace() else char for char in str(text)
                    if unicodedata.category(char) not in ("Cc", "Cf", "Cs", "Co", "Cn") or char.isspace())
    return " ".join(value.replace("<", "\u2039").replace(">", "\u203a").split())[:limit]  # ‹ › : işaretleme taşınmaz


def safe_url(value: str | None, base: str | None = None, schemes: tuple[str, ...] = ("http", "https")) -> str | None:
    if not value:
        return None
    raw = value.strip()
    if base:
        raw = urljoin(base, raw)
    if len(raw) > 500 or any(ord(char) < 33 or ord(char) == 127 or char in "\"'<>\\`{}|^" for char in raw):
        return None
    try:
        parts = urlsplit(raw)
    except ValueError:
        return None
    if parts.scheme.lower() not in schemes or not parts.hostname or "@" in parts.netloc:
        return None
    return raw


@dataclass
class _Cap:
    tag: str
    kind: str
    parts: list[str]


class _Page(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lang: str | None = None
        self.title: str | None = None
        self.metas: list[dict[str, str]] = []
        self.links: list[dict[str, str]] = []
        self.anchors: list[tuple[str, str]] = []  # (href, metin)
        self.h1: list[str] = []
        self.heads: list[tuple[str, str]] = []  # (h2|h3, metin)
        self.images = 0
        self.images_no_alt = 0
        self.first_no_alt: str | None = None
        self.logo: str | None = None
        self.scripts = 0
        self.script_src = 0
        self.stylesheets = 0
        self.inline_styles = 0
        self.forms = 0
        self.iframes: list[str] = []
        self.embeds: list[str] = []
        self.font_tags = 0
        self.marquee = 0
        self.center = 0
        self.layout_tables = 0
        self.address_text: list[str] = []
        self.itemprops: dict[str, list[str]] = {}
        self.ld: list[str] = []
        self.noscript: list[str] = []
        self.cfemail = False
        self.root_ids: list[str] = []
        self.text: list[str] = []
        self.text_len = 0
        self.tags = 0
        self._skip: str | None = None
        self._caps: list[_Cap] = []
        self._tables: list[dict[str, bool]] = []
        self._ld_open = False
        self._noscript = False
        self._in_body = False

    # -- yardımcılar -----------------------------------------------------------------------
    def _open(self, tag: str, kind: str) -> None:
        self._caps.append(_Cap(tag, kind, []))
        if len(self._caps) > 20:
            self._caps.pop(0)

    def _close(self, tag: str) -> None:
        for index in range(len(self._caps) - 1, -1, -1):
            cap = self._caps[index]
            if cap.tag == tag:
                del self._caps[index:]
                self._store(cap)
                return

    def _store(self, cap: _Cap) -> None:
        text = clean("".join(cap.parts), 500)
        if not text:
            return
        if cap.kind == "title" and self.title is None:
            self.title = text
        elif cap.kind == "h1" and len(self.h1) < 20:
            self.h1.append(text)
        elif cap.kind in ("h2", "h3") and len(self.heads) < 60:
            self.heads.append((cap.kind, text))
        elif cap.kind == "address" and len(self.address_text) < 5:
            self.address_text.append(text)
        elif cap.kind.startswith("itemprop:"):
            self.itemprops.setdefault(cap.kind[9:], [])
            if len(self.itemprops[cap.kind[9:]]) < 5:
                self.itemprops[cap.kind[9:]].append(text)
        elif cap.kind.startswith("a:"):
            if len(self.anchors) < 600:
                self.anchors.append((cap.kind[2:], text))

    # -- ayrıştırıcı olayları ----------------------------------------------------------------
    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.tags += 1
        if self.tags > 60_000:
            return
        a = {key.lower(): (value or "") for key, value in attrs}
        if tag == "html" and self.lang is None:
            self.lang = a.get("lang", a.get("xml:lang", "")).strip()
        if tag == "body":
            self._in_body = True
        if tag == "noscript":
            self._noscript = True
        if tag in ("script", "style"):
            self._skip = tag
        if tag == "script":
            self.scripts += 1
            if a.get("src"):
                self.script_src += 1
            self._ld_open = a.get("type", "").lower().split(";")[0].strip() == "application/ld+json"
        elif tag == "style":
            self.inline_styles += 1
        elif tag == "title":
            self._open("title", "title")
            self._skip = None
        elif tag == "meta" and len(self.metas) < 200:
            self.metas.append({key: clean(value, 400) for key, value in a.items() if key in
                               ("name", "property", "content", "charset", "http-equiv", "itemprop")})
        elif tag == "link":
            if len(self.links) < 200:
                self.links.append({"rel": a.get("rel", "").lower(), "href": a.get("href", "")[:500], "as": a.get("as", "")})
            if "stylesheet" in a.get("rel", "").lower():
                self.stylesheets += 1
        elif tag == "h1":
            self._open("h1", "h1")
        elif tag in ("h2", "h3"):
            self._open(tag, tag)
        elif tag == "address":
            self._open("address", "address")
        elif tag == "a":
            self._open("a", "a:" + a.get("href", "")[:500])
            if "data-cfemail" in a or "email-protection" in a.get("href", ""):
                self.cfemail = True
        elif tag == "img":
            self.images += 1
            if "alt" not in a:
                self.images_no_alt += 1
                self.first_no_alt = self.first_no_alt or clean(a.get("src", "(kaynak yok)"), 120)
            hint = " ".join((a.get("src", ""), a.get("alt", ""), a.get("class", ""), a.get("id", ""))).lower()
            if self.logo is None and "logo" in hint and a.get("src"):
                self.logo = a["src"][:500]
        elif tag == "form":
            self.forms += 1
        elif tag == "iframe":
            if len(self.iframes) < 20:
                self.iframes.append(a.get("src", "")[:500])
        elif tag in ("embed", "object"):
            if len(self.embeds) < 20:
                self.embeds.append(" ".join((a.get("src", ""), a.get("data", ""), a.get("type", ""))).lower()[:300])
        elif tag == "font":
            self.font_tags += 1
        elif tag == "marquee" or tag == "blink":
            self.marquee += 1
        elif tag == "center":
            self.center += 1
        elif tag == "table":
            if self._tables:
                self._tables[-1]["nested"] = True
            presentational = (a.get("role", "").lower() in ("presentation", "none")
                              or any(key in a for key in ("cellpadding", "cellspacing", "bgcolor", "width", "border")))
            self._tables.append({"th": False, "nested": False, "present": presentational})
            if len(self._tables) > 100:
                self._tables.pop(0)
        elif tag == "th" and self._tables:
            self._tables[-1]["th"] = True
        if a.get("id", "").lower() in ("root", "app", "__next", "__nuxt", "app-root") and len(self.root_ids) < 3:
            self.root_ids.append(a["id"].lower())
        prop = a.get("itemprop", "")
        if prop in ("telephone", "email", "streetAddress", "addressLocality", "addressRegion", "postalCode",
                    "openingHours") and tag not in VOID:
            self._open(tag, "itemprop:" + prop)
        elif prop in ("telephone", "email", "openingHours") and a.get("content"):
            self.itemprops.setdefault(prop, []).append(clean(a["content"], 200))

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.handle_starttag(tag, attrs)

    def handle_endtag(self, tag: str) -> None:
        if tag in ("script", "style"):
            self._skip = None
            self._ld_open = False
        elif tag == "noscript":
            self._noscript = False
        elif tag == "table" and self._tables:
            table = self._tables.pop()
            if not table["th"] and (table["nested"] or table["present"]):
                self.layout_tables += 1
        if tag in ("title", "h1", "h2", "h3", "address", "a") or self._caps:
            self._close(tag)

    def handle_data(self, data: str) -> None:
        if self._skip == "script":
            if self._ld_open and sum(len(item) for item in self.ld) < MAX_LD:
                self.ld.append(data[:MAX_LD])
            return
        if self._skip == "style":
            return
        for cap in self._caps:
            if sum(len(part) for part in cap.parts) < 600:
                cap.parts.append(data[:600])
        if self._noscript:
            if sum(len(item) for item in self.noscript) < 1000:
                self.noscript.append(data[:500])
            return
        if self.text_len < MAX_TEXT and not any(cap.kind == "title" for cap in self._caps):
            self.text.append(data)
            self.text_len += len(data)

    def finish(self) -> None:
        for cap in self._caps:
            self._store(cap)
        self._caps.clear()


# --- olgu çıkarma yardımcıları -------------------------------------------------------------------

def _meta(page: _Page, key: str) -> str | None:
    for item in page.metas:
        if key in (item.get("name", "").lower(), item.get("property", "").lower()) and item.get("content"):
            return item["content"]
    return None


def _walk_ld(node: object, out: list[dict[str, object]], depth: int = 0) -> None:
    if depth > 6 or len(out) > 30:
        return
    if isinstance(node, list):
        for item in node[:30]:
            _walk_ld(item, out, depth + 1)
    elif isinstance(node, dict):
        out.append(node)
        for key in ("@graph", "mainEntity", "provider", "publisher"):
            if key in node:
                _walk_ld(node[key], out, depth + 1)


def _ld_objects(page: _Page) -> list[dict[str, object]]:
    objects: list[dict[str, object]] = []
    blob = "".join(page.ld)
    chunks = [blob] if blob.strip() else []
    for chunk in chunks:
        try:
            _walk_ld(json.loads(chunk), objects)
        except (ValueError, RecursionError):
            continue
    return objects


def _types(node: dict[str, object]) -> list[str]:
    raw = node.get("@type")
    values = raw if isinstance(raw, list) else [raw]
    return [str(item) for item in values if isinstance(item, str)][:5]


def _text_value(value: object, limit: int = 200) -> str | None:
    return clean(value, limit) or None if isinstance(value, str) else None


def _phone_key(value: str) -> str:
    digits = re.sub(r"\D", "", value)
    return digits[-10:] if len(digits) >= 10 else digits


def _add_unique(items: list[dict[str, str]], entry: dict[str, str], key: str, limit: int) -> None:
    if len(items) >= limit or not entry.get("value"):
        return
    ident = key
    if all(item.get("_key") != ident for item in items):
        items.append({**entry, "_key": ident})


def _strip_keys(items: list[dict[str, str]]) -> list[dict[str, str]]:
    return [{k: v for k, v in item.items() if k != "_key"} for item in items]


def whatsapp_url(href: str) -> str | None:
    """wa.me / api.whatsapp.com / whatsapp:// bağlantısını https://wa.me/... biçimine indirger; yoksa None."""
    try:
        parts = urlsplit(href.strip())
    except ValueError:
        return None
    host = (parts.hostname or "").lower()
    scheme = parts.scheme.lower()
    if scheme == "whatsapp":
        digits = re.search(r"phone=(\+?\d{7,15})", parts.query)
        return f"https://wa.me/{digits.group(1).lstrip('+')}" if digits else None
    if scheme not in ("http", "https"):
        return None
    if host == "wa.me":
        match = re.fullmatch(r"/(\+?\d{7,15})", parts.path)
        if match:
            return f"https://wa.me/{match.group(1).lstrip('+')}"
        if re.fullmatch(r"/message/[A-Za-z0-9]{6,40}", parts.path):
            return f"https://wa.me{parts.path}"
        return None
    if host in ("api.whatsapp.com", "web.whatsapp.com") and parts.path.rstrip("/") in ("/send", "/send/"):
        digits = re.search(r"phone=(\+?\d{7,15})", parts.query)
        return f"https://wa.me/{digits.group(1).lstrip('+')}" if digits else None
    return None


def _social(base: str, anchors: list[tuple[str, str]]) -> list[dict[str, str]]:
    found: list[dict[str, str]] = []
    for href, _ in anchors:
        url = safe_url(href, base)
        if url is None:
            continue
        host = (urlsplit(url).hostname or "").lower().removeprefix("www.").removeprefix("m.")
        network = SOCIAL_HOSTS.get(host)
        path = urlsplit(url).path
        if network is None or len(path.strip("/")) < 2 or any(word in url.lower() for word in SHARE_WORDS):
            continue
        _add_unique(found, {"network": network, "value": url[:200]}, url[:200], 8)
    return [{"network": item["network"], "url": item["value"]} for item in found]


def _services(page: _Page) -> list[dict[str, str]]:
    seen: set[str] = set()
    items: list[dict[str, str]] = []
    for kind, text in page.heads:
        value = clean(text, 80)
        folded = value.replace("İ", "i").casefold().replace("\u0307", "").strip(" :.-")
        if (len(value) < 3 or folded in GENERIC_HEADINGS or folded in seen or "@" in value
                or PHONE_RE.search(value) or len(value.split()) > 10
                or re.search(r"(?i)\b(?:javascript|data|vbscript):|://", value)):
            continue
        seen.add(folded)
        items.append({"value": value, "source": kind, "confidence": "low"})
        if len(items) >= 12:
            break
    return items


def _name_candidates(page: _Page, ld: list[dict[str, object]], listing_name: str | None) -> list[dict[str, str]]:
    names: list[dict[str, str]] = []
    if listing_name:
        _add_unique(names, {"value": clean(listing_name, 120), "source": "listing", "confidence": "high"},
                    clean(listing_name, 120).casefold(), 8)
    for node in ld:
        if any(LOCAL_TYPE.search(kind) for kind in _types(node)):
            value = _text_value(node.get("name"), 120)
            if value:
                _add_unique(names, {"value": value, "source": "json-ld", "confidence": "high"}, value.casefold(), 8)
    site = _meta(page, "og:site_name")
    if site:
        _add_unique(names, {"value": clean(site, 120), "source": "og:site_name", "confidence": "high"},
                    clean(site, 120).casefold(), 8)
    if page.h1:
        _add_unique(names, {"value": clean(page.h1[0], 120), "source": "h1", "confidence": "medium"},
                    clean(page.h1[0], 120).casefold(), 8)
    if page.title:
        for part in re.split(r"\s+[|\-–—:·»]\s+", page.title):
            value = clean(part, 120)
            if 2 <= len(value) <= 80:
                _add_unique(names, {"value": value, "source": "title", "confidence": "low"}, value.casefold(), 8)
    return _strip_keys(names)


def extract_facts(page: _Page, final_url: str, ld: list[dict[str, object]], listing_name: str | None,
                  text: str) -> dict[str, object]:
    phones: list[dict[str, str]] = []
    emails: list[dict[str, str]] = []
    for href, _ in page.anchors:
        low = href.strip().lower()
        if low.startswith("tel:"):
            value = re.sub(r"[^0-9+()\-. ]", "", unquote(href.strip()[4:]))[:30].strip()
            if len(re.sub(r"\D", "", value)) >= 7:
                _add_unique(phones, {"value": value, "source": "tel_link", "confidence": "high"}, _phone_key(value), 5)
        elif low.startswith("mailto:"):
            value = unquote(href.strip()[7:]).split("?")[0].strip()[:120]
            if EMAIL_RE.fullmatch(value):
                _add_unique(emails, {"value": value, "source": "mailto_link", "confidence": "high"}, value.casefold(), 5)
    for node in ld:
        if any(LOCAL_TYPE.search(kind) for kind in _types(node)):
            phone = _text_value(node.get("telephone"), 30)
            if phone and len(re.sub(r"\D", "", phone)) >= 7:
                _add_unique(phones, {"value": phone, "source": "json-ld", "confidence": "high"}, _phone_key(phone), 5)
            email = _text_value(node.get("email"), 120)
            if email and EMAIL_RE.fullmatch(email):
                _add_unique(emails, {"value": email, "source": "json-ld", "confidence": "high"}, email.casefold(), 5)
    for value in page.itemprops.get("telephone", []):
        if len(re.sub(r"\D", "", value)) >= 7:
            _add_unique(phones, {"value": clean(value, 30), "source": "itemprop", "confidence": "high"}, _phone_key(value), 5)
    for match in PHONE_RE.finditer(text):
        value = clean(match.group(0), 30).strip(" (")
        _add_unique(phones, {"value": value, "source": "text", "confidence": "medium"}, _phone_key(match.group(0)), 5)
    for match in EMAIL_RE.finditer(text):
        value = match.group(0)
        if value.rsplit(".", 1)[-1].lower() not in IMAGE_TLDS:
            _add_unique(emails, {"value": value[:120], "source": "text", "confidence": "medium"}, value.casefold(), 5)
    address: dict[str, str] | None = None
    for node in ld:
        raw = node.get("address")
        if isinstance(raw, dict) and any(LOCAL_TYPE.search(kind) for kind in _types(node)):
            parts = [_text_value(raw.get(key), 100) for key in ("streetAddress", "postalCode", "addressLocality", "addressRegion")]
            joined = ", ".join(part for part in parts if part)
            if joined:
                address = {"value": clean(joined, 200), "source": "json-ld", "confidence": "high"}
                break
        elif isinstance(raw, str) and _text_value(raw, 200) and any(LOCAL_TYPE.search(kind) for kind in _types(node)):
            address = {"value": clean(raw, 200), "source": "json-ld", "confidence": "high"}
            break
    if address is None and page.itemprops.get("streetAddress"):
        parts = [page.itemprops.get(key, [""])[0] for key in ("streetAddress", "postalCode", "addressLocality")]
        address = {"value": clean(", ".join(part for part in parts if part), 200), "source": "itemprop", "confidence": "high"}
    if address is None and page.address_text:
        address = {"value": clean(page.address_text[0], 200), "source": "address_tag", "confidence": "medium"}
    whatsapp: dict[str, str] | None = None
    for href, _ in page.anchors:
        url = whatsapp_url(href)
        if url:
            whatsapp = {"value": url, "source": "link", "confidence": "high"}
            break
    logo = None
    ld_logo = next((_text_value(node.get("logo"), 500) for node in ld if isinstance(node.get("logo"), str)), None)
    candidate = safe_url(ld_logo, final_url) if ld_logo else safe_url(page.logo, final_url)
    if candidate:
        logo = {"value": candidate, "source": "json-ld" if ld_logo else "img", "confidence": "medium"}
    description = _meta(page, "description")
    return {
        "business_names": _name_candidates(page, ld, listing_name),
        "phones": _strip_keys(phones), "emails": _strip_keys(emails),
        "address": address, "whatsapp_url": whatsapp,
        "social": _social(final_url, page.anchors),
        "services": _services(page),
        "logo_url": logo,
        "description": {"value": clean(description, 300), "source": "meta", "confidence": "medium"} if description else None,
    }


# --- ana analiz ----------------------------------------------------------------------------------

def _add(findings: list[dict[str, object]], fid: str, evidence: str, points: int | None = None) -> None:
    category, severity, title, recommendation = CATALOG[fid]
    findings.append({
        "id": fid, "severity": severity, "category": category, "title": title,
        "evidence": clean(evidence), "recommendation": recommendation,
        "points": POINTS[severity] if points is None else points,
    })


def analyze(html: str, final_url: str, page_bytes: int | None = None, listing_name: str | None = None) -> dict[str, Any]:
    page = _Page()
    try:
        page.feed(html[:1_000_000])
        page.close()
    except Exception:  # bozuk HTML analizi düşürmez; o ana kadar toplananlarla devam edilir
        pass
    page.finish()
    text = clean(" ".join(page.text), MAX_TEXT)
    size = page_bytes if page_bytes is not None else len(html.encode("utf-8", "replace"))
    ld = _ld_objects(page)
    facts = extract_facts(page, final_url, ld, listing_name, text)
    findings: list[dict[str, object]] = []
    passed: list[dict[str, str]] = []

    def ok(key: str) -> None:
        passed.append({"id": key, "title": PASSED_TITLES[key]})

    scheme = urlsplit(final_url).scheme.lower()
    if scheme != "https":
        _add(findings, "https_missing", f"Son adres: {final_url[:150]}")
    else:
        ok("https")
    robots_meta = " ".join(item.get("content", "") for item in page.metas
                           if item.get("name", "").lower() in ("robots", "googlebot")).lower()
    if "noindex" in robots_meta:
        _add(findings, "noindex", f"robots meta: {robots_meta[:150]}")
    else:
        ok("indexable")

    noscript_text = " ".join(page.noscript).lower()
    js_only = len(text) < 250 and page.scripts >= 1 and (
        bool(page.root_ids) or "javascript" in noscript_text or "enable js" in noscript_text or len(text) < 40
    ) and not page.h1
    if js_only:
        _add(findings, "js_only", f"Görünen metin {len(text)} karakter, {page.scripts} betik etiketi"
             + (f", kök öğe: {page.root_ids[0]}" if page.root_ids else ""), points=0)

    # head / SEO
    if not page.title:
        _add(findings, "title_missing", "title etiketi yok veya boş")
    elif not 15 <= len(page.title) <= 65:
        _add(findings, "title_length", f"{len(page.title)} karakter: {page.title}")
    else:
        ok("title")
    description = _meta(page, "description")
    if not description:
        _add(findings, "description_missing", "meta description yok veya boş")
    elif not 50 <= len(description) <= 170:
        _add(findings, "description_length", f"{len(description)} karakter: {description}")
    else:
        ok("description")
    viewport = _meta(page, "viewport")
    if viewport is None:
        _add(findings, "viewport_missing", "meta viewport yok")
    elif "width=device-width" not in viewport.replace(" ", "").lower():
        _add(findings, "viewport_fixed", f"viewport: {viewport}")
    else:
        ok("viewport")
        compact = viewport.replace(" ", "").lower()
        if "user-scalable=no" in compact or "maximum-scale=1" in compact.replace(".0", ""):
            _add(findings, "viewport_zoom", f"viewport: {viewport}")
    if not page.lang:
        _add(findings, "lang_missing", "html etiketinde lang özniteliği yok")
    else:
        ok("lang")
    og_keys = [key for key in ("og:title", "og:description", "og:image") if _meta(page, key)]
    if len(og_keys) < 3:
        _add(findings, "og_missing", "Mevcut: " + (", ".join(og_keys) if og_keys else "hiçbiri"))
    else:
        ok("og")
    if any("canonical" in link["rel"].split() and link["href"] for link in page.links):
        ok("canonical")
    else:
        _add(findings, "canonical_missing", "rel=canonical bağlantısı yok")
    local_ld = [node for node in ld if any(LOCAL_TYPE.search(kind) for kind in _types(node))]
    if local_ld:
        ok("jsonld")
    else:
        _add(findings, "jsonld_missing", "LocalBusiness/Organization türünde JSON-LD bulunamadı")
    if any("icon" in link["rel"].split() or link["rel"] in ("shortcut icon", "apple-touch-icon") for link in page.links):
        ok("favicon")
    else:
        _add(findings, "favicon_missing", "rel=icon bağlantısı yok")

    # teknik / sezgisel
    sources = page.stylesheets + page.script_src
    if size > 300_000:
        _add(findings, "page_weight", f"HTML boyutu {size // 1000} KB (sezgisel eşik 300 KB)")
    if page.scripts > 25 or page.stylesheets > 12 or page.images > 80:
        _add(findings, "many_resources", f"{page.scripts} betik, {page.stylesheets} stil dosyası, {page.images} görsel etiketi")
    legacy = []
    if page.layout_tables:
        legacy.append(f"{page.layout_tables} yerleşim tablosu")
    if page.font_tags:
        legacy.append(f"{page.font_tags} font etiketi")
    if page.marquee:
        legacy.append(f"{page.marquee} marquee/blink")
    if page.center:
        legacy.append(f"{page.center} center etiketi")
    if legacy:
        _add(findings, "outdated_markup", ", ".join(legacy))
    if any("shockwave" in item or ".swf" in item for item in page.embeds):
        _add(findings, "flash_embed", "Flash (.swf/shockwave) gömülü içerik bulundu")

    # içerik (betikle yüklenen sitelerde değerlendirilemez)
    if not js_only:
        if not page.h1:
            _add(findings, "h1_missing", "h1 etiketi yok")
        elif len(page.h1) > 1:
            _add(findings, "h1_multiple", f"{len(page.h1)} adet h1: {page.h1[0]}")
        else:
            ok("h1")
        if page.images_no_alt:
            points = 3 if page.images_no_alt <= 3 else 6 if page.images_no_alt <= 10 else 8
            _add(findings, "images_alt", f"{page.images_no_alt}/{page.images} görselde alt yok; örnek: {page.first_no_alt}", points)
        else:
            ok("images_alt")
        has_phone, has_email = bool(facts["phones"]), bool(facts["emails"])
        if not has_phone and not has_email:
            _add(findings, "contact_missing", "Sayfa metninde telefon/e-posta örüntüsü yok")
        else:
            ok("contact")
            phones = facts["phones"]
            assert isinstance(phones, list)
            if has_phone and not any(item["source"] == "tel_link" for item in phones):
                _add(findings, "phone_not_clickable", f"Telefon: {phones[0]['value']} (tel: bağlantısı yok)")
        obfuscated = OBFUSCATED_EMAIL_RE.search(text)
        if page.cfemail or obfuscated:
            _add(findings, "email_obfuscated", "Cloudflare e-posta koruması" if page.cfemail
                 else (obfuscated.group(0) if obfuscated else ""))
        hint = ADDRESS_HINT_RE.search(text)
        if facts["address"] or hint:
            ok("address")
        else:
            _add(findings, "address_missing", "Adres işaretlemesi veya adres kalıbı bulunamadı")
        hours = HOURS_RE.search(text)
        if hours or HOURS_WORDS_RE.search(text) or page.itemprops.get("openingHours") or any(
                node.get("openingHours") or node.get("openingHoursSpecification") for node in local_ld):
            ok("hours")
        else:
            _add(findings, "hours_missing", "Saat aralığı veya çalışma saati ifadesi yok")
        anchor_hrefs = [href.lower() for href, _ in page.anchors]
        if any(marker in value for value in anchor_hrefs + [src.lower() for src in page.iframes] for marker in MAP_MARKERS):
            ok("maps")
        else:
            _add(findings, "maps_missing", "Harita gömme veya harita bağlantısı yok")
        if facts["whatsapp_url"]:
            ok("whatsapp")
        else:
            _add(findings, "whatsapp_missing", "wa.me / api.whatsapp.com / whatsapp:// bağlantısı yok")
        booking_text = any(re.search(r"randevu|rezervasyon|appointment|book(?:ing)?\b", item, re.IGNORECASE)
                           for item in [label for _, label in page.anchors] + [h for _, h in page.heads] + page.h1)
        booking_host = any(host in value for value in anchor_hrefs + [src.lower() for src in page.iframes]
                           for host in BOOKING_HOSTS)
        if page.forms or booking_text or booking_host or facts["whatsapp_url"]:
            ok("booking")
        else:
            _add(findings, "booking_missing", "Form, randevu bağlantısı veya rezervasyon aracı bulunamadı")
        if facts["social"]:
            ok("social")
        else:
            _add(findings, "social_missing", "Sosyal medya profil bağlantısı bulunamadı")

    score = max(0, 100 - sum(int(str(item["points"])) for item in findings))
    findings.sort(key=lambda item: (SEVERITIES.index(str(item["severity"])), -int(str(item["points"]))))
    return {
        "score": score, "limited": js_only, "findings": findings, "passed": passed, "facts": facts,
        "metrics": {"html_bytes": size, "scripts": page.scripts, "stylesheets": page.stylesheets, "images": page.images,
                    "resource_sources": sources, "heuristic": True, "text_chars": len(text)},
        "limitations": ["Yalnız statik HTML okunur; JavaScript çalıştırılmaz.",
                        "Sayfa ağırlığı ve kaynak sayısı sezgiseldir, gerçek hız testi değildir."]
        + (["İçerik betikle yükleniyor, analiz sınırlı."] if js_only else []),
    }
