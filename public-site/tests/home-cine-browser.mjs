// Browser acceptance for the cinematic ButikAI home page and the restyled inner pages.
// Run against a local production server: npm start -- --hostname 127.0.0.1 --port 3092
// Usage: node tests/home-cine-browser.mjs [shotDir]
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";

const BASE = process.env.SITE_URL ?? "http://127.0.0.1:3092";
const shots = process.argv[2] ?? path.join(os.tmpdir(), "butikai-home-shots");
fs.mkdirSync(shots, { recursive: true });
const profile = fs.mkdtempSync(path.join(os.tmpdir(), "butikai-home-check-"));
const pause = (ms) => new Promise((r) => setTimeout(r, ms));
const chrome = spawn(
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--remote-debugging-port=0", `--user-data-dir=${profile}`, "about:blank"],
  { windowsHide: true, stdio: ["ignore", "ignore", "pipe"] },
);
let ws;
let id = 0;
let checks = 0;
const pending = new Map();
const errors = [];
const requests = [];
function assert(condition, message) {
  if (!condition) throw new Error(message);
  checks++;
}
function send(method, params = {}) {
  return new Promise((resolve, reject) => {
    const n = ++id;
    const timer = setTimeout(() => {
      pending.delete(n);
      reject(new Error("CDP timeout " + method));
    }, 25000);
    pending.set(n, { resolve, reject, timer });
    ws.send(JSON.stringify({ id: n, method, params }));
  });
}
async function value(expression) {
  const r = await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(JSON.stringify(r.exceptionDetails));
  return r.result.value;
}
async function shot(name) {
  const r = await send("Page.captureScreenshot", { format: "png" });
  fs.writeFileSync(path.join(shots, name + ".png"), Buffer.from(r.data, "base64"));
}
async function viewport(w, h, reduced = false) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: w < 700 });
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-reduced-motion", value: reduced ? "reduce" : "no-preference" }] });
}
async function go(p) {
  const old = await value("performance.timeOrigin");
  await send("Page.navigate", { url: BASE + p });
  for (let n = 0; n < 200; n++) {
    if (await value(`performance.timeOrigin!==${old}&&location.pathname===${JSON.stringify(p)}&&document.readyState==='complete'`)) {
      await value("Promise.race([document.fonts.ready,new Promise(r=>setTimeout(r,2500))]).then(()=>true)");
      return;
    }
    await pause(100);
  }
  throw new Error("Page not ready " + p);
}
const painted = `new Promise(done=>{const t0=Date.now();(function poll(){const c=document.querySelector('[data-testid=stage]');let ok=false;try{const d=c.getContext('2d').getImageData(c.width>>1,c.height>>1,1,1).data;ok=d[3]>0;}catch(e){}if(ok||Date.now()-t0>8000)done(ok);else setTimeout(poll,150);})();})`;
const scrollToId = (sel, offset = 0) =>
  value(`(()=>{const el=document.querySelector(${JSON.stringify(sel)});scrollTo({top:scrollY+el.getBoundingClientRect().top+${offset},behavior:'instant'});return true;})()`);
const caption = () => value(`document.querySelector('[data-testid=caption]').textContent`);

try {
  let port;
  for (let n = 0; n < 120; n++) {
    const f = path.join(profile, "DevToolsActivePort");
    if (fs.existsSync(f)) {
      port = fs.readFileSync(f, "utf8").split("\n")[0];
      break;
    }
    await pause(100);
  }
  if (!port) throw new Error("Chrome CDP unavailable");
  const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  ws = new WebSocket(pages.find((p) => p.type === "page").webSocketDebuggerUrl);
  await new Promise((resolve, reject) => {
    ws.addEventListener("open", resolve, { once: true });
    ws.addEventListener("error", reject, { once: true });
  });
  ws.addEventListener("message", (event) => {
    const m = JSON.parse(event.data);
    if (m.id && pending.has(m.id)) {
      const p = pending.get(m.id);
      pending.delete(m.id);
      clearTimeout(p.timer);
      if (m.error) p.reject(new Error(JSON.stringify(m.error)));
      else p.resolve(m.result);
    }
    if (m.method === "Runtime.exceptionThrown") errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
    if (m.method === "Runtime.consoleAPICalled" && m.params.type === "error") errors.push("console: " + JSON.stringify(m.params.args.map((a) => a.value ?? a.description)));
    if (m.method === "Network.requestWillBeSent") requests.push(m.params.request.url);
    if (m.method === "Network.loadingFailed" && !m.params.canceled) errors.push("load failed " + m.params.errorText);
  });
  await send("Page.enable");
  await send("Runtime.enable");
  await send("Network.enable");

  // First screen at five sizes.
  for (const [w, hgt] of [[1440, 900], [1024, 768], [768, 1024], [390, 844], [320, 640]]) {
    await viewport(w, hgt);
    await go("/");
    assert(await value(painted), "stage painted " + w);
    await pause(1800);
    const s = await value(`(()=>{const h=document.querySelector('h1').getBoundingClientRect();const a=[...document.querySelectorAll('#baslangic a')][0].getBoundingClientRect();return {h1:document.querySelectorAll('h1').length,overflow:document.documentElement.scrollWidth>innerWidth+1,hTop:h.top,hBottom:h.bottom,aTop:a.top,aBottom:a.bottom,aH:a.height,js:document.documentElement.classList.contains('js')}})()`);
    assert(s.h1 === 1, "one h1 " + w);
    assert(!s.overflow, "no horizontal overflow " + w);
    assert(s.js, "js flag " + w);
    assert(s.hTop >= 56 && s.hBottom <= hgt, "headline in first screen " + w + " " + JSON.stringify(s));
    assert(s.aTop >= 0 && s.aBottom <= hgt && s.aH >= 44, "primary action visible " + w + " " + JSON.stringify(s));
    await shot("home-" + w);
  }

  // Chapters drive the stage; caption and index follow.
  await viewport(1440, 900);
  await go("/");
  await value(painted);
  const seen = [];
  for (const sel of ["#vitrin", "#hizmetler", "#ai-company-os", "#surec", "#iletisim"]) {
    await scrollToId(sel);
    await pause(900);
    seen.push(await caption());
    await shot("home-chapter-" + sel.slice(1));
  }
  assert(new Set(seen).size === 5, "each chapter shows its own scene " + JSON.stringify(seen));
  assert((await value(`document.querySelector('.chapter-index [aria-current=true] span').textContent`)) === "İletişim", "index follows");
  assert(Number(await value(`getComputedStyle(document.querySelector('[data-steps]')).getPropertyValue('--p')`)) > 0, "steps line fills");
  assert((await value(`document.querySelector('.stage').dataset.dim`)) === "true", "content chapters dim the stage");

  // Mid-scroll transition: canvas wipe active and stage stays painted.
  await scrollToId("#hizmetler", -900 * 0.8);
  await pause(400);
  assert(await value(painted), "stage painted during scroll transition");
  await shot("home-transition");

  // Showcase picker plays a timed transition and stops autoplay.
  await scrollToId("#vitrin");
  await pause(700);
  await value(`document.querySelectorAll('.pick')[3].click()`);
  await pause(450);
  assert(await value(painted), "timed transition keeps stage painted");
  await shot("home-pick-mid");
  await pause(1100);
  assert((await caption()).includes("Pilates"), "picked sector on stage " + (await caption()));
  assert((await value(`document.querySelectorAll('.pick')[3].getAttribute('aria-pressed')`)) === "true", "pick pressed");
  await pause(4600);
  assert((await caption()).includes("Pilates"), "autoplay stopped after a pick");
  await shot("home-pick-done");

  // English copy.
  await value(`[...document.querySelectorAll('header button')].find(b=>b.textContent.trim()==='EN')?.click()`);
  await pause(300);
  assert((await value(`document.querySelector('h1').textContent`)).includes("stage"), "english headline");
  await value(`[...document.querySelectorAll('header button')].find(b=>b.textContent.trim()==='TR')?.click()`);

  // Reduced motion: text visible, no blur, no word offset.
  await viewport(1440, 900, true);
  await go("/");
  await value(painted);
  await scrollToId("#surec");
  await pause(500);
  const r = await value(`({filter:document.querySelector('[data-testid=stage]').style.filter,word:getComputedStyle(document.querySelector('#surec .word>span')).transform,rise:getComputedStyle(document.querySelector('#surec .rise')).opacity})`);
  assert(r.filter === "none" || r.filter === "", "reduced: no blur " + r.filter);
  assert(r.word === "none" && r.rise === "1", "reduced: text static " + JSON.stringify(r));

  // Keyboard: focus visible on first stops.
  await viewport(1440, 900);
  await go("/");
  for (let n = 0; n < 8; n++) {
    await send("Input.dispatchKeyEvent", { type: "keyDown", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 });
    await send("Input.dispatchKeyEvent", { type: "keyUp", key: "Tab", code: "Tab", windowsVirtualKeyCode: 9 });
    const f = await value(`(()=>{const e=document.activeElement;const s=getComputedStyle(e);return {tag:e.tagName,outline:s.outlineStyle}})()`);
    assert(f.tag !== "BODY" && f.outline !== "none", "focus visible step " + n + " " + JSON.stringify(f));
  }

  // Inner pages keep working in the new palette.
  for (const p of ["/services", "/ai-company-os", "/about", "/contact", "/privacy-policy"]) {
    for (const [w, hgt] of [[1440, 900], [390, 844]]) {
      await viewport(w, hgt);
      await go(p);
      await pause(600);
      const s = await value(`({h1:document.querySelectorAll('h1').length,overflow:document.documentElement.scrollWidth>innerWidth+1})`);
      assert(s.h1 === 1 && !s.overflow, p + " layout " + w + " " + JSON.stringify(s));
      if (w === 1440 || p === "/contact") await shot("page" + p.replace(/\//g, "-") + "-" + w);
    }
  }

  // Public gallery lists the nine sector demos; each demo runs inside the site.
  for (const [w, hgt] of [[1440, 900], [390, 844]]) {
    await viewport(w, hgt);
    await go("/ornekler");
    await pause(600);
    await value(`(async()=>{const h=document.documentElement.scrollHeight;for(let y=0;y<=h;y+=600){window.scrollTo({top:y,behavior:'instant'});await new Promise(r=>setTimeout(r,200));}window.scrollTo({top:0,behavior:'instant'});})()`);
    await pause(800);
    const g = await value(`({cards:[...document.querySelectorAll('main a[href^="/ornekler/"]')].map(a=>a.getAttribute('href')),h1:document.querySelectorAll('h1').length,overflow:document.documentElement.scrollWidth>innerWidth+1,imgs:[...document.querySelectorAll('main img')].every(i=>i.complete&&i.naturalWidth>0)})`);
    assert(g.cards.length === 9 && g.cards.every((h) => h.startsWith("/ornekler/sektor-")), "gallery shows nine sector demos " + JSON.stringify(g.cards));
    assert(g.h1 === 1 && !g.overflow && g.imgs, "gallery layout " + w + " " + JSON.stringify(g));
    await shot("ornekler-" + w);
  }
  await viewport(1440, 900);
  await go("/");
  assert(await value(`[...document.querySelectorAll('header a')].some(a=>a.getAttribute('href')==='/ornekler')`), "nav links the gallery");
  assert((await value(`document.querySelector('#vitrin a[href^="/ornekler/sektor-"]').getAttribute('href')`)) === "/ornekler/sektor-kafe", "showcase links its demo");
  for (const demo of ["sektor-kafe", "sektor-dis-klinigi", "sektor-kuafor-guzellik", "sektor-veteriner", "sektor-klinik", "sibel-la", "catmosfer"]) {
    await go("/ornekler/" + demo);
    const ok = await value(`new Promise(done=>{const t0=Date.now();(function poll(){const c=document.getElementById('stage');let ok=false;try{const d=c.getContext('2d').getImageData(c.width>>1,c.height>>1,1,1).data;ok=d[3]>0;}catch(e){}if(ok||Date.now()-t0>8000)done(ok);else setTimeout(poll,150);})();})`);
    assert(ok, demo + " runs inside the site");
    const fontOk = (await value(`getComputedStyle(document.body).fontFamily`)).length > 0;
    const robots = await value(`document.querySelector('meta[name=robots]')?.content || ''`);
    if (demo.startsWith("sektor-")) {
      assert(fontOk && !robots.includes("noindex"), demo + " is indexable");
    } else {
      assert(fontOk && robots.includes("noindex"), demo + " stays noindex");
    }
    if (demo === "catmosfer") await shot("demo-" + demo);
  }

  const outbound = requests.filter((u) => !u.startsWith(BASE) && !u.startsWith("data:"));
  assert(errors.length === 0, "no errors " + JSON.stringify(errors));
  assert(outbound.length === 0, "no outbound requests " + JSON.stringify(outbound));
  console.log(JSON.stringify({ checks, errors: errors.length, outbound: outbound.length, shots, seen }));
} catch (e) {
  console.error("FAIL", e.message, "checks", checks, "errors", JSON.stringify(errors.slice(0, 5)));
  process.exitCode = 1;
} finally {
  ws?.close();
  chrome.kill();
}
