const assert = require('node:assert/strict');
const fs = require('node:fs');
const http = require('node:http');
const {chromium} = require('playwright');

async function run() {
  const server = http.createServer((req, res) => {
    if (req.url === '/instagram.js') {
      res.setHeader('Content-Type', 'text/javascript');
      return res.end(fs.readFileSync('web/instagram.js'));
    }
    if (req.url === '/style.css') {
      res.setHeader('Content-Type', 'text/css');
      return res.end(fs.readFileSync('web/style.css'));
    }
    if (req.url.startsWith('/api/')) { res.writeHead(500); return res.end(); }
    res.setHeader('Content-Type', 'text/html; charset=utf-8');
    res.setHeader('Content-Security-Policy', "default-src 'self'; object-src 'none'");
    res.end('<!doctype html><html lang="tr"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="/style.css"><main><article class="glass panel"><h2>Instagram gelen kutusu</h2><p id="instagram-status" role="status"></p><div id="instagram-inbox"></div></article></main><script src="/instagram.js" defer></script></html>');
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  let browser;
  try {
    browser = await chromium.launch({executablePath: process.env.BROWSER_EXECUTABLE_PATH || undefined});
    const page = await browser.newPage();
    const errors = [];
    page.on('pageerror', error => errors.push(String(error)));
    let enabled = false, sent = false, calls = 0;
    await page.route('**/api/integrations/instagram**', async route => {
      const path = new URL(route.request().url()).pathname;
      let data;
      if (path.endsWith('/atlas')) data = {goal_id: 71};
      else if (path.endsWith('/reply')) {
        calls++; sent = true;
        assert.equal(route.request().postDataJSON().text, 'Merhaba, nasıl yardımcı olabiliriz?');
        data = {reply_status: 'sent'};
      } else if (path.endsWith('/messages')) data = [{id: 1, sender_id: '12345', text: '<img src=x onerror=alert(1)> Randevu istiyorum',
        received_at: new Date().toISOString(), reply_status: sent ? 'sent' : 'none', reply_text: sent ? 'Merhaba' : null}];
      else data = {configured: true, send_enabled: enabled, account_id: '17841441636441056'};
      await route.fulfill({json: data});
    });
    await page.goto(`http://127.0.0.1:${server.address().port}/`);
    await page.evaluate(() => document.dispatchEvent(new CustomEvent('hq:organization')));
    await page.getByText('Gönderim kapalı', {exact: false}).waitFor();
    assert.equal(await page.locator('#instagram-inbox img').count(), 0);
    assert.equal(await page.getByRole('button', {name: 'Yanıtı onayla ve gönder'}).isDisabled(), true);
    await page.getByRole('button', {name: "Atlas'a yanıt taslağı hazırlat"}).click();
    await page.getByRole('button', {name: /Atlas görevi #71/}).waitFor();
    for (const width of [390, 768, 1440]) {
      await page.setViewportSize({width, height: 900});
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true);
    }
    enabled = true;
    await page.getByRole('button', {name: 'Gelen kutusunu yenile'}).click();
    await page.getByText('Patron onayıyla yanıt açık', {exact: false}).waitFor();
    await page.getByLabel('Gönderilecek yanıt').fill('Merhaba, nasıl yardımcı olabiliriz?');
    page.once('dialog', dialog => dialog.dismiss());
    await page.getByRole('button', {name: 'Yanıtı onayla ve gönder'}).click();
    assert.equal(calls, 0);
    page.once('dialog', dialog => dialog.accept());
    await page.getByRole('button', {name: 'Yanıtı onayla ve gönder'}).click();
    await page.getByText('Yanıt durumu: Gönderildi', {exact: true}).waitFor();
    assert.equal(calls, 1);
    await page.evaluate(() => document.dispatchEvent(new CustomEvent('hq:logout')));
    assert.equal(await page.locator('#instagram-inbox').textContent(), '');
    assert.deepEqual(errors, []);
    console.log('Instagram Chromium: XSS, 3 widths, disabled send, Atlas, cancel/approve, logout passed (mock API).');
  } finally {
    if (browser) await browser.close();
    await new Promise(resolve => server.close(resolve));
  }
}
run().catch(error => {console.error(error); process.exitCode = 1;});
