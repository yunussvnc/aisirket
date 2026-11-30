"""Yenileme taslağı üreticisi (Faz 11): olgulardan tek dosyalık, kendi kendine yeten HTML + before/after raporu + ZIP.

İlkeler:
* Yalnız denetimde sayfadan çıkarılmış olgular kullanılır; eksik olgu için görünür "[Bilgi eksik: ...]" rozeti
  basılır, fiyat/saat/yorum/hizmet UYDURULMAZ.
* Çıktıda harici betik, yazı tipi, görsel veya CSS yoktur (CSP: default-src 'none'; style-src 'unsafe-inline').
  Tek betik etiketi, yürütülmeyen JSON-LD veri bloğudur ve `<`, `>`, `&` karakterleri kaçışlıdır.
* Her metin HTML-kaçışlıdır; bağlantılar yalnız http(s)/tel/mailto/wa.me biçiminde ve kod tarafından kurulur.
* Model metni siteye ASLA girmez; yalnız rapora (etiketli, kaçışlı) girebilir.
"""

import json
import re
from html import escape
from io import BytesIO
from urllib.parse import quote
from zipfile import ZIP_DEFLATED, ZipFile

from backend.demo import TEMPLATES
from backend.site_audit import analyze, clean, safe_url, whatsapp_url

MAX_HTML = 300_000
SITE_TEMPLATES = ("restaurant", "barber", "beauty", "generic")
ACCENTS: dict[str, str] = {**{key: value[2] for key, value in TEMPLATES.items()}, "generic": "#1f4d5c"}
CATEGORY_KEYWORDS = (
    ("restaurant", ("restoran", "restaurant", "lokanta", "kafe", "cafe", "kahve", "pastane", "fırın", "yemek")),
    ("barber", ("berber", "barber")),
    ("beauty", ("güzellik", "guzellik", "kuaför", "kuafor", "beauty", "salon", "spa", "makyaj", "nail", "tırnak")),
)
WA_RE = re.compile(r"https://wa\.me/(?:\+?\d{7,15}|message/[A-Za-z0-9]{6,40})")
EMAIL_OK = re.compile(r"[A-Za-z0-9._%+\-]{1,64}@[A-Za-z0-9\-]{1,63}(?:\.[A-Za-z0-9\-]{1,63}){1,5}")
SEVERITY_TR = {"high": "Yüksek", "medium": "Orta", "low": "Düşük"}
CATEGORY_TR = {"security": "Güvenlik", "seo": "Arama görünürlüğü", "mobile": "Mobil", "accessibility": "Erişilebilirlik",
               "contact": "İletişim", "conversion": "Dönüşüm", "technical": "Teknik"}


def pick_template(category: str | None) -> str:
    folded = (category or "").replace("İ", "i").casefold()
    for template, words in CATEGORY_KEYWORDS:
        if any(word in folded for word in words):
            return template
    return "generic"


def e(value: object, limit: int = 300) -> str:
    return escape(clean(value, limit), quote=True)


def tel_href(value: str) -> str | None:
    digits = re.sub(r"\D", "", value)
    if not 7 <= len(digits) <= 15:
        return None
    if len(digits) == 11 and digits.startswith("0"):
        return "tel:+90" + digits[1:]
    if len(digits) == 10 and digits[0] in "2345":
        return "tel:+90" + digits
    if len(digits) == 12 and digits.startswith("90"):
        return "tel:+" + digits
    return ("tel:+" if value.strip().startswith("+") else "tel:") + digits


def mailto_href(value: str) -> str | None:
    return "mailto:" + quote(value, safe="@") if EMAIL_OK.fullmatch(value) else None


def wa_href(value: str | None) -> str | None:
    if not value:
        return None
    normalized = whatsapp_url(value)
    return normalized if normalized and WA_RE.fullmatch(normalized) else None


def _items(value: object) -> list[object]:
    return list(value) if isinstance(value, list) else []


def _first(items: object, default: str = "") -> str:
    if isinstance(items, list) and items and isinstance(items[0], dict):
        return str(items[0].get("value", default))
    return default


def pick_name(facts: dict[str, object]) -> str | None:
    names = facts.get("business_names")
    if not isinstance(names, list):
        return None
    for source in ("listing", "json-ld", "og:site_name", "h1", "title"):
        for item in names:
            if isinstance(item, dict) and item.get("source") == source and item.get("value"):
                return clean(item["value"], 80)
    return None


def badge(label: str) -> str:
    return f'<span class="eksik" role="note">[Bilgi eksik: {e(label, 60)}]</span>'


def render_site(facts: dict[str, object], category: str | None = None, city: str | None = None,
                template: str | None = None) -> tuple[str, list[str]]:
    """(html, eksik_bilgi_listesi). Girdi yalnız denetim olgularıdır."""
    chosen = template if template in SITE_TEMPLATES else pick_template(category)
    accent = ACCENTS[chosen]
    missing: list[str] = []
    name = pick_name(facts)
    if name is None:
        missing.append("işletme adı")
    shown_name = name or "İşletme"

    phones = facts.get("phones") if isinstance(facts.get("phones"), list) else []
    emails = facts.get("emails") if isinstance(facts.get("emails"), list) else []
    phone_text = clean(_first(phones), 40)
    phone_link = tel_href(phone_text) if phone_text else None
    email_text = clean(_first(emails), 120)
    email_link = mailto_href(email_text) if email_text else None
    wa_raw = facts.get("whatsapp_url")
    wa_link = wa_href(str(wa_raw.get("value"))) if isinstance(wa_raw, dict) else None
    address_fact = facts.get("address")
    address = clean(address_fact.get("value"), 200) if isinstance(address_fact, dict) else ""
    services = [clean(item.get("value"), 80) for item in _items(facts.get("headings"))
                if isinstance(item, dict) and item.get("value")][:12]
    social = [item for item in _items(facts.get("social")) if isinstance(item, dict)][:8]
    desc_fact = facts.get("description")
    own_description = clean(desc_fact.get("value"), 160) if isinstance(desc_fact, dict) else ""

    buttons: list[str] = []
    if phone_link:
        buttons.append(f'<a class="btn" href="{e(phone_link, 40)}">Ara: {e(phone_text, 40)}</a>')
    else:
        missing.append("telefon")
        buttons.append(badge("telefon"))
    if wa_link:
        buttons.append(f'<a class="btn alt" href="{e(wa_link, 80)}">WhatsApp ile yazın</a>')
    else:
        missing.append("WhatsApp")
        buttons.append(badge("WhatsApp"))

    if services:
        missing.append("hizmet listesi teyidi")
        service_html = ("<ul>" + "".join(f"<li>{e(item, 80)}</li>" for item in services) + "</ul>"
                        "<p>Bu başlıklar işletmenin mevcut sayfasından alınmıştır; hizmet olup olmadıkları "
                        "işletmeden teyit edilmelidir.</p>")
    else:
        missing.append("hizmetler")
        service_html = f"<p>{badge('hizmetler')} Hizmet listesi işletmeden alınmalıdır.</p>"

    contact_lines: list[str] = []
    if email_link:
        contact_lines.append(f'<a class="btn" href="{e(email_link, 160)}">E-posta gönderin</a>')
    if wa_link:
        contact_lines.append(f'<a class="btn alt" href="{e(wa_link, 80)}">WhatsApp\'tan randevu isteyin</a>')
    if not contact_lines:
        missing.append("randevu için iletişim yolu")
        contact_lines.append(badge("randevu için iletişim yolu"))
    if email_text:
        contact_lines.append(f"<p>E-posta: {e(email_text, 120)}</p>")
    else:
        missing.append("e-posta")
        contact_lines.append(f"<p>{badge('e-posta')}</p>")

    if address:
        query = quote(address, safe="")
        place = (f"<p>{e(address, 200)}</p><p>"
                 f'<a href="https://www.openstreetmap.org/search?query={query}">OpenStreetMap\'te göster</a> · '
                 f'<a href="https://www.google.com/maps/search/?api=1&amp;query={query}">Google Haritalar\'da göster</a></p>')
    else:
        missing.append("adres")
        place = f"<p>{badge('adres')}</p>"
    missing.append("çalışma saatleri")  # saatler çıkarılmaz; her zaman işletmeden alınmalıdır
    hours = f"<p>{badge('çalışma saatleri')} Saatler işletmeden teyit edilmeden yazılmaz.</p>"

    social_html = ""
    links = []
    for item in social:
        url = safe_url(str(item.get("url", "")))
        if url:
            links.append(f'<li><a rel="noopener noreferrer nofollow" href="{e(url, 200)}">{e(item.get("network", "bağlantı"), 30)}</a></li>')
    if links:
        social_html = f'<section aria-labelledby="sosyal"><h2 id="sosyal">Sosyal medya</h2><ul>{"".join(links)}</ul></section>'

    description = own_description or f"{shown_name} hakkında hizmetler, iletişim ve randevu bilgileri."
    title = f"{shown_name} | İletişim ve hizmetler"
    ld: dict[str, object] = {"@context": "https://schema.org", "@type": "LocalBusiness", "name": shown_name}
    if phone_text:
        ld["telephone"] = phone_text
    if email_text:
        ld["email"] = email_text
    if address:
        ld["address"] = {"@type": "PostalAddress", "streetAddress": address}
    ld_json = (json.dumps(ld, ensure_ascii=False).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
               .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))
    location = f" · {e(city, 60)}" if city else ""

    html = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title, 120)}</title>
<meta name="description" content="{e(description, 160)}">
<meta property="og:title" content="{e(title, 120)}">
<meta property="og:description" content="{e(description, 160)}">
<meta property="og:type" content="website">
<meta property="og:locale" content="tr_TR">
<meta name="robots" content="noindex">
<script type="application/ld+json">{ld_json}</script>
<style>
*{{box-sizing:border-box}}
body{{margin:0;background:#f7f5f1;color:#1f2020;font:1rem/1.6 system-ui,-apple-system,"Segoe UI",sans-serif}}
a{{color:#0b4f7a}}
a:focus-visible,.btn:focus-visible{{outline:3px solid #ffbf47;outline-offset:2px}}
.skip{{position:absolute;left:-999px}}.skip:focus{{left:1rem;top:1rem;background:#fff;color:#000;padding:.5rem;z-index:9}}
header{{background:{accent};color:#fff;padding:2.5rem 1rem}}
header>div,main,footer{{max-width:52rem;margin:auto;padding-left:1rem;padding-right:1rem}}
header>div{{padding:0}}
h1{{font-size:clamp(1.8rem,7vw,3.2rem);line-height:1.15;margin:.2em 0;overflow-wrap:anywhere}}
h2{{font-size:1.35rem;margin:0 0 .5rem}}
section{{background:#fff;border-radius:1rem;padding:1.25rem;margin:1rem 0;overflow-wrap:anywhere}}
.cta{{display:flex;flex-wrap:wrap;gap:.75rem;margin-top:1rem;align-items:center}}
.btn{{display:inline-block;background:#fff;color:#14304a;padding:.75rem 1.1rem;border-radius:.6rem;font-weight:600;text-decoration:none;min-height:2.75rem}}
.btn.alt{{background:#14304a;color:#fff}}
section .btn{{background:#14304a;color:#fff;margin:.25rem .5rem .25rem 0}}
section .btn.alt{{background:#0b4f7a}}
.eksik{{display:inline-block;background:#fff3cd;color:#5c4400;border:1px dashed #8a6d00;border-radius:.4rem;padding:.2rem .5rem;font-size:.9rem}}
header .eksik{{background:#fff3cd;color:#5c4400}}
ul{{padding-left:1.2rem;margin:.25rem 0}}
footer{{padding-top:1rem;padding-bottom:2rem;color:#4a4a45;font-size:.9rem}}
</style>
</head>
<body>
<a class="skip" href="#icerik">İçeriğe geç</a>
<header><div>
<p>İşletme tanıtım taslağı{location}</p>
<h1>{e(shown_name, 80)}</h1>
<div class="cta">{"".join(buttons)}</div>
</div></header>
<main id="icerik">
<section aria-labelledby="hizmetler"><h2 id="hizmetler">Sitenizde öne çıkan başlıklar</h2>{service_html}</section>
<section aria-labelledby="randevu"><h2 id="randevu">Randevu ve iletişim</h2>{"".join(contact_lines)}</section>
<section aria-labelledby="adres"><h2 id="adres">Adres ve konum</h2>{place}</section>
<section aria-labelledby="saatler"><h2 id="saatler">Çalışma saatleri</h2>{hours}</section>
{social_html}
</main>
<footer><p>Bu sayfa taslaktır. İçerik işletmenin mevcut web sitesinden alınan bilgilerle hazırlanmıştır; yayımlanmadan önce işletme sahibi tarafından doğrulanmalıdır. Eksik bilgiler işaretlenmiştir.</p></footer>
</body>
</html>
"""
    if len(html) > MAX_HTML:  # alanlar zaten sınırlı; son güvenlik
        raise ValueError("Taslak boyut sınırını aştı")
    return html, list(dict.fromkeys(missing))


def build_report(score_before: object, before_items: list[dict[str, object]], limitations: list[str], site_html: str,
                 missing: list[str], url: str, summary_text: str, summary_source: str) -> tuple[str, dict[str, object]]:
    """Before/after rapor HTML'i ve sonraki durum özeti. Sonraki puan, taslağa aynı denetimin uygulanmasıdır."""
    # Taslak bilerek noindex'tir; yayın kararı patrondadır, bu yüzden sonraki puanda noindex sayılmaz.
    after = analyze(site_html.replace('<meta name="robots" content="noindex">\n', ""), "https://taslak.example/", None)
    after_ids = {str(item["id"]) for item in after["findings"]}
    fixed = [item for item in before_items if str(item["id"]) not in after_ids]
    rows = "".join(
        "<tr><td>{sev}</td><td>{cat}</td><td>{title}</td><td>{ev}</td><td>{rec}</td><td>{pts}</td><td>{state}</td></tr>".format(
            sev=e(SEVERITY_TR.get(str(i.get("severity")), "-"), 20), cat=e(CATEGORY_TR.get(str(i.get("category")), "-"), 30),
            title=e(i.get("title"), 160), ev=e(i.get("evidence"), 200), rec=e(i.get("recommendation"), 300),
            pts=e(i.get("points"), 5),
            state="Taslakta giderildi" if str(i["id"]) not in after_ids else "Hâlâ açık / işletme girdisi gerekli")
        for i in before_items) or '<tr><td colspan="7">Bulgu yok.</td></tr>'
    still = [i for i in after["findings"] if isinstance(i, dict)]
    score_after = after["score"]
    fixes = "".join(f"<li>{e(i.get('title'), 160)}</li>" for i in fixed) or "<li>Giderilen madde yok.</li>"
    needs = "".join(f"<li>{badge(item)}</li>" for item in missing)
    needs += "".join(f"<li>Taslakta açık: {e(i.get('title'), 160)}</li>" for i in still)
    limits = "".join(f"<li>{e(item, 200)}</li>" for item in limitations)
    html = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Web sitesi denetim raporu</title>
<style>
body{{margin:0;background:#f7f5f1;color:#1f2020;font:1rem/1.55 system-ui,sans-serif;padding:1rem}}
main{{max-width:70rem;margin:auto}}
h1{{font-size:1.8rem}}h2{{font-size:1.25rem;margin-top:1.5rem}}
table{{border-collapse:collapse;width:100%;background:#fff}}
th,td{{border:1px solid #c9c5bb;padding:.4rem .5rem;text-align:left;vertical-align:top;overflow-wrap:anywhere;font-size:.9rem}}
th{{background:#e8e4da}}
.score{{font-size:2rem;font-weight:700}}
.eksik{{background:#fff3cd;color:#5c4400;border:1px dashed #8a6d00;border-radius:.4rem;padding:.1rem .4rem}}
.kutu{{background:#fff;border-radius:.8rem;padding:1rem;margin:.75rem 0}}
@media (max-width:40rem){{.tablo{{overflow-x:auto}}}}
</style>
</head>
<body>
<main>
<h1>Web sitesi denetim ve yenileme raporu</h1>
<p>İncelenen adres: {e(url, 300)}</p>
<div class="kutu"><h2>Yönetici özeti [{e(summary_source, 24)}]</h2><p>{e(summary_text, 1500)}</p></div>
<div class="kutu"><h2>Puan (önce / sonra)</h2>
<p class="score">{e(score_before, 5)} / 100 → {e(score_after, 5)} / 100</p>
<p>Sonraki puan, üretilen taslağa aynı deterministik denetimin uygulanmasıyla hesaplanmıştır (yayın adresi https varsayımıyla); gerçek yayın sonrası değer farklı olabilir.</p></div>
<h2>Bulgular</h2>
<div class="tablo"><table><thead><tr><th>Önem</th><th>Kategori</th><th>Bulgu</th><th>Kanıt (sayfadan)</th><th>Öneri</th><th>Puan</th><th>Durum</th></tr></thead><tbody>{rows}</tbody></table></div>
<h2>Taslakta uygulanan düzeltmeler</h2><ul>{fixes}</ul>
<h2>İşletme sahibinden gereken bilgiler</h2><ul>{needs or "<li>Yok.</li>"}</ul>
<h2>Sınırlamalar</h2><ul>{limits}</ul>
<p>Bu rapor taslaktır; hiçbir şey işletmeye gönderilmemiştir. Dış iletişim için patron onayı ve işletmenin iletişim izni gerekir.</p>
</main>
</body>
</html>
"""
    return html, {"score_before": score_before, "score_after": score_after, "fixed": [str(i["id"]) for i in fixed],
                  "still_open": [str(i["id"]) for i in still], "missing_facts": missing}


def zip_site(site_html: str, report_html: str, findings_json: dict[str, object]) -> bytes:
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as archive:
        archive.writestr("index.html", site_html)
        archive.writestr("rapor.html", report_html)
        archive.writestr("bulgular.json", json.dumps(findings_json, ensure_ascii=False, indent=2))
    return buffer.getvalue()
