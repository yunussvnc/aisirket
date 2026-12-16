/**
 * /yorum-asistani kabul testi (yerel üretim derlemesine karşı).
 *
 * Kullanım:
 *   node tests/review-browser.mjs                (varsayılan: http://127.0.0.1:3092)
 *   BASE_URL=https://butikai.online node tests/review-browser.mjs
 *
 * Kontroller: HTTP 200, konsol hatası 0, yatay taşma 0, demo akışı (3 taslak,
 * Kritik/İncele/Olumlu rozetleri), Onayla / Düzenle / Yeniden üret, erken erişim
 * formu (ağ taklidiyle), fiyat paketleri, SEO sayfası ve ekran görüntüleri.
 */
import { chromium } from "playwright-core";
import { mkdir } from "node:fs/promises";
import path from "node:path";

const BASE = process.env.BASE_URL ?? "http://127.0.0.1:3092";
const OUT = path.resolve("artifacts/review-assistant");
const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 900 },
  { name: "tablet", width: 768, height: 1024 },
  { name: "mobile", width: 390, height: 844 },
];

function executablePath() {
  if (process.env.BROWSER_EXECUTABLE_PATH) return process.env.BROWSER_EXECUTABLE_PATH;
  const root = process.env.LOCALAPPDATA;
  return root ? path.join(root, "ms-playwright", "chromium-1248", "chrome-win64", "chrome.exe") : undefined;
}

const failures = [];
const check = (ok, label) => {
  if (!ok) failures.push(label);
  console.log(`${ok ? "OK  " : "FAIL"} ${label}`);
};

await mkdir(OUT, { recursive: true });
const browser = await chromium.launch({ executablePath: executablePath() });

try {
  for (const vp of VIEWPORTS) {
    const context = await browser.newContext({ viewport: { width: vp.width, height: vp.height } });
    const page = await context.newPage();
    const errors = [];
    page.on("console", (msg) => {
      if (msg.type() === "error") errors.push(msg.text());
    });
    page.on("pageerror", (err) => errors.push(String(err)));

    const response = await page.goto(`${BASE}/yorum-asistani`, { waitUntil: "networkidle", timeout: 45000 });
    check(response?.status() === 200, `${vp.name}: HTTP ${response?.status()}`);
    await page.waitForTimeout(400);

    const layout = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth,
      h1: document.querySelector("h1")?.textContent?.trim() ?? "",
      pricingCards: document.querySelectorAll("#fiyatlar article").length,
      footerLink: Array.from(document.querySelectorAll("footer a")).some((a) => a.getAttribute("href") === "/yorum-asistani"),
      canonical: document.querySelector('link[rel="canonical"]')?.getAttribute("href") ?? "",
      jsonLd: Array.from(document.querySelectorAll('script[type="application/ld+json"]')).map((s) => s.textContent ?? "").join(" "),
    }));
    check(layout.scrollWidth <= layout.innerWidth, `${vp.name}: yatay taşma yok (${layout.scrollWidth}/${layout.innerWidth})`);
    check(layout.h1.includes("Bütün yorumların tek yerde"), `${vp.name}: hero başlığı`);
    check(layout.pricingCards === 4, `${vp.name}: 4 fiyat paketi`);
    check(layout.footerLink, `${vp.name}: footer bağlantısı`);
    check(layout.canonical === "https://butikai.online/yorum-asistani", `${vp.name}: canonical`);
    check(layout.jsonLd.includes("SoftwareApplication"), `${vp.name}: JSON-LD SoftwareApplication`);

    if (vp.name === "desktop") {
      const banner = await page.locator("#demo [role=status]").first().textContent();
      check(/Demo modu|Canlı mod/.test(banner ?? ""), "mod bildirimi görünür");
      check(await page.locator("#reviews-input").inputValue().then((v) => v.includes("5 |")), "örnek yorumlar dolu");

      await page.getByRole("button", { name: /Taslakları üret/ }).click();
      await page.waitForSelector("#demo article", { timeout: 20000 });
      const cards = page.locator("#demo article");
      check((await cards.count()) === 3, "3 taslak kartı üretildi");
      const text = await page.locator("#demo").innerText();
      check(text.includes("Kritik") && text.includes("İncele") && text.includes("Olumlu"), "Kritik/İncele/Olumlu rozetleri");
      const reply1 = await page.locator("#reply-0").inputValue();
      check(reply1.length > 80, "ilk taslak cevap dolu");

      // Onayla → kopyalandı durumu
      await page.getByRole("button", { name: "Onayla", exact: true }).first().click();
      await page.waitForFunction(
        () => document.querySelector("#demo")?.innerText.includes("Onaylandı") ?? false,
        { timeout: 5000 },
      );
      check((await page.locator("#demo").innerText()).includes("Onaylandı"), "Onayla durumu");

      // Düzenle → textarea düzenlenebilir
      await page.getByRole("button", { name: "Düzenle", exact: true }).first().click();
      check(await page.locator("#reply-0").isEditable(), "Düzenle textarea açıldı");
      await page.locator("#reply-0").fill("Düzenlenmiş taslak cevap metni.");
      check((await page.locator("#reply-0").inputValue()).includes("Düzenlenmiş"), "Düzenleme kaydedildi");

      // Yeniden üret → demo cevabı geri gelir
      await page.getByRole("button", { name: /Yeniden üret/ }).first().click();
      await page.waitForFunction(() => {
        const el = document.querySelector("#reply-0");
        return el instanceof HTMLTextAreaElement && el.value.length > 80 && !el.value.includes("Düzenlenmiş");
      }, { timeout: 15000 });
      check(true, "Yeniden üret çalıştı");

      // Erken erişim formu: doğrulama + ağ taklidi
      await page.locator("#lead-email").fill("gecersiz");
      await page.locator("#erken-erisim button[type=submit]").click();
      check((await page.locator("#erken-erisim [role=alert]").innerText()).includes("Geçerli"), "e-posta doğrulaması");
      await page.route("**/api/review/lead", (route) =>
        route.fulfill({ status: 200, contentType: "application/json", body: JSON.stringify({ ok: true }) }),
      );
      await page.locator("#lead-email").fill("kabul@example.com");
      await page.locator("#lead-pain").fill("Olumsuz yorumlara cevap yazmakta zorlanıyorum.");
      await page.locator("#erken-erisim button[type=submit]").click();
      await page.waitForSelector("#erken-erisim [role=status]", { timeout: 10000 });
      check((await page.locator("#erken-erisim [role=status]").innerText()).includes("Kaydınız alındı"), "erken erişim başarı durumu");
      await page.unroute("**/api/review/lead");

      await page.screenshot({ path: path.join(OUT, "yorum-asistani-desktop.png"), fullPage: true });
      await page.locator("#demo").screenshot({ path: path.join(OUT, "demo-results-desktop.png") });

      // SEO sayfası
      const seo = await page.goto(`${BASE}/seo/yorum-asistani/kafe-google-yorumlari.html`, { waitUntil: "domcontentloaded" });
      check(seo?.status() === 200, "SEO sayfası HTTP 200");
      const seoData = await page.evaluate(() => ({
        title: document.title,
        canonical: document.querySelector('link[rel="canonical"]')?.getAttribute("href") ?? "",
        h1: document.querySelector("h1")?.textContent ?? "",
        cta: document.querySelector('a[href="/yorum-asistani#demo"]') !== null,
      }));
      check(seoData.title.includes("Kafe") && seoData.title.includes("Google Yorumları"), "SEO başlığı benzersiz");
      check(seoData.canonical.endsWith("/seo/yorum-asistani/kafe-google-yorumlari.html"), "SEO canonical");
      check(seoData.cta, "SEO ana site CTA");
    } else {
      await page.screenshot({ path: path.join(OUT, `yorum-asistani-${vp.name}.png`), fullPage: true });
    }

    check(errors.length === 0, `${vp.name}: konsol hatası yok ${errors.length ? JSON.stringify(errors.slice(0, 3)) : ""}`);
    await context.close();
  }
} finally {
  await browser.close();
}

if (failures.length) {
  console.error(`FAIL (${failures.length}):`, failures.join(" | "));
  process.exit(1);
}
console.log("PASS: Yorum Asistanı sayfası, demo akışı, form ve SEO sayfası doğrulandı.");
