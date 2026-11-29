const assert = require("node:assert/strict");
const fs = require("node:fs");
const { chromium } = require("playwright");

async function run() {
  const config = Object.fromEntries(
    fs.readFileSync(".env", "utf8").split(/\r?\n/)
      .filter((line) => line.includes("=") && !line.startsWith("#"))
      .map((line) => [line.slice(0, line.indexOf("=")), line.slice(line.indexOf("=") + 1)]),
  );
  const browser = await chromium.launch({
    executablePath: process.env.BROWSER_EXECUTABLE_PATH || undefined,
  });
  try {
    const context = await browser.newContext();
    const page = await context.newPage();
    await context.route("**/*", (route) => {
      const url = new URL(route.request().url());
      return ["127.0.0.1", "localhost"].includes(url.hostname) ? route.continue() : route.abort();
    });
    await page.goto(process.env.BASE_URL || "http://127.0.0.1:8000/");
    await page.getByRole("heading", { name: "Patron girişi" }).waitFor();
    await page.getByLabel("Kullanıcı adı").fill(config.BOSS_USERNAME || "patron");
    await page.getByLabel("Parola").fill(config.BOSS_PASSWORD);
    await page.getByRole("button", { name: "Giriş yap" }).click();
    await page.getByRole("heading", { name: "Genel Merkez" }).waitFor();
    await page.locator("#hq-office .ws[data-employee]").first().waitFor();
    assert.equal(await page.locator("#hq-office .ws[data-employee]").count(), 25);
    await page.locator('#hq-office .ws[aria-label^="Atlas"]').click();
    await page.locator("#hq-drawer").getByRole("heading", { name: "Atlas" }).waitFor();
    for (const tab of ["Görevler", "Raporlar", "Performans"]) {
      await page.locator("#hq-drawer").getByRole("tab", { name: tab }).click();
    }
    await page.getByRole("button", { name: "Profili kapat" }).click();
    await page.locator("#hq-drawer").waitFor({ state: "hidden" });
    const nav = (name) => page.locator(".rail").getByRole("button", { name }).click();
    await nav("Ekip");
    await page.getByRole("heading", { name: "Organizasyon" }).waitFor();
    assert.equal(await page.locator("#departments article").count(), 6);
    assert.equal(await page.locator("#departments li, #atlas li").count(), 25);
    await nav("Komuta");
    const instruction = "[YEREL TEST] Tarayıcı görev kontrolü " + Date.now();
    await page.getByLabel("Hedef", { exact: true }).fill(instruction);
    await page.getByRole("button", { name: "Görev oluştur" }).click();
    const goal = page.locator("#goals li").filter({ hasText: instruction });
    await goal.waitFor();
    for (let attempt = 0; attempt < 10; attempt++) {
      await page.getByRole("button", { name: "Görevleri yenile" }).click();
      await page.locator("#refresh:enabled").waitFor();
      if ((await goal.innerText()).includes("mock_review · done")) break;
      await page.waitForTimeout(300);
    }
    assert.match(await goal.innerText(), /mock_review · done/);
    assert.match(await goal.innerText(), /\[MOCK\]/);
    await goal.getByRole("button", { name: "Departman görevleri ve model kullanımı" }).click();
    await goal.getByText("Bu hedef için EVREN çağrısı kaydedilmedi.").waitFor();
    const withTimeout = async (route) => {
      const response = await route.fetch();
      const goals = await response.json();
      goals.find((item) => item.instruction === instruction).tasks[0].evren_status = "timeout";
      // Genel Merkez de /api/goals isteği yaptığı için eşzamanlı isteklerde rota tekrar işlenebilir.
      await route.fulfill({response, json: goals}).catch((error) => {
        if (!/already handled/.test(error.message)) throw error;
      });
    };
    await page.route("**/api/goals", withTimeout);
    await page.locator("#refresh").click();
    await goal.getByText("EVREN · Zaman aşımı · MOCK plana geçildi").waitFor();
    await page.unroute("**/api/goals", withTimeout, { behavior: "wait" });
    await nav("Keşif");
    const sector = "Kafe test " + Date.now();
    await page.getByLabel("Sektör").fill(sector);
    await page.getByRole("button", { name: "Örnek işletme keşfet" }).click();
    const business = page.locator("#businesses li").filter({ hasText: sector });
    await business.waitFor();
    assert.match(await business.innerText(), /Fırsat puanı 35\/100/);
    await page.getByRole("button", { name: "Örnek işletme keşfet" }).click();
    await page.getByText("0 eklendi, 1 mükerrer kayıt.").waitFor();
    assert.equal(await business.count(), 1);
    const demoUrl = await business.getByRole("link", { name: "Demo önizle" }).getAttribute("href");
    const mobile = await page.context().newPage();
    await mobile.setViewportSize({ width: 375, height: 800 });
    await mobile.goto(new URL(demoUrl, page.url()).href);
    await mobile.getByRole("heading", { name: "Dijital menü" }).waitFor();
    assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth), 375);
    await mobile.close();
    const leadName = "[YEREL TEST] Kafe " + Date.now();
    await page.locator("#business-csv").setInputFiles({
      name: "test.csv", mimeType: "text/csv",
      buffer: Buffer.from("name,category,city\n" + leadName + ",Kafe,Mersin\n"),
    });
    await page.getByRole("button", { name: "CSV içe aktar" }).click();
    await page.locator("#businesses li").filter({ hasText: leadName })
      .getByRole("button", { name: "CRM’e ekle" }).click();
    await nav("Satış");
    const lead = page.locator("#crm article").filter({ hasText: leadName });
    await lead.getByRole("button", { name: "Teklif taslağı oluştur" }).click();
    await lead.getByText(/Dijital menü/).waitFor();
    await lead.getByRole("button", { name: "Onayla" }).click();
    await page.locator("#crm section").filter({ has: page.getByRole("heading", { name: "Nitelikli" }) })
      .getByText(leadName).waitFor();
    await lead.getByRole("button", { name: "Mock görüşmeyi aç" }).click();
    await lead.getByLabel("Giden mock mesaj").fill("Mock pilot yanıtı");
    await lead.getByRole("button", { name: "Giden taslak hazırla" }).click();
    await lead.getByLabel("İletişim iznini doğruladım").check();
    await lead.getByRole("button", { name: "Mock gönderimi onayla" }).click();
    await lead.getByText(/Mock gönderim · Mock pilot yanıtı/).waitFor();
    assert.equal(await page.locator("html").getAttribute("data-theme"), "dark");
    await page.getByRole("button", { name: "Açık tema" }).click();
    assert.equal(await page.locator("html").getAttribute("data-theme"), "light");
    await page.getByRole("button", { name: "Koyu tema" }).click();
    assert.equal(await page.locator("html").getAttribute("data-theme"), "dark");
    await nav("Fırsatlar");
    const job = "[YEREL TEST] İlan " + Date.now();
    await page.getByLabel("İlan başlığı").fill(job);
    await page.getByLabel("Kaynak bağlantısı").fill("https://example.com/job/" + Date.now());
    await page.getByLabel("Gerekli beceriler, virgülle ayırın").fill("Python, SQL");
    await page.getByRole("button", { name: "Fırsatı kaydet" }).click();
    const jobRow = page.locator("#opportunities li").filter({ hasText: job });
    await jobRow.getByLabel("CV becerileri, virgülle ayırın").fill("Python");
    await jobRow.getByRole("button", { name: "Becerileri eşleştir" }).click();
    await jobRow.getByText(/50\/100/).waitFor();
    await nav("Finans");
    await page.locator("#finance").getByText(/Teklif potansiyeli/).waitFor();
    await page.getByRole("heading", { name: "Günlük token bütçeleri (UTC)" }).waitFor();
    await nav("Komuta");
    await page.getByRole("button", { name: "Acil durdur" }).click();
    await page.getByText("Operasyon durduruldu.").waitFor();
    await page.getByRole("button", { name: "Operasyonu sürdür" }).click();
    await page.getByText("Operasyon etkin.").waitFor();
    await page.getByRole("button", { name: "Çıkış yap" }).click();
    await page.getByRole("heading", { name: "Patron girişi" }).waitFor();
    console.log("Chromium smoke passed");
  } finally {
    await browser.close();
  }
}

run().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
