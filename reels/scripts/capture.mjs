/**
 * Capture smooth 390x844 mobile walkthrough clips from live butikai.online pages
 * using system Chrome (CDP) + ffmpeg. Zero Playwright download, zero personal data,
 * zero form submissions.
 *
 * Usage:
 *   node scripts/capture.mjs
 *   CAPTURE_BASE_URL=http://127.0.0.1:3099 node scripts/capture.mjs
 */
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REELS_DIR = path.resolve(__dirname, "..");
const OUT_DIR = path.join(REELS_DIR, "public", "captures");
const BASE = (process.env.CAPTURE_BASE_URL || "https://butikai.online").replace(/\/+$/, "");
const CAPTURE_FPS = 15;
const OUTPUT_FPS = 30;
const CHROME_PATH =
  process.env.CHROME_PATH || "C:/Program Files/Google/Chrome/Application/chrome.exe";

fs.mkdirSync(OUT_DIR, { recursive: true });
const tmpBase = process.env.TEMP || os.tmpdir();
const profile = fs.mkdtempSync(path.join(tmpBase, "butikai-reels-cap-"));
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const easeInOut = (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2);

const chrome = spawn(
  CHROME_PATH,
  [
    "--headless=new",
    "--disable-gpu",
    "--no-first-run",
    "--no-default-browser-check",
    "--hide-scrollbars",
    "--remote-debugging-port=0",
    `--user-data-dir=${profile}`,
    "about:blank",
  ],
  { windowsHide: true, stdio: ["ignore", "ignore", "pipe"] },
);

let stderr = "";
chrome.stderr.on("data", (b) => {
  stderr += b.toString();
});

let ws;
let reqId = 0;
const pending = new Map();

function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const id = ++reqId;
    const timer = setTimeout(() => {
      pending.delete(id);
      reject(new Error(`CDP timeout: ${method}`));
    }, 30000);
    pending.set(id, { resolve, reject, timer });
    ws.send(JSON.stringify({ id, method, params }));
  });
}

async function evalJs(expression) {
  const res = await send("Runtime.evaluate", {
    expression,
    awaitPromise: true,
    returnByValue: true,
  });
  if (res.exceptionDetails) {
    throw new Error(
      `Eval error: ${res.exceptionDetails.exception?.description || res.exceptionDetails.text}`,
    );
  }
  return res.result?.value;
}

async function waitForPage(urlPath) {
  const fullUrl = `${BASE}${urlPath}`;
  await send("Page.navigate", { url: fullUrl });
  for (let i = 0; i < 200; i++) {
    const ready = await evalJs(
      `document.readyState === 'complete' && location.href.startsWith(${JSON.stringify(BASE)})`,
    );
    if (ready) {
      await evalJs(
        `Promise.race([document.fonts.ready, new Promise(r => setTimeout(r, 2500))]).then(() => true)`,
      );
      await evalJs(`new Promise(done => {
        const c = document.getElementById('stage') || document.querySelector('[data-testid=stage]');
        if (!c) { done(true); return; }
        const t0 = Date.now();
        (function poll() {
          let ok = false;
          try { const d = c.getContext('2d').getImageData(c.width >> 1, c.height >> 1, 1, 1).data; ok = d[3] > 0; } catch {}
          if (ok || Date.now() - t0 > 6000) done(ok);
          else setTimeout(poll, 120);
        })();
      })`);
      await pause(700);
      return;
    }
    await pause(120);
  }
  throw new Error(`Timed out loading ${fullUrl}`);
}

class ClipRecorder {
  constructor(filename) {
    this.outPath = path.join(OUT_DIR, filename);
    this.ff = spawn(
      "ffmpeg",
      [
        "-y",
        "-f",
        "image2pipe",
        "-vcodec",
        "mjpeg",
        "-framerate",
        String(CAPTURE_FPS),
        "-i",
        "pipe:0",
        "-vf",
        `fps=${OUTPUT_FPS},scale=780:1688:flags=lanczos`,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "18",
        "-preset",
        "medium",
        "-movflags",
        "+faststart",
        "-an",
        this.outPath,
      ],
      { windowsHide: true, stdio: ["pipe", "ignore", "pipe"] },
    );
    this.ffErr = "";
    this.ff.stderr.on("data", (d) => {
      this.ffErr += d.toString();
    });
    this.frames = 0;
  }

  async snap() {
    const { data } = await send("Page.captureScreenshot", {
      format: "jpeg",
      quality: 92,
    });
    const buf = Buffer.from(data, "base64");
    if (!this.ff.stdin.write(buf)) {
      await new Promise((r) => this.ff.stdin.once("drain", r));
    }
    this.frames++;
  }

  async hold(seconds) {
    const n = Math.max(1, Math.round(seconds * CAPTURE_FPS));
    for (let i = 0; i < n; i++) {
      await this.snap();
    }
  }

  async smoothScrollTo(targetY, seconds) {
    const startY = Number(await evalJs("window.scrollY")) || 0;
    const maxY = Number(
      await evalJs("Math.max(0, document.documentElement.scrollHeight - window.innerHeight)"),
    );
    const destY = Math.min(maxY, Math.max(0, targetY));
    const n = Math.max(2, Math.round(seconds * CAPTURE_FPS));
    for (let i = 1; i <= n; i++) {
      const y = Math.round(startY + (destY - startY) * easeInOut(i / n));
      await evalJs(`window.scrollTo({ top: ${y}, behavior: 'instant' }); true`);
      await pause(18);
      await this.snap();
    }
  }

  async smoothScrollToSelector(selector, seconds, offset = -24) {
    const targetY = await evalJs(`(() => {
      const el = document.querySelector(${JSON.stringify(selector)});
      if (!el) return window.scrollY;
      return Math.max(0, window.scrollY + el.getBoundingClientRect().top + ${offset});
    })()`);
    await this.smoothScrollTo(Number(targetY) || 0, seconds);
  }

  async finish() {
    this.ff.stdin.end();
    const code = await new Promise((resolve) => this.ff.on("close", resolve));
    if (code !== 0) {
      throw new Error(`ffmpeg failed (${code}) for ${this.outPath}: ${this.ffErr.slice(-500)}`);
    }
    const stat = fs.statSync(this.outPath);
    console.log(
      `CAPTURED ${path.basename(this.outPath)} | ${this.frames} src frames (${(
        this.frames / CAPTURE_FPS
      ).toFixed(1)}s) | ${(stat.size / 1024).toFixed(0)} KB`,
    );
  }
}

async function clickDemoPreset(index) {
  return evalJs(`(() => {
    const buttons = [...document.querySelectorAll('main button')].filter(b => {
      const txt = (b.textContent || '').trim();
      const r = b.getBoundingClientRect();
      return r.width > 60 && r.height >= 32 && txt.length > 4 && !/sıfırla|reset|teklif|iletişim|tr|en/i.test(txt);
    });
    const btn = buttons[${index}];
    if (!btn) return false;
    btn.scrollIntoView({ block: 'center', behavior: 'instant' });
    btn.click();
    return true;
  })()`);
}

async function run() {
  let port;
  for (let i = 0; i < 120; i++) {
    const f = path.join(profile, "DevToolsActivePort");
    if (fs.existsSync(f)) {
      port = fs.readFileSync(f, "utf8").split("\n")[0];
      break;
    }
    if (chrome.exitCode !== null) {
      throw new Error(`Chrome exited early: ${stderr.slice(-800)}`);
    }
    await pause(100);
  }
  if (!port) throw new Error("Chrome CDP port not found");

  const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  ws = new WebSocket(pages.find((p) => p.type === "page").webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve, { once: true });
    ws.addEventListener("error", reject, { once: true });
  });
  ws.addEventListener("message", (ev) => {
    const m = JSON.parse(ev.data);
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id);
      pending.delete(m.id);
      clearTimeout(p.timer);
      if (m.error) p.reject(new Error(JSON.stringify(m.error)));
      else p.resolve(m.result);
    }
  });

  await send("Page.enable");
  await send("Runtime.enable");
  await send("Emulation.setDeviceMetricsOverride", {
    width: 390,
    height: 844,
    deviceScaleFactor: 2,
    mobile: true,
  });
  await send("Emulation.setEmulatedMedia", {
    features: [{ name: "prefers-reduced-motion", value: "no-preference" }],
  });

  console.log(`Capturing from ${BASE} at 390x844 @2x...`);

  // 1. Home + /ornekler gallery (for tanitim)
  {
    const rec = new ClipRecorder("home-ornekler.mp4");
    await waitForPage("/");
    await rec.hold(1.0);
    await rec.smoothScrollTo(920, 2.2);
    await rec.hold(0.6);
    await waitForPage("/ornekler");
    await rec.hold(0.8);
    await rec.smoothScrollTo(1150, 2.6);
    await rec.hold(0.6);
    await rec.finish();
  }

  // 2. WhatsApp assistant demo (for tanitim & kafe-restoran)
  {
    const rec = new ClipRecorder("whatsapp-demo.mp4");
    await waitForPage("/hizmetler/whatsapp-temsilci");
    await rec.hold(0.9);
    await rec.smoothScrollTo(260, 1.4);
    await rec.hold(0.6);
    await clickDemoPreset(0);
    await pause(550);
    await rec.hold(2.0);
    await clickDemoPreset(1);
    await pause(550);
    await rec.hold(2.0);
    await rec.smoothScrollTo(780, 2.2);
    await rec.hold(2.4);
    await rec.finish();
  }

  // 3. Appointment request demo (for tanitim & klinik-randevu)
  {
    const rec = new ClipRecorder("randevu-demo.mp4");
    await waitForPage("/hizmetler/randevu");
    await rec.hold(0.9);
    await rec.smoothScrollTo(260, 1.4);
    await rec.hold(0.6);
    await clickDemoPreset(0);
    await pause(550);
    await rec.hold(2.0);
    await clickDemoPreset(1);
    await pause(550);
    await rec.hold(2.0);
    await rec.smoothScrollTo(780, 2.2);
    await rec.hold(2.4);
    await rec.finish();
  }

  // 4. Clinic demos: Kuzey Dis + Sakin Iz (for klinik-randevu)
  {
    const rec = new ClipRecorder("klinik-siteler.mp4");
    await waitForPage("/ornekler/sektor-dis-klinigi");
    await rec.hold(1.0);
    await rec.smoothScrollToSelector("#hizmetler", 2.0, 0);
    await rec.hold(0.7);
    await waitForPage("/ornekler/sektor-klinik");
    await rec.hold(1.0);
    await rec.smoothScrollToSelector("#hizmetler", 2.0, 0);
    await rec.hold(0.8);
    await rec.finish();
  }

  // 5. Hair & beauty demo: Ipek & Dal walkthrough (for kuafor)
  {
    const rec = new ClipRecorder("kuafor-site.mp4");
    await waitForPage("/ornekler/sektor-kuafor-guzellik");
    await rec.hold(1.1);
    await rec.smoothScrollToSelector("#hizmetler", 2.4, 0);
    await rec.hold(1.0);
    await rec.smoothScrollToSelector("#atmosfer", 2.2, 0);
    await rec.hold(0.9);
    await rec.finish();
  }

  // 6. Hair & beauty request form: select example subject only, zero personal data, no submit
  {
    const rec = new ClipRecorder("kuafor-talep.mp4");
    await waitForPage("/ornekler/sektor-kuafor-guzellik");
    await rec.smoothScrollToSelector("#talep", 1.8, -10);
    await rec.hold(1.0);
    await evalJs(`(() => {
      const sel = document.querySelector('#f-subject');
      if (sel && sel.options.length > 1) {
        sel.selectedIndex = 1;
        sel.dispatchEvent(new Event('change', { bubbles: true }));
      }
      return true;
    })()`);
    await pause(300);
    await rec.hold(1.8);
    await rec.smoothScrollToSelector("#f-subject", 1.6, -120);
    await rec.hold(2.8);
    await rec.finish();
  }

  // 7. Cafe & restaurant demos: Tane Kahve + Lodos Mutfak (for kafe-restoran)
  {
    const rec = new ClipRecorder("kafe-restoran-siteler.mp4");
    await waitForPage("/ornekler/sektor-kafe");
    await rec.hold(1.0);
    await rec.smoothScrollToSelector("#hizmetler", 2.0, 0);
    await rec.hold(0.7);
    await waitForPage("/ornekler/sektor-restoran");
    await rec.hold(1.0);
    await rec.smoothScrollToSelector("#hizmetler", 2.0, 0);
    await rec.hold(0.8);
    await rec.finish();
  }

  // 8. Pilates demo: Denge Studiyo walkthrough (for pilates)
  {
    const rec = new ClipRecorder("pilates-site.mp4");
    await waitForPage("/ornekler/sektor-pilates");
    await rec.hold(1.1);
    await rec.smoothScrollToSelector("#hizmetler", 2.4, 0);
    await rec.hold(1.0);
    await rec.smoothScrollToSelector("#atmosfer", 2.2, 0);
    await rec.hold(0.9);
    await rec.finish();
  }

  // 9. Pilates trial class request: select example lesson only, zero personal data, no submit
  {
    const rec = new ClipRecorder("pilates-talep.mp4");
    await waitForPage("/ornekler/sektor-pilates");
    await rec.smoothScrollToSelector("#talep", 1.8, -10);
    await rec.hold(1.0);
    await evalJs(`(() => {
      const sel = document.querySelector('#f-subject');
      if (sel && sel.options.length > 1) {
        sel.selectedIndex = 1;
        sel.dispatchEvent(new Event('change', { bubbles: true }));
      }
      return true;
    })()`);
    await pause(300);
    await rec.hold(1.8);
    await rec.smoothScrollToSelector("#f-subject", 1.6, -120);
    await rec.hold(2.8);
    await rec.finish();
  }

  console.log("All 9 mobile captures completed.");
}

try {
  await run();
} finally {
  ws?.close();
  chrome.kill();
  try {
    fs.rmSync(profile, { recursive: true, force: true, maxRetries: 5, retryDelay: 250 });
  } catch {
    // Ignore transient Windows file lock on temp Chrome profile
  }
}
