"""Local production-build acceptance. No external mail or model calls.

Run against a process WITHOUT mail credentials:
python public-site/tests/browser_acceptance.py --url http://127.0.0.1:3092
"""
import argparse
import json
from playwright.sync_api import sync_playwright, expect

parser = argparse.ArgumentParser()
parser.add_argument("--url", default="http://127.0.0.1:3092")
args = parser.parse_args()
base = args.url.rstrip("/")
assert base.startswith("http://127.0.0.1:"), "Tests must use an isolated local server"

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    page = browser.new_page(viewport={"width": 1440, "height": 1000}, reduced_motion="reduce")
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    for route in ["/", "/services", "/about", "/contact", "/ai-company-os", "/yorum-asistani", "/privacy-policy", "/terms-of-service", "/data-deletion"]:
        response = page.goto(base + route, wait_until="networkidle")
        assert response.status == 200, route
        assert page.get_by_role("heading", level=1).count() == 1, route
        assert page.locator('a[href="mailto:yunusemree.sevinc@gmail.com"]').count() >= 1, route
        assert response.headers["x-content-type-options"] == "nosniff"
    page.goto(base, wait_until="networkidle")
    page.get_by_role("button", name="EN", exact=True).click()
    expect(page.locator("html")).to_have_attribute("lang", "en")
    expect(page.get_by_role("heading", level=1)).to_contain_text("A website")
    page.reload(wait_until="networkidle")
    expect(page.locator("html")).to_have_attribute("lang", "en")
    page.get_by_role("button", name="TR", exact=True).click()
    page.goto(base + "/ai-company-os", wait_until="networkidle")
    page.locator("#sim-input").fill("Web sitesi için teklif istiyorum")
    page.locator("#sim-input").press("Enter")
    expect(page.get_by_text("[Simülasyon · Satış]", exact=False)).to_be_visible()
    page.goto(base + "/contact", wait_until="networkidle")
    page.locator('button[type="submit"]').click()
    expect(page.locator("form").get_by_role("alert")).to_be_visible()
    page.locator("#c-name").fill("Yerel Kabul Testi")
    page.locator("#c-email").fill("test@example.com")
    page.locator("#c-message").fill("Bu yalnızca yerel tarayıcı kabul testidir.")
    page.get_by_role("checkbox").check()
    page.route("**/api/contact", lambda route: route.fulfill(status=503, json={"ok": False, "code": "NOT_CONFIGURED"}))
    page.locator('button[type="submit"]').click()
    expect(page.locator("form").get_by_role("alert")).to_contain_text("gönderilmedi")
    assert page.locator("#c-message").input_value(), "Failure must preserve the draft"
    page.unroute("**/api/contact")
    page.route("**/api/contact", lambda route: route.fulfill(status=200, json={"ok": True}))
    page.locator('button[type="submit"]').click()
    expect(page.get_by_role("status")).to_contain_text("iletildi")
    expect(page.locator("#c-message")).to_have_value("")
    for width in [320, 390, 768, 1440]:
        page.set_viewport_size({"width": width, "height": 900})
        for route in ["/", "/contact", "/ai-company-os"]:
            page.goto(base + route, wait_until="networkidle")
            overflow = page.evaluate("""[...document.querySelectorAll('body *')]
                .filter(e => e.getBoundingClientRect().right > innerWidth + 1)
                .slice(0, 8).map(e => ({tag:e.tagName, cls:e.className, right:e.getBoundingClientRect().right}))""")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (width, route, overflow)
    page.set_viewport_size({"width": 390, "height": 844})
    page.goto(base, wait_until="networkidle")
    page.get_by_role("button", name="Menü", exact=True).click()
    expect(page.locator("#mobile-nav")).to_be_visible()
    page.get_by_role("button", name="Kapat", exact=True).click()
    assert not errors, errors
    sitemap = page.request.get(base + "/sitemap.xml").text()
    assert "https://butikai.online/contact" in sitemap
    assert "https://butikai.vercel.app" not in sitemap
    assert page.request.get(base + "/opengraph-image").headers["content-type"].startswith("image/")
    payload = {"name": "Kabul Testi", "email": "test@example.com", "topic": "Test", "message": "Yalnızca yalıtılmış test ortamı mesajıdır.", "consent": True}
    def post(body, ip, **kwargs):
        return page.request.post(base + "/api/contact", headers={"x-real-ip": ip, "content-type": "application/json", **kwargs}, data=json.dumps(body))
    assert post({}, "invalid").status == 400
    assert post(payload, "origin", origin="https://invalid.example").status == 403
    assert page.request.post(base + "/api/contact", data="hello", headers={"content-type": "text/plain"}).status == 415
    assert post({**payload, "message": "x" * 20000}, "large").status == 413
    assert post({**payload, "website": "bot"}, "bot").status == 400
    assert post({**payload, "consent": False}, "consent").status == 400
    assert post(payload, "unconfigured").status == 503, "Test environment must have no mail credentials"
    for _ in range(5):
        assert post({}, "rate").status == 400
    assert post({}, "rate").status == 429
    browser.close()
print("PASS: 9 pages, TR/EN persistence, demo routing, form validation/failure/success UI, 12 responsive layouts, mobile menu, metadata, 8 API guards; no real email sent")
