/**
 * /trafik rapor sayfası kabul testi.
 *
 * Kullanım:
 *   KEY=<METRICS_KEY> BASE_URL=http://127.0.0.1:3113 node tests/trafik-browser.mjs
 *
 * Kontroller: anahtarsız/yanlış anahtar 404, doğru anahtarla 200, noindex başlığı,
 * konsol hatası 0, masaüstü ve mobilde yatay taşma 0, KPI kartları, günlük grafik,
 * kaynak dağılımı (Google/Instagram/direkt), cihaz dağılımı, huni ve saatlik grafik.
 */
import { chromium } from "playwright-core";
import path from "node:path";

const BASE = process.env.BASE_URL ?? "http://127.0.0.1:3113";
const KEY = process.env.KEY;
if (!KEY) {
  console.log("KEY tanımlı değil; test atlandı.");
  process.exit(0);
}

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

const browser = await chromium.launch({ executablePath: executablePath() });
try {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 1000 } });
  const page = await ctx.newPage();

  const noKey = await page.goto(`${BASE}/trafik`, { waitUntil: "domcontentloaded" });
  check(noKey?.status() === 404, `anahtarsız 404 (${noKey?.status()})`);

  const wrong = await page.goto(`${BASE}/trafik?key=yanlis`, { waitUntil: "domcontentloaded" });
  check(wrong?.status() === 404, `yanlış anahtar 404 (${wrong?.status()})`);

  // Kaynak/cihaz kırılımı ve grafiklerin çizildiğini doğrulamak için örnek olaylar üret.
  await page.request.post(`${BASE}/api/track`, { data: { t: "pv", p: "/__test", ref: "google", dev: "mobile" } });
  await page.request.post(`${BASE}/api/track`, { data: { t: "pv", p: "/__test", ref: "instagram", dev: "desktop" } });
  await page.request.post(`${BASE}/api/track`, { data: { t: "cta", plan: "vitrin", p: "/fiyatlar", ref: "google" } });

  const errors = [];
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("pageerror", (e) => errors.push(String(e)));

  const ok = await page.goto(`${BASE}/trafik?key=${KEY}&gun=7`, { waitUntil: "networkidle", timeout: 45000 });
  check(ok?.status() === 200, `doğru anahtar 200 (${ok?.status()})`);
  check((await ok?.headerValue("x-robots-tag"))?.includes("noindex") ?? false, "X-Robots-Tag noindex");

  await page.waitForTimeout(600);
  const m = await page.evaluate(() => {
    const text = document.body.innerText;
    const lower = text.toLocaleLowerCase("tr-TR");
    return {
      overflow: document.documentElement.scrollWidth - window.innerWidth,
      kpis: document.querySelectorAll("[data-kpi]").length,
      dailyDots: document.querySelectorAll('[data-chart="daily"] circle').length,
      dailyDotsVisible: [...document.querySelectorAll('[data-chart="daily"] circle')].some((el) => el.getBoundingClientRect().width > 0),
      sourceSegments: document.querySelectorAll('[data-chart="sources"] circle[stroke-dasharray]').length,
      deviceSegments: document.querySelectorAll('[data-chart="devices"] div[title]').length,
      funnelSteps: document.querySelectorAll('[data-chart="funnel"] > div').length,
      hourBars: document.querySelectorAll('[data-chart="hours"] div[title]').length,
      hasGoogle: text.includes("Google / arama"),
      hasInstagram: text.includes("Instagram"),
      hasMobile: lower.includes("mobil"),
      hasFunnel: text.includes("Dönüşüm hunisi"),
      hasHourly: text.includes("Saatlik dağılım"),
    };
  });
  check(m.overflow <= 1, `yatay taşma yok (${m.overflow})`);
  check(m.kpis >= 5, `KPI kartı ${m.kpis} adet`);
  check(m.dailyDots >= 1 && m.dailyDotsVisible, `günlük grafik noktaları görünür (${m.dailyDots})`);
  check(m.sourceSegments >= 2, `kaynak dağılımı dilimleri ${m.sourceSegments} adet`);
  check(m.deviceSegments >= 1, `cihaz dağılımı bölümleri ${m.deviceSegments} adet`);
  check(m.funnelSteps >= 4, `dönüşüm hunisi adımları ${m.funnelSteps} adet`);
  check(m.hourBars === 24, `saatlik grafik 24 çubuk (${m.hourBars})`);
  check(m.hasGoogle && m.hasInstagram, "kaynak etiketleri görünür (Google / Instagram)");
  check(m.hasMobile, "cihaz etiketi görünür (Mobil)");
  check(m.hasFunnel && m.hasHourly, "huni ve saatlik bölüm başlıkları görünür");

  // Mobil genişlikte taşma kontrolü.
  await page.setViewportSize({ width: 390, height: 844 });
  await page.waitForTimeout(400);
  const mobile = await page.evaluate(() => ({
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    kpis: document.querySelectorAll("[data-kpi]").length,
  }));
  check(mobile.overflow <= 1, `mobilde yatay taşma yok (${mobile.overflow})`);
  check(mobile.kpis >= 5, `mobilde KPI kartları görünür (${mobile.kpis})`);

  check(errors.length === 0, `konsol hatası 0${errors.length ? ` — ${errors[0]}` : ""}`);

  await ctx.close();
} finally {
  await browser.close();
}

if (failures.length) {
  console.error(`\n${failures.length} kontrol başarısız:`);
  for (const f of failures) console.error(` - ${f}`);
  process.exit(1);
}
console.log("\nTüm kontroller geçti.");
