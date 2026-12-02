async (page) => {
  const assert = (ok, message) => { if (!ok) throw new Error(message); };
  const errors = [];
  page.on('pageerror', error => errors.push(String(error)));
  const results = [];
  const kinds = ['restaurant','barber','beauty','dental','veterinary','wholesale','clinic','generic'];
  for (const kind of [...kinds, ...kinds.map(kind => 'site-' + kind)]) {
    await page.goto('http://127.0.0.1:8765/' + kind + '.html');
    for (const width of [360,768,1440]) {
      await page.setViewportSize({width,height:900});
      const layout = await page.evaluate(() => ({overflow:document.documentElement.scrollWidth > innerWidth, h1:document.querySelectorAll('h1').length}));
      assert(!layout.overflow && layout.h1 === 1, kind + ' layout at ' + width);
      const broken = await page.locator('a[href^="#"]').evaluateAll(links => links.filter(link => link.hash && !document.getElementById(decodeURIComponent(link.hash.slice(1)))) .map(link => link.hash));
      assert(broken.length === 0, kind + ' broken anchors: ' + broken);
    }
    if (kind.startsWith('site-')) { results.push(kind + ': responsive and anchors OK'); continue; }
    await page.setViewportSize({width:360,height:900});
    await page.locator('#slots button').first().click();
    await page.locator('#client-name').fill('<img src=x onerror=alert(1)>');
    await page.locator('#client-phone').fill('invalid');
    await page.locator('#book').click();
    assert(await page.locator('#appointment-count').innerText() === '0', 'Invalid phone accepted');
    await page.locator('#client-phone').fill('0555 000 00 00');
    await page.locator('#book').click();
    assert(await page.locator('#appointment-count').innerText() === '1', 'Form did not create booking');
    assert(await page.locator('#appointments img').count() === 0, 'Unsafe name became markup');
    assert(await page.locator('#slots button').first().isDisabled(), 'Booked slot remained free');
    await page.getByRole('button',{name:'Saati değiştir',exact:true}).click();
    await page.locator('#slots button').nth(1).click();
    await page.getByRole('button',{name:'Değişikliği kaydet',exact:true}).click();
    assert(await page.locator('#appointment-count').innerText() === '1', 'Reschedule duplicated booking');
    assert(!await page.locator('#slots button').first().isDisabled(), 'Reschedule did not release old slot');
    await page.getByRole('button',{name:'Talebi iptal et',exact:true}).click();
    assert(await page.locator('#appointment-count').innerText() === '0', 'Cancel failed');
    await page.locator('#chat-actions button').first().click();
    await page.locator('#chat-actions button').first().click();
    await page.locator('#chat-actions button').first().click();
    await page.locator('#chat-input').fill('Deniz Örnek');
    await page.locator('#chat-input').press('Enter');
    await page.locator('#chat-input').fill('0555 000 00 00');
    await page.locator('#chat-send').click();
    await page.getByRole('button',{name:'Örnek talebi onayla',exact:true}).click();
    assert(await page.locator('#appointment-count').innerText() === '1', 'WhatsApp flow did not complete');
    assert(await page.locator('#slots button').first().isDisabled(), 'Chat and form do not share availability');
    assert((await page.locator('#messages').innerText()).includes('Gerçek randevu veya WhatsApp mesajı oluşturulmadı'), 'Simulation disclosure missing');
    await page.getByRole('button',{name:'Yeni konuşma',exact:true}).click();
    await page.locator('#chat-actions button').first().click();
    await page.locator('#chat-actions button').first().click();
    const competingTime = await page.locator('#chat-actions button').first().innerText();
    await page.locator('#chat-actions button').first().click();
    await page.locator('#slots button').filter({hasText:competingTime}).click();
    await page.locator('#client-name').fill('Başka Talep');
    await page.locator('#book').click();
    await page.locator('#chat-input').fill('Geç Onay');
    await page.locator('#chat-input').press('Enter');
    await page.locator('#chat-input').fill('0555 000 00 00');
    await page.locator('#chat-send').click();
    await page.getByRole('button',{name:'Örnek talebi onayla',exact:true}).click();
    assert(await page.locator('#appointment-count').innerText() === '2', 'Late confirmation double-booked slot');
    assert((await page.locator('#messages').innerText()).includes('Seçtiğiniz saat az önce alındı'), 'Late conflict not explained');
    if (kind === 'restaurant') {
      await page.getByRole('button',{name:'Tatlı',exact:true}).click();
      assert(await page.locator('[data-menu-group]:visible').count() === 2, 'Menu category failed');
      await page.getByRole('button',{name:'Tümü',exact:true}).click();
      assert(await page.locator('[data-menu-group]:visible').count() === 6, 'Menu reset failed');
    }
    await page.getByRole('button',{name:'Demoyu sıfırla',exact:true}).click();
    assert(await page.locator('#appointment-count').innerText() === '0', 'Reset failed');
    results.push(kind + ': form, validation, XSS, conflict, reschedule, cancel, WhatsApp, reset OK');
  }
  assert(errors.length === 0, errors.join('\n'));
  return results;
}
