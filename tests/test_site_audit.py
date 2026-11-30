import json

import pytest

from backend.site_audit import MAX_EVIDENCE, analyze, whatsapp_url
from tests import site_fixtures as pages


def ids(result):
    return [item["id"] for item in result["findings"]]


def by_id(result, finding_id):
    return next(item for item in result["findings"] if item["id"] == finding_id)


def test_good_site_has_no_findings_and_full_score():
    result = analyze(pages.GOOD, "https://guzelberber.example/")
    assert result["score"] == 100 and result["findings"] == [] and result["limited"] is False
    assert {"https", "viewport", "contact", "whatsapp", "maps", "jsonld"} <= {item["id"] for item in result["passed"]}


def test_good_site_facts_are_extracted_exactly():
    facts = analyze(pages.GOOD, "https://guzelberber.example/", listing_name="Güzel Berber (liste)")["facts"]
    assert facts["business_names"][0] == {"value": "Güzel Berber (liste)", "source": "listing", "confidence": "high"}
    assert {"value": "Güzel Berber", "source": "json-ld", "confidence": "high"} in facts["business_names"]
    assert facts["phones"][0] == {"value": "+905321231234", "source": "tel_link", "confidence": "high"}
    assert [item["source"] for item in facts["phones"]] == ["tel_link", "json-ld"]  # metindeki aynı numara tekrarlanmaz
    assert facts["emails"] == [{"value": "info@guzelberber.example", "source": "mailto_link", "confidence": "high"}]
    assert facts["address"] == {"value": "Moda Cad. No: 5, Kadıköy", "source": "json-ld", "confidence": "high"}
    assert facts["whatsapp_url"]["value"] == "https://wa.me/905321231234"
    assert facts["social"] == [{"network": "instagram", "url": "https://www.instagram.com/guzelberber"}]  # paylaşım yok
    assert [item["value"] for item in facts["services"]] == ["Saç Kesimi", "Sakal Tıraşı", "Cilt Bakımı"]  # "İletişim" elendi
    assert facts["logo_url"]["value"] == "https://guzelberber.example/logo.png"  # yalnız kayıt; kopyalanmaz
    assert facts["description"]["value"].startswith("Kadıköy'de saç kesimi")


def test_poor_site_findings_and_evidence_are_exact():
    result = analyze(pages.POOR, "http://kotusite.example/")
    assert result["score"] == 7
    assert ids(result) == [
        "https_missing", "viewport_missing", "contact_missing", "description_missing", "lang_missing", "outdated_markup",
        "h1_missing", "whatsapp_missing", "booking_missing", "images_alt", "title_length", "og_missing", "canonical_missing",
        "jsonld_missing", "favicon_missing", "address_missing", "hours_missing", "maps_missing", "social_missing"]
    assert by_id(result, "https_missing")["evidence"] == "Son adres: http://kotusite.example/"
    assert by_id(result, "images_alt")["evidence"] == "2/3 görselde alt yok; örnek: resim1.jpg"
    assert by_id(result, "outdated_markup")["evidence"] == "1 yerleşim tablosu, 1 font etiketi, 1 marquee/blink, 1 center etiketi"
    assert by_id(result, "title_length")["evidence"] == "8 karakter: Anasayfa"
    assert by_id(result, "viewport_missing")["severity"] == "high" and by_id(result, "viewport_missing")["points"] == 12
    for item in result["findings"]:
        assert set(item) == {"id", "severity", "category", "title", "evidence", "recommendation", "points"}
        assert len(item["evidence"]) <= MAX_EVIDENCE and item["recommendation"] and item["title"]
    order = [item["severity"] for item in result["findings"]]
    assert order == sorted(order, key=("high", "medium", "low").index)


def test_poor_site_facts_do_not_invent_anything():
    facts = analyze(pages.POOR, "http://kotusite.example/")["facts"]
    assert facts["phones"] == [] and facts["emails"] == [] and facts["address"] is None
    assert facts["whatsapp_url"] is None and facts["social"] == [] and facts["logo_url"] is None
    assert [item["value"] for item in facts["services"]] == ["Saç Boyama"]
    assert facts["description"] is None


def test_js_only_shell_is_reported_as_limited():
    result = analyze(pages.JS_ONLY, "https://kafe.example/")
    assert result["limited"] is True
    js = by_id(result, "js_only")
    assert js["title"] == "İçerik betikle yükleniyor, analiz sınırlı" and js["points"] == 0
    assert "kök öğe: root" in js["evidence"]
    # İçeriğe bağlı kontroller değerlendirilmez; yanlış "iletişim yok" bulgusu üretilmez.
    assert not {"contact_missing", "h1_missing", "whatsapp_missing", "booking_missing", "images_alt"} & set(ids(result))
    assert "İçerik betikle yükleniyor, analiz sınırlı." in result["limitations"]
    assert result["facts"]["phones"] == [] and result["facts"]["services"] == []


def test_malicious_page_is_contained_as_plain_text():
    result = analyze(pages.MALICIOUS, "https://k.example/")
    # Sabit öneri metinleri kod örneği içerir; sayfadan gelen her şey (kanıt + olgular) işaretlemesizdir.
    blob = json.dumps([[item["evidence"] for item in result["findings"]], result["facts"]], ensure_ascii=False)
    assert "<" not in blob and ">" not in blob  # işaretleme taşınmaz
    assert "‮" not in blob  # çift yönlü geçersiz kılma karakteri atılır
    facts = result["facts"]
    assert facts["social"] == []  # tırnaklı/enjekte bağlantı reddedilir
    assert facts["whatsapp_url"]["value"] == "https://wa.me/905321231234"  # whatsapp:// de wa.me'ye indirgenir
    assert all(not item["value"].startswith("javascript") for item in facts["phones"] + facts["emails"])
    assert [item["value"] for item in facts["phones"]] == ["0532 123 45 67"]
    assert "phone_not_clickable" in ids(result)  # tel:javascript:... tel bağlantısı sayılmadı


def test_whatsapp_url_normalisation():
    assert whatsapp_url("https://wa.me/905321231234") == "https://wa.me/905321231234"
    assert whatsapp_url("https://wa.me/+905321231234?text=Merhaba") == "https://wa.me/905321231234"
    assert whatsapp_url("https://api.whatsapp.com/send?phone=905321231234&text=x") == "https://wa.me/905321231234"
    assert whatsapp_url("whatsapp://send?phone=905321231234") == "https://wa.me/905321231234"
    assert whatsapp_url("https://wa.me/message/ABCDEF123456") == "https://wa.me/message/ABCDEF123456"
    for bad in ("https://wa.me.evil.example/905321231234", "https://evil.example/wa.me/905321231234", "javascript:alert(1)",
                "https://chat.whatsapp.com/ABCDEFG", "https://wa.me/abc", "https://wa.me/123"):
        assert whatsapp_url(bad) is None


@pytest.mark.parametrize("html,expected", [
    ('<meta name="robots" content="noindex, nofollow"><title>Yeterince uzun bir sayfa başlığı</title>', "noindex"),
    ('<meta name="viewport" content="width=1024">', "viewport_fixed"),
    ('<meta name="viewport" content="width=device-width, user-scalable=no">', "viewport_zoom"),
    ("<h1>A</h1><h1>B</h1>", "h1_multiple"),
    ('<object data="oynat.swf" type="application/x-shockwave-flash"></object>', "flash_embed"),
    ("<p>yazı</p>" + "<script src=a.js></script>" * 30, "many_resources"),
    ("<p>" + "a" * 320_000 + "</p>", "page_weight"),
    ("<p>bilgi (at) ornek (nokta) com ve ad[at]ornek.com</p>", "email_obfuscated"),
    ('<a href="/cdn-cgi/l/email-protection" data-cfemail="abc">e</a>', "email_obfuscated"),
])
def test_individual_checks(html, expected):
    assert expected in ids(analyze(f"<html lang=tr>{html}", "https://a.example/"))


def test_booking_and_social_signals_have_no_false_positives():
    with_form = analyze('<html lang=tr><body><form action="/x"><input name=ad></form></body></html>', "https://a.example/")
    assert "booking_missing" not in ids(with_form)
    widget = analyze('<html lang=tr><body><a href="https://calendly.com/biz">Tıkla</a></body></html>', "https://a.example/")
    assert "booking_missing" not in ids(widget)
    share_only = analyze('<html lang=tr><body><a href="https://twitter.com/intent/tweet?url=x">t</a>'
                         '<a href="https://facebook.com/">f</a></body></html>', "https://a.example/")
    assert "social_missing" in ids(share_only)  # paylaşım bağlantısı ve kök sayfa profil sayılmaz


def test_hostile_inputs_do_not_break_or_blow_up():
    for html in ("", "<", "<<<>>>", "<title>" * 5000, "<table>" * 5000, "<h2>" + "x" * 1_000_000, "\x00" * 100,
                 "<a href=" + "x" * 100_000 + ">", "<img " * 20_000):
        result = analyze(html, "https://a.example/")
        assert 0 <= result["score"] <= 100
        assert all(len(item["evidence"]) <= MAX_EVIDENCE for item in result["findings"])
    result = analyze("<h2>" + "x" * 5000 + "</h2>" * 1, "https://a.example/")
    assert all(len(item["value"]) <= 80 for item in result["facts"]["services"])


def test_services_are_limited_and_deduplicated():
    heads = "".join(f"<h2>Hizmet {index % 20}</h2>" for index in range(40))
    services = analyze(f"<html lang=tr>{heads}</html>", "https://a.example/")["facts"]["services"]
    assert len(services) == 12 and len({item["value"] for item in services}) == 12


def test_phone_patterns_and_no_false_phone_from_other_numbers():
    page = ("<html lang=tr><p>Tel: (0212) 555 12 34 | Cep: +90 532 111 22 33 | Fiyat: 12345 TL | Sipariş no 99887766554433</p>"
            "</html>")
    phones = [item["value"] for item in analyze(page, "https://a.example/")["facts"]["phones"]]
    assert any("555 12 34" in value for value in phones) and any("532 111 22 33" in value for value in phones)
    assert len(phones) == 2
