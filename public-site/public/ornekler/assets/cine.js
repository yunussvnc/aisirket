/* Cinematic preview engine. Scenes paint on one fixed canvas; each site names its own transition.
   Forms only build a local text draft: nothing is sent or stored. */
(() => {
  'use strict';
  const config = JSON.parse(document.getElementById('cine-config').textContent);
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  let reduced = motion.matches;
  const canvas = document.getElementById('stage');
  const ctx = canvas.getContext('2d');
  const buffer = document.createElement('canvas');
  const bctx = buffer.getContext('2d');
  const maskCanvas = document.createElement('canvas');
  const mctx = maskCanvas.getContext('2d');
  const chapters = [...document.querySelectorAll('[data-scene]')];
  const indexButtons = [...document.querySelectorAll('.index button')];
  const steps = document.querySelector('.steps');
  const frame = document.querySelector('.frame');
  const top = document.querySelector('.top');
  const clamp = v => Math.min(1, Math.max(0, v));
  const ease = t => 1 - Math.pow(1 - t, 3);
  let W = 0, H = 0, dpr = 1, queued = false;

  // Load the first scene at once, the rest after it so the opening frame is never starved.
  const images = config.scenes.map(() => new Image());
  images.forEach(im => { im.decoding = 'async'; im.addEventListener('load', request); });
  images[0].addEventListener('load', () => images.slice(1).forEach((im, i) => { im.src = config.scenes[i + 1]; }), { once: true });
  images[0].addEventListener('error', () => images.slice(1).forEach((im, i) => { im.src = config.scenes[i + 1]; }), { once: true });
  images[0].src = config.scenes[0];
  const sceneFor = i => images[i % images.length];

  // Split headings into words for the rise-in reveal; keeps <em> intact.
  document.querySelectorAll('[data-words]').forEach(h => {
    const walk = node => [...node.childNodes].forEach(n => {
      if (n.nodeType !== 3) { walk(n); return; }
      const frag = document.createDocumentFragment();
      n.textContent.split(/(\s+)/).forEach(part => {
        if (!part.trim()) { frag.append(part); return; }
        const w = document.createElement('span'); w.className = 'word';
        const s = document.createElement('span'); s.textContent = part; w.append(s); frag.append(w);
      });
      n.replaceWith(frag);
    });
    walk(h);
    h.querySelectorAll('.word>span').forEach((s, i) => { s.style.transitionDelay = (i * 0.07) + 's'; });
  });

  function resize() {
    dpr = Math.min(devicePixelRatio || 1, 1.5);
    W = innerWidth; H = innerHeight;
    for (const c of [canvas, buffer, maskCanvas]) { c.width = Math.round(W * dpr); c.height = Math.round(H * dpr); }
    for (const c of [ctx, bctx, mctx]) c.setTransform(dpr, 0, 0, dpr, 0, 0);
    request();
  }

  function cover(target, im, scale, drift) {
    const r = Math.max(W / im.naturalWidth, H / im.naturalHeight) * scale;
    const w = im.naturalWidth * r, h = im.naturalHeight * r;
    target.drawImage(im, (W - w) / 2, (H - h) / 2 + drift, w, h);
  }

  const hash = n => { const x = Math.sin(n * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const solid = 'rgba(0,0,0,1)', clear = 'rgba(0,0,0,0)';

  function wave(p, fromTop) {
    const band = H * 0.22, amp = H * 0.035;
    const edge = fromTop ? -band + p * (H + band * 2) : H + band - p * (H + band * 2);
    mctx.beginPath();
    mctx.moveTo(0, fromTop ? 0 : H);
    for (let x = 0; x <= W + 24; x += 24) mctx.lineTo(x, edge + Math.sin(x / W * Math.PI * 3 + p * 5) * amp);
    mctx.lineTo(W, fromTop ? 0 : H);
    mctx.closePath();
    const g = fromTop ? mctx.createLinearGradient(0, edge + amp, 0, edge - band) : mctx.createLinearGradient(0, edge - amp, 0, edge + band);
    g.addColorStop(0, clear); g.addColorStop(1, solid);
    mctx.fillStyle = g; mctx.fill();
  }

  // Each mask paints alpha for how much of the next scene shows at progress p.
  const MASKS = {
    silk(p, mirror) {
      const span = W + H * 0.55, edge = 0.3 * span;
      const x = -edge + p * (span + edge * 2);
      const g = mirror ? mctx.createLinearGradient(W - x + edge, 0, W - x - edge, H * 0.55) : mctx.createLinearGradient(x - edge, 0, x + edge, H * 0.55);
      g.addColorStop(0, solid); g.addColorStop(1, clear);
      mctx.fillStyle = g; mctx.fillRect(0, 0, W, H);
    },
    'silk-r'(p) { MASKS.silk(p, true); },
    rise(p) { wave(p, false); },
    pour(p) { wave(p, true); },
    sweep(p) {
      const f = W * 0.06, x = -f + p * (W + f * 2);
      const g = mctx.createLinearGradient(x - f, 0, x + f, 0);
      g.addColorStop(0, solid); g.addColorStop(1, clear);
      mctx.fillStyle = g; mctx.fillRect(0, 0, W, H);
    },
    iris(p) {
      const R = Math.hypot(W, H) * 0.62, r = p * R * 1.25, f = R * 0.22;
      const g = mctx.createRadialGradient(W / 2, H * 0.52, Math.max(0, r - f), W / 2, H * 0.52, Math.max(1, r));
      g.addColorStop(0, solid); g.addColorStop(1, clear);
      mctx.fillStyle = g; mctx.fillRect(0, 0, W, H);
    },
    veil(p) {
      const R = Math.hypot(W, H) * 1.15, r = p * R * 1.2, f = R * 0.35;
      const g = mctx.createRadialGradient(W * 0.08, H * 1.02, Math.max(0, r - f), W * 0.08, H * 1.02, Math.max(1, r));
      g.addColorStop(0, solid); g.addColorStop(1, clear);
      mctx.fillStyle = g; mctx.fillRect(0, 0, W, H);
    },
    blinds(p) {
      const n = 7, h = H / n;
      mctx.fillStyle = solid;
      for (let i = 0; i < n; i++) {
        const q = ease(clamp(p * 1.7 - i * 0.7 / (n - 1)));
        mctx.fillRect(0, i * h + h * (1 - q) / 2, W, h * q + 0.5);
      }
    },
    tiles(p) {
      const cols = W > 700 ? 8 : 4, size = W / cols, rows = Math.ceil(H / size);
      mctx.fillStyle = solid;
      for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) {
        const start = 0.08 * (c + r) / (cols + rows) + hash(r * 31 + c) * 0.55;
        const q = clamp((p - start) / 0.3);
        if (!q) continue;
        mctx.globalAlpha = q;
        const inset = (1 - q) * size * 0.18;
        mctx.fillRect(c * size + inset, r * size + inset, size - inset * 2 + 0.5, size - inset * 2 + 0.5);
      }
      mctx.globalAlpha = 1;
    },
  };
  const mask = MASKS[config.transition] || MASKS.silk;

  function transition(next, p) {
    mctx.clearRect(0, 0, W, H);
    mask(p);
    bctx.globalCompositeOperation = 'source-over';
    bctx.clearRect(0, 0, W, H);
    cover(bctx, next, 1.12, 24);
    bctx.globalCompositeOperation = 'destination-in';
    bctx.save(); bctx.setTransform(1, 0, 0, 1, 0, 0); bctx.drawImage(maskCanvas, 0, 0); bctx.restore();
    ctx.save(); ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.drawImage(buffer, 0, 0); ctx.restore();
    if (config.transition === 'sweep' && p > 0 && p < 1) {
      // A thin light edge travels with the sweep.
      const f = W * 0.06, x = -f + p * (W + f * 2);
      const g = ctx.createLinearGradient(x - 40, 0, x + 40, 0);
      g.addColorStop(0, 'rgba(255,255,255,0)'); g.addColorStop(0.5, 'rgba(255,255,255,0.22)'); g.addColorStop(1, 'rgba(255,255,255,0)');
      ctx.fillStyle = g; ctx.fillRect(x - 40, 0, 80, H);
    }
  }

  function state() {
    const mid = H * 0.62;
    let active = 0;
    chapters.forEach((c, i) => { if (c.getBoundingClientRect().top < mid) active = i; });
    const p = clamp((mid - chapters[active].getBoundingClientRect().top) / (H * 0.55));
    const next = chapters[active + 1];
    const wipe = next ? clamp((H * 0.92 - next.getBoundingClientRect().top) / (H * 0.55)) : 0;
    return { active, p, wipe };
  }

  function draw() {
    queued = false;
    const { active, p, wipe } = state();
    const e = reduced ? 1 : ease(p);
    const current = sceneFor(active);
    ctx.clearRect(0, 0, W, H);
    if (current.naturalWidth) cover(ctx, current, reduced ? 1.02 : 1.12 - 0.08 * e, reduced ? 0 : (1 - e) * 24);
    const upcoming = active + 1 < chapters.length ? sceneFor(active + 1) : null;
    if (!reduced && wipe > 0 && upcoming && upcoming.naturalWidth) transition(upcoming, ease(wipe));
    // Focus pull: soft on arrival, sharp once settled, softening again while the next scene comes in.
    const blur = reduced ? 0 : Math.max((1 - e) * 12, wipe * 5);
    canvas.style.filter = blur > 0.2 ? `blur(${blur.toFixed(1)}px) saturate(${(0.86 + 0.14 * e).toFixed(2)})` : 'none';
    canvas.dataset.scene = String(active);
    top.classList.toggle('solid', scrollY > H * 0.4);
    indexButtons.forEach((b, i) => b.setAttribute('aria-current', String(i === active)));
    if (steps) steps.style.setProperty('--p', clamp((H * 0.95 - steps.getBoundingClientRect().top) / (H * 0.6)).toFixed(3));
    const max = document.documentElement.scrollHeight - H;
    if (frame) frame.style.setProperty('--read', max > 0 ? clamp(scrollY / max).toFixed(4) : '0');
  }
  function request() { if (!queued) { queued = true; requestAnimationFrame(draw); } }

  addEventListener('scroll', request, { passive: true });
  addEventListener('resize', resize);
  motion.addEventListener('change', () => { reduced = motion.matches; request(); });
  resize();

  const io = new IntersectionObserver(entries => entries.forEach(entry => {
    if (entry.isIntersecting) { entry.target.classList.add('in'); io.unobserve(entry.target); }
  }), { threshold: 0.15 });
  document.querySelectorAll('.chapter .inner, .reveal').forEach(el => io.observe(el));
  requestAnimationFrame(() => document.body.classList.add('ready'));

  const go = el => el.scrollIntoView({ behavior: reduced ? 'auto' : 'smooth' });
  indexButtons.forEach(b => b.addEventListener('click', () => go(chapters[Number(b.dataset.go)])));

  // Menu filters (restaurant).
  document.querySelectorAll('[data-filter]').forEach(button => button.addEventListener('click', () => {
    document.querySelectorAll('[data-filter]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
    document.querySelectorAll('[data-group]').forEach(row => { row.hidden = button.dataset.filter !== 'all' && row.dataset.group !== button.dataset.filter; });
  }));

  const form = document.getElementById('request-form');
  const subject = form.elements.subject;
  document.querySelectorAll('[data-subject]').forEach(button => button.addEventListener('click', () => {
    subject.value = button.dataset.subject;
    if (button.dataset.detail && button.dataset.detail !== button.dataset.subject) form.elements.note.value = 'İlgilendiğim başlık: ' + button.dataset.detail;
    go(document.getElementById('talep'));
    subject.focus({ preventScroll: true });
  }));

  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Europe/Istanbul', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
  const today = ['year', 'month', 'day'].map(t => parts.find(x => x.type === t).value).join('-');
  form.querySelectorAll('input[type=date]').forEach(input => { input.min = today; });
  const day = form.elements.day;
  const departure = form.elements.departure;
  function checkRange() {
    if (!departure) return;
    departure.setCustomValidity(departure.value && day.value && departure.value <= day.value ? 'Çıkış günü giriş gününden sonra olmalı.' : '');
  }
  if (departure) {
    day.addEventListener('change', () => { departure.min = day.value || today; checkRange(); });
    departure.addEventListener('input', checkRange);
    departure.addEventListener('change', checkRange);
  }
  // Validation runs in the submit handler so a stale range error never blocks a corrected submit.
  form.noValidate = true;
  const output = document.getElementById('draft-out');
  const status = document.getElementById('form-status');
  const whatsapp = document.getElementById('whatsapp-link');
  const longDate = value => new Intl.DateTimeFormat('tr-TR', { dateStyle: 'long' }).format(new Date(value + 'T12:00:00+03:00'));
  form.addEventListener('submit', event => {
    event.preventDefault();
    checkRange();
    if (!form.reportValidity()) return;
    const data = new FormData(form);
    const lines = [config.draftTitle, config.subjectLabel + ': ' + data.get('subject')];
    const name = String(data.get('name') || '').trim().slice(0, 100);
    if (name) lines.push('Ad: ' + name);
    if (data.get('day')) lines.push((departure ? 'Giriş: ' : 'Tercih edilen gün: ') + longDate(data.get('day')));
    if (data.get('departure')) lines.push('Çıkış: ' + longDate(data.get('departure')));
    if (data.get('guests')) lines.push('Katılım: ' + data.get('guests'));
    const note = String(data.get('note') || '').trim().slice(0, 600);
    if (note) lines.push('Not: ' + note);
    lines.push(config.draftFooter);
    output.value = lines.join('\n');
    document.getElementById('draft').hidden = false;
    if (whatsapp) whatsapp.href = whatsapp.dataset.base + '?text=' + encodeURIComponent(output.value);
    status.textContent = 'Taslak hazır. Bilgiler yalnızca bu sayfada; hiçbir yere gönderilmedi.';
    output.focus({ preventScroll: true });
  });
  document.getElementById('copy-draft').addEventListener('click', async () => {
    try { await navigator.clipboard.writeText(output.value); status.textContent = 'Taslak kopyalandı. Mesaj gönderilmedi.'; }
    catch { output.focus(); output.select(); status.textContent = 'Metni seçip kopyalayabilirsiniz. Mesaj gönderilmedi.'; }
  });
})();
