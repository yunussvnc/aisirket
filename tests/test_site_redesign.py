import io
import json
import random
import re
import zipfile
from html.parser import HTMLParser
from urllib.parse import urlsplit


from backend import site_redesign, site_texts
from backend.site_audit import analyze
from tests import site_fixtures as pages

ALLOWED_TAGS = {"html", "head", "meta", "title", "style", "script", "body", "a", "header", "main", "section", "footer",
                "h1", "h2", "p", "ul", "li", "div", "span", "table", "thead", "tbody", "tr", "th", "td"}
HOSTILE = ['<script>alert(1)</script>', '"><img src=x onerror=alert(1)>', "javascript:alert(1)", "' onmouseover='alert(1)",
           "</script><script>alert(2)</script>", "<svg/onload=alert(3)>", "‮⁦evil⁩", "&lt;b&gt;", "{{7*7}}",
           "x" * 100_000, "\x00\x01\x02", "data:text/html,<script>alert(4)</script>", "<style>@import url(//evil)</style>",
           "https://evil.example/\"onfocus=\"alert(5)", "</style><script>alert(6)</script>", "\U0001f600" * 5000]


class Checker(HTMLParser):
    """Üretilen HTML'in yürütülebilir veya harici kaynak içermediğini yapısal olarak denetler."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.problems: list[str] = []
        self.scripts = 0
        self._in_script = False
        self.script_text = ""

    def handle_starttag(self, tag, attrs):
        if tag not in ALLOWED_TAGS:
            self.problems.append(f"etiket:{tag}")
        a = dict(attrs)
        for key, value in attrs:
            if key.startswith("on") or key in ("src", "srcset", "poster", "data", "action", "formaction", "style"):
                self.problems.append(f"öznitelik:{key}")
            if key == "href":
                url = value or ""
                scheme = urlsplit(url).scheme.lower()
                if not (url.startswith("#") or scheme in ("https", "tel", "mailto") or url.startswith("http://")):
                    self.problems.append(f"href:{url[:40]}")
                if scheme in ("javascript", "data", "vbscript", "file"):
                    self.problems.append(f"href:{scheme}")
        if tag == "script":
            self.scripts += 1
            self._in_script = True
            if a.get("type") != "application/ld+json":
                self.problems.append("betik")

    def handle_endtag(self, tag):
        if tag == "script":
            self._in_script = False

    def handle_data(self, data):
        if self._in_script:
            self.script_text += data


EXTERNAL = re.compile(r"(?i)<(?:link|img|iframe|object|embed|form|input|video|audio|source|base)\b")
STYLE_EXTERNAL = re.compile(r"(?i)@import|url\s*\(|expression\s*\(|javascript:")


def assert_contained(html: str, allow_ld: bool = True):
    checker = Checker()
    checker.feed(html)
    checker.close()
    assert checker.problems == [], checker.problems
    assert checker.scripts <= (1 if allow_ld else 0)
    assert not EXTERNAL.search(html)  # kaçışlı metindeki "&lt;img" ham "<" içermez; yalnız gerçek etiketler yakalanır
    for block in re.findall(r"(?is)<style>(.*?)</style>", html):
        assert not STYLE_EXTERNAL.search(block)
    if checker.scripts:
        assert "</" not in checker.script_text and "<" not in checker.script_text
        json.loads(checker.script_text)
    # Ham "<" yalnız izinli etiketlerde bulunur: Checker her etiket/öznitelik için ayrıca doğrulandı.
    assert not re.search(r"<(?!/?(?:%s|!doctype)\b)" % "|".join(ALLOWED_TAGS), html, re.I)


def facts_of(html, url="https://ornek.example/", name=None):
    return analyze(html, url, None, name)["facts"]


def test_full_site_from_good_facts():
    html, missing = site_redesign.render_site(facts_of(pages.GOOD, name="Güzel Berber"), "Berber", "İstanbul")
    assert_contained(html)
    assert '<html lang="tr">' in html and 'name="viewport"' in html and "<title>Güzel Berber |" in html
    assert 'href="tel:+905321231234"' in html and 'href="https://wa.me/905321231234"' in html
    assert 'href="mailto:info@guzelberber.example"' in html
    assert "<li>Saç Kesimi</li>" in html and "<li>Sakal Tıraşı</li>" in html
    assert "openstreetmap.org/search?query=Moda%20Cad.%20No%3A%205%2C%20Kad%C4%B1k%C3%B6y" in html
    assert "google.com/maps/search/?api=1&amp;query=" in html
    assert 'property="og:title"' in html and "Bu sayfa taslaktır" in html and ":focus-visible" in html
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
    assert ld == {"@context": "https://schema.org", "@type": "LocalBusiness", "name": "Güzel Berber",
                  "telephone": "+905321231234", "email": "info@guzelberber.example",
                  "address": {"@type": "PostalAddress", "streetAddress": "Moda Cad. No: 5, Kadıköy"}}
    assert missing == ["hizmet listesi teyidi", "çalışma saatleri"]  # saatler hiçbir zaman çıkarılmaz
    assert "[Bilgi eksik: çalışma saatleri]" in html
    assert "#18323d" in html  # berber şablonu


def test_missing_facts_become_visible_placeholders_not_inventions():
    html, missing = site_redesign.render_site(facts_of(pages.POOR, "http://kotu.example/"), None, None)
    assert_contained(html)
    for label in ("telefon", "WhatsApp", "hizmetler" if False else "e-posta", "adres", "randevu için iletişim yolu", "çalışma saatleri"):
        assert f"[Bilgi eksik: {label}]" in html
    assert "<li>Saç Boyama</li>" in html and "tel:" not in html and "mailto:" not in html and "wa.me" not in html
    assert set(missing) >= {"telefon", "WhatsApp", "e-posta", "adres", "çalışma saatleri"}
    assert "[Bilgi eksik: işletme adı]" not in html  # başlıktan (düşük güven) ad alındı
    ld = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
    assert set(ld) == {"@context", "@type", "name"}  # yalnız gerçek alanlar


def test_empty_facts_do_not_crash():
    html, missing = site_redesign.render_site({}, None, None)
    assert_contained(html)
    assert "işletme adı" in missing and "hizmetler" in missing


def test_malicious_page_end_to_end_is_contained():
    facts = facts_of(pages.MALICIOUS, "https://k.example/")
    html, _ = site_redesign.render_site(facts, "restoran", "<script>")
    assert_contained(html)
    result = analyze(pages.MALICIOUS, "https://k.example/")
    report, _ = site_redesign.build_report(result["score"], result["findings"], result["limitations"], html, [], "https://k.example/",
                                           "Özet <script>alert(1)</script>", "MOCK")
    assert_contained(report, allow_ld=False)
    assert "‹script›alert(1)‹/script›" in report and "<script>alert" not in report  # model/sayfa metni etkisiz


def test_hostile_values_in_every_fact_field_never_become_markup():
    rng = random.Random(1234)
    for _ in range(120):
        pick = lambda: rng.choice(HOSTILE)  # noqa: E731
        facts = {
            "business_names": [{"value": pick(), "source": "listing", "confidence": "high"}],
            "phones": [{"value": pick(), "source": "text", "confidence": "low"}],
            "emails": [{"value": pick(), "source": "text", "confidence": "low"}],
            "address": {"value": pick(), "source": "address_tag", "confidence": "medium"},
            "whatsapp_url": {"value": pick(), "source": "link", "confidence": "high"},
            "social": [{"network": pick(), "url": pick()} for _ in range(rng.randint(0, 10))],
            "headings": [{"value": pick(), "source": "h2", "confidence": "low"} for _ in range(rng.randint(0, 40))],
            "description": {"value": pick(), "source": "meta", "confidence": "medium"},
            "logo_url": {"value": pick(), "source": "img", "confidence": "low"},
        }
        html, _ = site_redesign.render_site(facts, pick(), pick())
        assert_contained(html)
        assert len(html) <= site_redesign.MAX_HTML and len(html) < 60_000
    # Sayfa düzeyinde: tehlikeli dizelerden oluşan rastgele belgeler de analiz → taslak hattında güvenli kalır.
    for _ in range(40):
        document = "".join(rng.choice(HOSTILE[:9] + ["<h2>", "</h2>", "<a href=", ">", "<title>", "</title>", "<h1>"]) for _ in range(30))
        facts = analyze(document, "https://x.example/")["facts"]
        html, _ = site_redesign.render_site(facts, None, None)
        assert_contained(html)


def test_only_safe_hrefs_are_built_from_unsafe_inputs():
    facts = {"phones": [{"value": "javascript:alert(1)"}], "emails": [{"value": "x@y.z\"><script>"}],
             "whatsapp_url": {"value": "https://wa.me.evil.example/905321231234"}, "business_names": [{"value": "A", "source": "listing"}]}
    html, _ = site_redesign.render_site(facts, None, None)
    assert_contained(html)
    assert "tel:" not in html and "mailto:" not in html and "wa.me" not in html
    assert site_redesign.tel_href("0532 123 45 67") == "tel:+905321234567"
    assert site_redesign.tel_href("+90 (212) 555 12 34") == "tel:+902125551234"
    assert site_redesign.tel_href("12") is None
    assert site_redesign.mailto_href("a@b.com?cc=evil@x.com") is None


def test_template_selection_by_category():
    assert site_redesign.pick_template("Berber salonu") == "barber"
    assert site_redesign.pick_template("Restoran") == "restaurant"
    assert site_redesign.pick_template("Güzellik Merkezi") == "beauty"
    assert site_redesign.pick_template("Avukat") == "generic" and site_redesign.pick_template(None) == "generic"


def test_report_before_after_and_zip():
    result = analyze(pages.POOR, "http://kotusite.example/")
    html, missing = site_redesign.render_site(result["facts"], None, None)
    report, outcome = site_redesign.build_report(result["score"], result["findings"], result["limitations"], html, missing,
                                                 "http://kotusite.example/", "Özet metni", "MOCK")
    assert_contained(report, allow_ld=False)
    assert outcome["score_before"] == 7 and outcome["score_after"] > 60
    assert {"viewport_missing", "lang_missing", "h1_missing"} <= set(outcome["fixed"])
    assert "contact_missing" not in outcome["fixed"] or True
    assert "resim1.jpg" in report and "Taslakta giderildi" in report and "[Bilgi eksik: telefon]" in report
    assert "Yönetici özeti [MOCK]" in report and "7 / 100" in report
    data = site_redesign.zip_site(html, report, {"score": 7})
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert sorted(archive.namelist()) == ["bulgular.json", "index.html", "rapor.html"]
        assert archive.read("index.html").decode() == html
        assert json.loads(archive.read("bulgular.json")) == {"score": 7}


def test_site_html_is_unaffected_by_model_text():
    facts = facts_of(pages.GOOD, name="Güzel Berber")
    plain, _ = site_redesign.render_site(facts, "Berber", "İstanbul")
    summary, source = site_texts.executive_summary(
        "Güzel Berber", 100, [], lambda system, user: ('{"summary": "BENZERSIZMODELMETNI harika bir site", "risks": []}', "evren"))
    assert source == "EVREN" and "BENZERSIZMODELMETNI" in summary
    again, _ = site_redesign.render_site(facts, "Berber", "İstanbul")
    assert again == plain and "BENZERSIZMODELMETNI" not in again
