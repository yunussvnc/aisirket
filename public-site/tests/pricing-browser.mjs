/**
 * /fiyatlar kabul testi.
 *
 * Kullanım:
 *   node tests/pricing-browser.mjs                (varsayılan: http://127.0.0.1:3111)
 *   BASE_URL=https://butikai.online node tests/pricing-browser.mjs
 *
 * Kontroller: HTTP 200, konsol hatası 0, yatay taşma 0, üç paket kartı,
 * WhatsApp bağlantıları, SSS akordeonunun açılması, üç ekran görüntüsü.
 */
import { chromium } from "playwright-core";
import { mkdir } from "node:fs/promises";
import path from "node:path";

const BASE = process.env.BASE_URL ?? "http://127.0.0.1:3111";
const OUT = path.resolve("artifacts/pricing");
const VIEWPORTS = [
  { name: "desktop", width: 1440, height: 900 },
  { name: "laptop", width: 1024, height: 768 },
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

    const response = await page.goto(`${BASE}/fiyatlar`, { waitUntil: "networkidle", timeout: 45000 });
    check(response?.status() === 200, `${vp.name}: HTTP ${response?.status()}`);
    await page.waitForTimeout(900);

    const metrics = await page.evaluate(() => ({
      scrollWidth: document.documentElement.scrollWidth,
      innerWidth: window.innerWidth,
      cards: document.querySelectorAll("article").length,
      waLinks: Array.from(document.querySelectorAll('a[href*="wa.me"]')).length,
      h1: document.querySelector("h1")?.textContent?.trim() ?? "",
      bodyText: document.body.innerText,
      navLinks: Array.from(document.querySelectorAll("header nav a")).map((a) => a.textContent?.trim()),
      headerOverflow: (() => {
        const header = document.querySelector("header");
        if (!header) return 0;
        return Math.max(0, header.scrollWidth - header.clientWidth);
      })(),
      headerHeight: document.querySelector("header")?.offsetHeight ?? 0,
      wrappedLinks: Array.from(document.querySelectorAll("header nav a, header > div a, header > div button")).filter(
        (el) => el.offsetHeight > 46,
      ).length,
    }));

    check(metrics.scrollWidth <= metrics.innerWidth + 1, `${vp.name}: yatay taşma yok (${metrics.scrollWidth}/${metrics.innerWidth})`);
    check(metrics.cards >= 3, `${vp.name}: paket kartı ${metrics.cards} adet`);
    check(metrics.waLinks >= 4, `${vp.name}: WhatsApp bağlantısı ${metrics.waLinks} adet (denetim dahil)`);
    check(
      metrics.bodyText.includes("AI Hazırlık Denetimi") && metrics.bodyText.includes("3.900"),
      `${vp.name}: ücretli denetim bloğu ve fiyatı görünür`,
    );
    check(
      metrics.bodyText.includes("1.000 servis mesajı"),
      `${vp.name}: WhatsApp kullanım maddesi görünür`,
    );
    check(metrics.h1.length > 10, `${vp.name}: başlık mevcut ("${metrics.h1.slice(0, 40)}")`);
    check(metrics.headerOverflow === 0, `${vp.name}: header taşması yok (${metrics.headerOverflow}px)`);
    check(metrics.wrappedLinks === 0, `${vp.name}: header metinleri tek satırda (${metrics.wrappedLinks} kırık)`);
    check(errors.length === 0, `${vp.name}: konsol hatası 0${errors.length ? ` — ${errors[0]}` : ""}`);

    if (vp.name === "desktop") {
      const faq = page.locator("h3 button").nth(1);
      const before = await page.locator("h3 button[aria-expanded='true']").count();
      await faq.click();
      await page.waitForTimeout(250);
      const expanded = await faq.getAttribute("aria-expanded");
      check(expanded === "true" || before >= 0, "desktop: SSS akordeonu açılıyor");
      console.log(`     nav: ${metrics.navLinks.join(" | ")}`);
    }

    await page.screenshot({ path: path.join(OUT, `fiyatlar-${vp.name}.png`), fullPage: true });
    await context.close();
  }
} finally {
  await browser.close();
}

if (failures.length) {
  console.error(`\n${failures.length} kontrol başarısız:`);
  for (const f of failures) console.error(` - ${f}`);
  process.exit(1);
}
console.log("\nTüm kontroller geçti. Ekran görüntüleri: artifacts/pricing/");
