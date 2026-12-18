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
    // Konsol hataları (girişten önceki beklenen 401 hariç) testi başarısız kılar.
    const consoleErrors = [];
    const collect = (target) => {
      target.on("console", (message) => { if (message.type() === "error" && !/401 \(Unauthorized\)/.test(message.text())) consoleErrors.push(message.text()); });
      target.on("pageerror", (error) => consoleErrors.push(String(error)));
    };
    collect(page);
    const shotsDir = process.env.SHOTS_DIR;
    if (shotsDir) fs.mkdirSync(shotsDir, { recursive: true });
    const shot = async (target, name) => { if (shotsDir) await target.screenshot({ path: `${shotsDir}/${name}.png` }); };
    const isOffice = (response) => new URL(response.url()).pathname === "/api/workforce/office" && response.ok();
    await context.route("**/*", (route) => {
      const url = new URL(route.request().url());
      return ["127.0.0.1", "localhost"].includes(url.hostname) ? route.continue() : route.abort();
    });
    await page.goto(process.env.BASE_URL || "http://127.0.0.1:8000/");
    await page.getByRole("heading", { name: "Patron girişi" }).waitFor();
    await page.getByLabel("Kullanıcı adı").fill(config.BOSS_USERNAME || "patron");
    await page.getByLabel("Parola").fill(config.BOSS_PASSWORD);
    const firstOffice = page.waitForResponse(isOffice);
    await page.getByRole("button", { name: "Giriş yap" }).click();
    await page.getByRole("heading", { name: "Genel Merkez" }).waitFor();
    await firstOffice;
    await page.locator("#hq-office .ws[data-employee]").first().waitFor();
    assert.equal(await page.locator("#hq-office .ws[data-employee]").count(), 29);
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
    assert.equal(await page.locator("#departments article").count(), 7);
    assert.equal(await page.locator("#departments li, #atlas li").count(), 29);
    await nav("Komuta");
    const instruction = "[YEREL TEST] Tarayıcı görev kontrolü " + Date.now();
    // Panelde eski (MOCK) görev oluşturan form yoktur; geçmiş kayıt listesi için kayıt API ile eklenir.
    assert.equal(await page.locator("#instruction, #submit-goal").count(), 0);
    assert.equal(await page.locator("#wf-goal-form").count(), 1);
    await page.evaluate(async (text) => {
      const response = await fetch("/api/goals", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ instruction: text }) });
      if (!response.ok) throw new Error("legacy goal");
    }, instruction);
    await page.getByRole("button", { name: "Geçmişi yenile" }).click();
    const goal = page.locator("#goals li").filter({ hasText: instruction });
    await goal.waitFor();
    for (let attempt = 0; attempt < 10; attempt++) {
      await page.getByRole("button", { name: "Geçmişi yenile" }).click();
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
    await mobile.getByRole("heading", { name: "Güzel bir sofraya yer açın." }).waitFor();
    await mobile.locator("#slots button").first().waitFor();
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
    // ---- Faz 10: kişiye özel ajan durumları, otonom hedef, toplantı, zamanlama ----
    await page.setViewportSize({ width: 1600, height: 1000 });
    await nav("Komuta");
    const kadikoy = "Kadıköy'deki güzellik salonlarına WhatsApp asistanı, randevu otomasyonu ve web sitesi hizmeti satmak için müşteri araştırma ve teklif hazırlama planı oluştur.";
    // Yeniden çalıştırmalarda başlangıç durumu: Elif ve İrem pasif olmalı (yalnız test hazırlığı).
    await page.evaluate(async () => {
      for (const agent of await (await fetch("/api/workforce/agents")).json()) {
        if (["Elif", "İrem"].includes(agent.name) && agent.active) {
          await fetch(`/api/workforce/agents/${agent.employee_id}/active`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ active: false }) });
        }
      }
    });
    await page.getByLabel("Atlas’a hedef", { exact: true }).fill(kadikoy);
    await page.getByRole("button", { name: "Atlas’a hedef ver", exact: true }).click();
    const detail = page.locator("#wf-goal-detail");
    const refreshUntil = async (predicate, what) => {
      for (let attempt = 0; attempt < 40; attempt++) {
        await page.getByRole("button", { name: "Listeyi yenile" }).locator("visible=true").first().click();
        await page.locator("#hq-sync").getByText(/Canlı/).waitFor();
        await page.waitForTimeout(200);
        if (await predicate()) return;
        await page.waitForTimeout(400);
      }
      throw new Error("Zaman aşımı: " + what);
    };
    await detail.getByRole("heading", { name: /Kadıköy/ }).waitFor();
    await refreshUntil(async () => (await detail.innerText()).includes("Personel bekliyor"), "personel bekleyen iş öğeleri");
    assert.ok(await detail.locator(".wf-item").count() >= 3);
    assert.match(await detail.innerText(), /Plan kaynağı/);
    // Etkin olmayan çalışan için kısayol: aynı departmandan pasif bir çalışanın çekmecesi açılır.
    await detail.getByRole("button", { name: /Çalışanı etkinleştir/ }).first().click();
    await page.locator("#hq-drawer").getByRole("tab", { name: "Hafıza" }).waitFor();
    await page.getByRole("button", { name: "Profili kapat" }).click();
    await page.locator("#hq-drawer").waitFor({ state: "hidden" });
    // Elif ve İrem'i ofisten aç ve patron onayıyla etkinleştir.
    await nav("Genel Merkez");
    const activate = async (name) => {
      await page.locator(`#hq-office .ws[aria-label^="${name}"]`).click();
      const drawer = page.locator("#hq-drawer");
      await drawer.getByRole("heading", { name }).waitFor();
      await drawer.getByRole("button", { name: "Etkinleştir", exact: true }).click();
      await page.getByRole("button", { name: "Evet, etkinleştir", exact: true }).click();
      await page.locator("#wf-toast").getByText(`${name} etkinleştirildi.`).waitFor();
      await drawer.getByRole("button", { name: "Pasifleştir", exact: true }).waitFor();
      if (name === "Elif") {
        await shot(page, "drawer-profil");
        await drawer.getByRole("tab", { name: "Hafıza" }).click();
        const rule = "Müşteri adı olmadan fiyat konuşulmaz. " + Date.now();
        await drawer.getByLabel("İçerik (en çok 1000 karakter)").fill(rule);
        await drawer.getByRole("button", { name: "Hafızaya ekle" }).click();
        await drawer.getByText(rule).waitFor();
        await drawer.getByText("Doğrulanmış", { exact: true }).first().waitFor();
        await drawer.getByLabel("Tür").selectOption("customer_fact");
        await drawer.getByLabel("İçerik (en çok 1000 karakter)").fill("Rıza olmadan eklenmemeli");
        await drawer.getByRole("button", { name: "Hafızaya ekle" }).click();
        await page.locator("#status").getByText(/rıza/i).waitFor();
        await shot(page, "drawer-hafiza");
        await drawer.getByRole("tab", { name: "Performans" }).click();
        await drawer.getByText("Başarı oranı").waitFor();
        await drawer.getByRole("tab", { name: "Profil" }).click();
        await drawer.getByLabel("Model tercihi (provider:model, boş = varsayılan)").fill("tanimsiz-model");
        await drawer.getByRole("button", { name: "Modeli kaydet" }).click();
        await page.locator("#status").getByText(/.+/).waitFor();
      }
      await page.getByRole("button", { name: "Profili kapat" }).click();
      await drawer.waitFor({ state: "hidden" });
    };
    await activate("Elif");
    await activate("İrem");
    // Ofis durumu /api/workforce/office anlık görüntüsünden gelir: DOM durum sınıfları yanıtla eşleşir.
    const stateClass = { working: "state-work", queued: "state-queue", waiting_dependency: "state-assigned", idle: "state-idle", inactive: "state-off", emergency_stop: "state-halt" };
    const [officeResponse] = await Promise.all([page.waitForResponse(isOffice), page.evaluate(() => window.HQ.refresh())]);
    const office = await officeResponse.json();
    assert.equal(office.employees.length, 29);
    for (const row of office.employees) {
      const cls = await page.locator(`#hq-office .ws[data-employee="${row.employee_id}"]`).getAttribute("class");
      assert.ok(cls.split(" ").includes(stateClass[row.state]), `${row.name}: ${row.state} beklenirken sınıf ${cls}`);
      assert.equal(cls.split(" ").includes("in-meeting"), row.in_meeting);
    }
    assert.notEqual(office.employees.find((row) => row.name === "Elif").state, "inactive");
    assert.notEqual(office.employees.find((row) => row.name === "İrem").state, "inactive");
    await page.locator("#hq-kpis").getByText("Onay bekleyen").waitFor();
    // Bağımlı işler Elif/İrem'e atandıktan sonra hedef onay bekler ve MOCK uyarısı raporda görünür.
    await nav("Komuta");
    await detail.getByRole("heading", { name: /Kadıköy/ }).waitFor();
    await refreshUntil(async () => (await detail.innerText()).includes("Onay bekliyor"), "onay bekleyen hedef");
    const report = detail.locator(".wf-report");
    await report.waitFor();
    assert.match(await report.innerText(), /MOCK UYARISI/);
    assert.match(await detail.innerText(), /MOCK · doğrulanmamış/);
    assert.equal(await detail.getByText("Personel bekliyor").count(), 0);
    await page.locator("#wf-goals-panel").scrollIntoViewIfNeeded();
    await shot(page, "komuta-onay");
    await report.scrollIntoViewIfNeeded();
    await shot(page, "komuta-rapor");
    await detail.getByRole("button", { name: "Onayla", exact: true }).click();
    await page.getByRole("button", { name: "Evet, onayı ver", exact: true }).click();
    await detail.getByText("Onaylandı", { exact: true }).first().waitFor();
    // Planlı işler varsayılan kapalıdır; elle çalıştırmak zamanlamayı açmaz.
    const schedules = page.locator("#wf-schedules > li");
    await schedules.first().waitFor();
    assert.equal(await schedules.count(), 6);
    assert.equal(await page.locator("#wf-schedules .pill").filter({ hasText: /^Açık$/ }).count(), 0);
    // Aynı UTC dakikasında ikinci elle çalıştırma 409 verir; hızlı yeniden çalıştırmada bir sonraki dakikayı bekle.
    const minuteKey = () => "manual-" + new Date().toISOString().slice(0, 16).replace(/[-T:]/g, "");
    const lastKey = await page.evaluate(async () => ((await (await fetch("/api/workforce/schedules/morning_report/runs")).json())[0] || {}).period_key);
    if (lastKey === minuteKey()) await page.waitForTimeout(61000 - (Date.now() % 60000));
    const morning = page.locator('#wf-schedules li[data-kind="morning_report"]');
    await morning.getByRole("button", { name: /şimdi çalıştır/ }).click();
    await page.getByRole("button", { name: "Evet, şimdi çalıştır", exact: true }).click();
    await morning.getByText("Oluşturuldu").first().waitFor();
    await morning.getByText("Rapor", { exact: true }).first().waitFor();
    assert.equal(await page.locator("#wf-schedules .pill").filter({ hasText: /^Açık$/ }).count(), 0);
    // Toplantı: oluştur, görüşmeleri ve patron kararını gör.
    await nav("Toplantı");
    await page.getByRole("heading", { name: "Toplantılar", level: 1 }).waitFor();
    const topic = "Yerel test toplantısı " + Date.now();
    await page.locator("#meeting-form").getByLabel("Konu").fill(topic);
    await page.locator("#meeting-form").getByLabel("Gündem maddeleri (her satıra bir madde, en çok 8)").fill("Hedef değerlendirmesi\nBütçe");
    await page.locator("#meeting-form").getByLabel("Tur sayısı").selectOption("1");
    await page.locator("#meeting-participants").getByLabel(/^Atlas/).check();
    await page.getByRole("button", { name: "Toplantı oluştur" }).click();
    const meetingDetail = page.locator("#meeting-detail");
    await meetingDetail.getByRole("heading", { name: new RegExp(topic) }).waitFor();
    await refreshUntil(async () => (await meetingDetail.innerText()).includes("Tamamlandı"), "tamamlanan toplantı");
    await meetingDetail.getByText("Tur 1", { exact: true }).first().waitFor();
    await meetingDetail.getByText("MOCK · doğrulanmamış").first().waitFor();
    await shot(page, "toplanti");
    await meetingDetail.getByRole("button", { name: /Kararı onayla/ }).first().click();
    await page.getByRole("button", { name: "Evet, onayla", exact: true }).click();
    await meetingDetail.getByText("Onaylandı", { exact: true }).first().waitFor();
    // Mobil: yatay kaydırma yok, çekmece açılabiliyor.
    const phone = await context.newPage();
    collect(phone);
    await phone.setViewportSize({ width: 390, height: 844 });
    // Onaylar sayfası: gerçek taslak üretimi araç/ağ gerektirdiğinden liste yanıtı, uzun gövdeli ve tüm düğme
    // durumlarını içeren kartlarla taklit edilir (yalnız yerleşim denetimi).
    const longBody = `${"Merhaba, web sitenizi inceledik ve şunları gördük. ".repeat(50)}

${"u".repeat(120)}

Yunus Sevinç
Sevinç Web

Bu mesajı almak istemiyorsanız 'İSTEMİYORUM' yazarak yanıtlayın.`;
    const fakeItem = (extra) => ({
      id: "x", kind: "email", title: "Örnek", summary: longBody.replace(/\s+/g, " ").slice(0, 170), body: longBody,
      meta: [], note: null, effect: "Onaylarsan e-posta gönderime hazırlanır.", actions: ["approve", "reject"],
      status: "awaiting_approval", ...extra,
    });
    const category = (key, label, pending, items, queued = [], queuedLabel = null, queuedNote = null) => ({
      key, label, short_label: label, description: `${label} kategorisi açıklaması: neyi onayladığını ve onaylarsan ne olacağını anlatır.`,
      pending, items, queued, queued_label: queuedLabel, queued_note: queuedNote,
    });
    const fakeApprovals = {
      generated_at: new Date().toISOString(), total: 8,
      categories: [
        category("email", "E-posta", 2, [
          fakeItem({id: "outreach-1", kind: "email", outreach_id: 1, channel: "email", title: "Çok Uzun İsimli Örnek İşletme Lokantası ve Pastanesi adresine e-posta",
            to: "cok.uzun.bir.adres.musteri@ornek-alan-adi.example", recipient_source: "site", subject: "Web sitesi hakkında kısa bir not ".repeat(4),
            meta: ["Atlas satış hattı", "Onay bekliyor"], actions: ["approve", "reject", "edit"]}),
          fakeItem({id: "outreach-4", kind: "email", outreach_id: 4, channel: "email", status: "unknown", title: "Örnek İşletme adresine e-posta · sonuç belirsiz",
            to: "info@ornek.example", meta: ["Atlas satış hattı", "Sonuç belirsiz"], actions: ["resolve_sent", "resolve_not_sent"],
            effect: "Gönderim sonucu belirsiz. E-postanı 'Gönderilmiş' klasöründe kontrol et."}),
        ], [
          fakeItem({id: "outreach-2", kind: "email", outreach_id: 2, channel: "email", status: "approved", queued_kind: "auto", title: "Örnek İşletme adresine e-posta",
            to: "info@ornek.example", subject: "Atlas onaylı konu", meta: ["Atlas satış hattı", "Atlas onayladı", "Gönderim sırasında"],
            effect: "Onay gerekmiyor: Atlas onayladı. Hafta içi 11:30–17:00 arasında otomatik gönderilecek. İstemiyorsan reddedebilirsin.", actions: ["reject"]}),
          fakeItem({id: "outreach-3", kind: "email", outreach_id: 3, channel: "email", status: "approved", queued_kind: "manual", title: "Örnek İşletme adresine e-posta",
            to: "info@ornek.example", subject: "Patron onaylı konu", meta: ["Elle hazırlandı", "Sen onayladın", "Gönderime hazır"],
            effect: "Onaylandı. Göndermek için 'Gönder' düğmesine bas; e-posta hemen yollanır.", actions: ["send", "reject"]}),
        ], "Gönderim sırasında bekleyen e-postalar", "Onay gerekmiyor: Atlas'ın onayladıkları hafta içi 11:30–17:00 arasında otomatik gider."),
        category("whatsapp", "WhatsApp", 1, [
          fakeItem({id: "outreach-5", kind: "whatsapp", outreach_id: 5, channel: "whatsapp", title: "Çok Uzun İsimli Örnek İşletme Lokantası ve Pastanesi için WhatsApp mesajı",
            to: "+905321234567", recipient_source: "kayıt", meta: ["2. dokunuş · hatırlatma", "Atlas günlük paketi", "Onay bekliyor"],
            note: "Numara işletme kaydından; WhatsApp hesabı olduğu doğrulanmadı. Göndermeden önce kontrol et.",
            effect: "Onaylarsan mesaj gönderime hazırlanır; 'WhatsApp'ta aç' bağlantısıyla kendi telefonundan gönderirsin.", actions: ["approve", "reject", "edit"]}),
        ], [
          fakeItem({id: "outreach-6", kind: "whatsapp", outreach_id: 6, channel: "whatsapp", status: "approved", queued_kind: "whatsapp", title: "Örnek İşletme için WhatsApp mesajı",
            to: "+905321234567", whatsapp_url: `https://wa.me/905321234567?text=${"x".repeat(300)}`,
            meta: ["İlk mesaj", "Atlas günlük paketi", "Onaylandı", "Gönderilmeyi bekliyor"],
            effect: "Onaylandı. 'WhatsApp'ta aç' ile mesajı kendi telefonundan gönder, ardından 'Gönderdim' işaretle.", actions: ["open_whatsapp", "mark_sent", "reject"]}),
        ], "Onaylanmış, gönderilmeyi bekleyen WhatsApp mesajları", "Onaylandı. 'WhatsApp'ta aç' ile kendi telefonundan gönder, ardından 'Gönderdim' işaretle."),
        category("report", "Atlas raporları", 1, [
          fakeItem({id: "report-1", kind: "report", goal_id: 1, title: "Günlük müşteri araştırması raporu", reference: "#1",
            instruction: "Günlük potansiyel müşteri araştırması yap ve raporla.", body: `## Özet\n**3 aday** bulundu.\n\n${longBody}`,
            meta: ["Hedef #1", "Atlas", "3 iş"], effect: "Onaylarsan bu rapor kabul edilir. Dışarıya mesaj gönderilmez, müşteriye bir şey gitmez.", actions: ["approve", "reject"]}),
        ]),
        category("proposal", "Teklifler", 1, [
          fakeItem({id: "proposal-1", kind: "proposal", proposal_id: 1, lead_id: 1, title: "Çok Uzun İsimli Örnek İşletme için teklif",
            price_text: "5.000 ₺", meta: ["Teklif #1", "5.000 ₺", "İstanbul"], effect: "Onaylarsan teklif onaylanır ve aday 'Nitelikli' aşamasına geçer. Teklif müşteriye otomatik gönderilmez.", actions: ["approve", "reject"]}),
        ]),
        category("social", "Sosyal medya", 1, [
          fakeItem({id: "social-1", kind: "social", post_id: 1, asset_id: 1, media_type: "IMAGE", title: "Instagram gönderisi onayı",
            scheduled_at: new Date(Date.now() + 86400000).toISOString(), meta: ["Gönderi #1", "Yapay zekâ içeriği"],
            effect: "Onaylarsan bu gönderi Instagram'da planlanan saatte yayımlanır.", actions: ["approve", "cancel"]}),
        ]),
        category("tool", "Araç çağrıları", 1, [
          fakeItem({id: "tool-1", kind: "tool", tool_call_id: 1, title: "Atlas · web.search aracı", summary: "{\"query\": \"kafe\"}", body: "{\n  \"query\": \"kafe\"\n}",
            meta: ["Çağrı #1", "Okuma"], effect: "Onay yalnız kararı kaydeder. Dış işlem entegrasyonu bağlı olmadığı için hiçbir mesaj, satın alma veya yayın yapılmaz.", actions: ["approve", "reject"]}),
        ]),
        category("decision", "Toplantı kararları", 1, [
          fakeItem({id: "decision-1", kind: "decision", meeting_id: 1, decision_id: 1, title: "Toplantı kararı onayı", body: "Bütçe artırılsın mı?",
            meta: ["Toplantı #1", "Haftalık değerlendirme"], effect: "Karar bir kez verilir ve geri alınamaz. Onaylanan karar hiçbir iş öğesi, mesaj veya dış işlem oluşturmaz.", actions: ["approve", "reject"]}),
        ]),
      ],
    };
    const tinyPng = Buffer.from("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==", "base64");
    await phone.route("**/api/social/assets/**", (route) => route.fulfill({status: 200, contentType: "image/png", body: tinyPng}));
    await phone.route("**/api/approvals", (route) => route.request().method() !== "GET" ? route.continue() : route.fulfill({json: fakeApprovals}));
    await phone.goto(new URL("/", page.url()).href);
    await phone.locator("#hq-office .ws[data-employee]").first().waitFor();
    await phone.evaluate(() => { location.hash = "satis"; });
    await phone.locator("#outreach-summary .outreach-chip").first().waitFor();
    assert.ok(await phone.locator("#outreach-summary .outreach-chip").count() >= 3);
    for (const view of ["merkez", "komuta", "onaylar", "toplanti", "finans", "satis", "ekip"]) {
      if (view === "onaylar") {
        await phone.evaluate(() => { location.hash = "onaylar"; });
        await phone.locator("#appr-tabs .appr-tab").first().waitFor();
        assert.equal(await phone.locator("#appr-tabs .appr-tab").count(), 7);
        assert.ok(await phone.locator("#appr-body .appr-card").count() >= 1);
        for (const key of ["email", "whatsapp", "report", "proposal", "social", "tool", "decision"]) {
          await phone.locator(`#appr-tab-${key}`).click();
          await phone.waitForTimeout(100);
          assert.ok(await phone.locator("#appr-body .appr-card").count() >= 1, `${key} kartı yok`);
          assert.ok(await phone.evaluate(() => document.documentElement.scrollWidth) <= 390, `onaylar/${key} 390 px genişlikte yatay kaydırma yapıyor`);
        }
        await phone.locator("#appr-tab-whatsapp").click();
        await phone.waitForTimeout(100);
        await phone.locator("#appr-body .appr-card").first().scrollIntoViewIfNeeded();
        await shot(phone, "mobil-onaylar-kart");
      }
      await phone.evaluate((name) => { location.hash = name; }, view);
      await phone.waitForTimeout(250);
      assert.ok(await phone.evaluate(() => document.documentElement.scrollWidth) <= 390, `${view} 390 px genişlikte yatay kaydırma yapıyor`);
      await shot(phone, "mobil-" + view);
    }
    await phone.evaluate(() => { location.hash = "merkez"; });
    await phone.locator('#hq-office .ws[aria-label^="Atlas"]').dispatchEvent("click");
    await phone.locator("#hq-drawer").getByRole("tab", { name: "Mesajlar" }).waitFor();
    assert.ok(await phone.evaluate(() => document.documentElement.scrollWidth) <= 390);
    await shot(phone, "mobil-cekmece");
    await phone.close();
    await nav("Genel Merkez");
    await page.waitForTimeout(300);
    await shot(page, "genel-merkez");
    await nav("Komuta");
    await page.getByRole("button", { name: "Acil durdur" }).click();
    await page.getByText("Operasyon durduruldu.").waitFor();
    await page.getByRole("button", { name: "Operasyonu sürdür" }).click();
    await page.getByText("Operasyon etkin.").waitFor();
    await page.getByRole("button", { name: "Çıkış yap" }).click();
    await page.getByRole("heading", { name: "Patron girişi" }).waitFor();
    // Tek beklenen hata: bilerek gönderilen geçersiz model tercihi API'den 422 döndü.
    assert.deepEqual(consoleErrors.filter((text) => !/status of 422/.test(text)), []);
    assert.equal(consoleErrors.filter((text) => /status of 422/.test(text)).length, 1);
    console.log("Chromium smoke passed");
  } finally {
    await browser.close();
  }
}

run().catch((error) => {
  console.error(error.message);
  process.exitCode = 1;
});
