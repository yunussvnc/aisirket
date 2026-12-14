/**
 * /trafik rapor sayfası kabul testi.
 *
 * Kullanım:
 *   KEY=<METRICS_KEY> BASE_URL=http://127.0.0.1:3113 node tests/trafik-browser.mjs
 *
 * Kontroller: anahtarsız/yanlış anahtar 404, doğru anahtarla 200, noindex başlığı,
 * konsol hatası 0, yatay taşma 0, KPI kartları ve grafik çubuğu görünür.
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

  // Grafik çubuklarının çizildiğini doğrulamak için bir görüntüleme kaydı üret.
  await page.request.post(`${BASE}/api/track`, { data: { t: "pv", p: "/__test" } });

  const errors = [];
  page.on("console", (m) => {
    if (m.type() === "error") errors.push(m.text());
  });
  page.on("pageerror", (e) => errors.push(String(e)));

  const ok = await page.goto(`${BASE}/trafik?key=${KEY}&gun=7`, { waitUntil: "networkidle", timeout: 45000 });
  check(ok?.status() === 200, `doğru anahtar 200 (${ok?.status()})`);
  check((await ok?.headerValue("x-robots-tag"))?.includes("noindex") ?? false, "X-Robots-Tag noindex");

  await page.waitForTimeout(800);
  const m = await page.evaluate(() => ({
    overflow: document.documentElement.scrollWidth - window.innerWidth,
    kpis: document.querySelectorAll("section.grid > div").length,
    bars: document.querySelectorAll("[title*='görüntüleme']").length,
    barHeight: (() => {
      const el = document.querySelector("[title*='görüntüleme']");
      return el ? el.getBoundingClientRect().height : 0;
    })(),
  }));
  check(m.overflow <= 1, `yatay taşma yok (${m.overflow})`);
  check(m.kpis >= 4, `KPI kartı ${m.kpis} adet`);
  check(m.bars >= 1 && m.barHeight > 0, `günlük grafik çubukları görünür (${Math.round(m.barHeight)}px)`);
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
