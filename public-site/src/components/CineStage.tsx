"use client";

import { useEffect, useRef } from "react";
import { ALL_SCENES, type Transition } from "@/config/scenes";

/*
 * One fixed canvas behind the home page. Every element with `data-scene`
 * is a chapter; its scene paints on the stage while it is in view, and the
 * next chapter's scene enters through its own transition mask as you scroll.
 * When a chapter's scene changes in place (the showcase picker), the new
 * scene plays its transition over time instead of scroll.
 */

interface CineStageProps {
  onChapter: (index: number) => void;
  onScene: (file: string) => void;
}

type Ctx = CanvasRenderingContext2D;

const TIMED_MS = 1150;
const SOLID = "rgba(0,0,0,1)";
const CLEAR = "rgba(0,0,0,0)";
const clamp = (v: number) => Math.min(1, Math.max(0, v));
const ease = (t: number) => 1 - Math.pow(1 - t, 3);
const hash = (n: number) => {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453;
  return x - Math.floor(x);
};

function wave(m: Ctx, W: number, H: number, p: number, fromTop: boolean) {
  const band = H * 0.22;
  const amp = H * 0.035;
  const edge = fromTop ? -band + p * (H + band * 2) : H + band - p * (H + band * 2);
  m.beginPath();
  m.moveTo(0, fromTop ? 0 : H);
  for (let x = 0; x <= W + 24; x += 24) m.lineTo(x, edge + Math.sin((x / W) * Math.PI * 3 + p * 5) * amp);
  m.lineTo(W, fromTop ? 0 : H);
  m.closePath();
  const g = fromTop
    ? m.createLinearGradient(0, edge + amp, 0, edge - band)
    : m.createLinearGradient(0, edge - amp, 0, edge + band);
  g.addColorStop(0, CLEAR);
  g.addColorStop(1, SOLID);
  m.fillStyle = g;
  m.fill();
}

function radial(m: Ctx, W: number, H: number, cx: number, cy: number, r: number, f: number) {
  const g = m.createRadialGradient(cx, cy, Math.max(0, r - f), cx, cy, Math.max(1, r));
  g.addColorStop(0, SOLID);
  g.addColorStop(1, CLEAR);
  m.fillStyle = g;
  m.fillRect(0, 0, W, H);
}

function silk(m: Ctx, W: number, H: number, p: number, mirror: boolean) {
  const span = W + H * 0.55;
  const edge = 0.3 * span;
  const x = -edge + p * (span + edge * 2);
  const g = mirror
    ? m.createLinearGradient(W - x + edge, 0, W - x - edge, H * 0.55)
    : m.createLinearGradient(x - edge, 0, x + edge, H * 0.55);
  g.addColorStop(0, SOLID);
  g.addColorStop(1, CLEAR);
  m.fillStyle = g;
  m.fillRect(0, 0, W, H);
}

/** Each mask paints how much of the incoming scene shows at progress p. */
const MASKS: Record<Transition, (m: Ctx, W: number, H: number, p: number) => void> = {
  silk: (m, W, H, p) => silk(m, W, H, p, false),
  "silk-r": (m, W, H, p) => silk(m, W, H, p, true),
  rise: (m, W, H, p) => wave(m, W, H, p, false),
  pour: (m, W, H, p) => wave(m, W, H, p, true),
  sweep(m, W, H, p) {
    const f = W * 0.06;
    const x = -f + p * (W + f * 2);
    const g = m.createLinearGradient(x - f, 0, x + f, 0);
    g.addColorStop(0, SOLID);
    g.addColorStop(1, CLEAR);
    m.fillStyle = g;
    m.fillRect(0, 0, W, H);
  },
  iris(m, W, H, p) {
    const R = Math.hypot(W, H) * 0.62;
    radial(m, W, H, W / 2, H * 0.52, p * R * 1.25, R * 0.22);
  },
  veil(m, W, H, p) {
    const R = Math.hypot(W, H) * 1.15;
    radial(m, W, H, W * 0.08, H * 1.02, p * R * 1.2, R * 0.35);
  },
  blinds(m, W, H, p) {
    const n = 7;
    const h = H / n;
    m.fillStyle = SOLID;
    for (let i = 0; i < n; i++) {
      const q = ease(clamp(p * 1.7 - (i * 0.7) / (n - 1)));
      m.fillRect(0, i * h + (h * (1 - q)) / 2, W, h * q + 0.5);
    }
  },
  tiles(m, W, H, p) {
    const cols = W > 700 ? 8 : 4;
    const size = W / cols;
    const rows = Math.ceil(H / size);
    m.fillStyle = SOLID;
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const start = (0.08 * (c + r)) / (cols + rows) + hash(r * 31 + c) * 0.55;
        const q = clamp((p - start) / 0.3);
        if (!q) continue;
        m.globalAlpha = q;
        const inset = (1 - q) * size * 0.18;
        m.fillRect(c * size + inset, r * size + inset, size - inset * 2 + 0.5, size - inset * 2 + 0.5);
      }
    }
    m.globalAlpha = 1;
  },
};

const TRANSITION_OF = new Map(ALL_SCENES.map((s) => [s.file, s.transition]));

function startStage(stage: HTMLElement, canvas: HTMLCanvasElement, cb: CineStageProps): () => void {
  const ctx = canvas.getContext("2d");
  const buffer = document.createElement("canvas");
  const bctx = buffer.getContext("2d");
  const maskCanvas = document.createElement("canvas");
  const mctx = maskCanvas.getContext("2d");
  if (!ctx || !bctx || !mctx) return () => undefined;

  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let reduced = motion.matches;
  let W = 0;
  let H = 0;
  let queued = false;
  let raf = 0;
  let lastChapter = -1;
  let lastReported = "";
  let settled = "";
  let timed: { from: string; to: string; t0: number } | null = null;

  const chapters = () => Array.from(document.querySelectorAll<HTMLElement>("[data-scene]"));
  const size = window.innerWidth * Math.min(window.devicePixelRatio || 1, 1.5) > 960 ? 1280 : 640;
  const images = new Map<string, HTMLImageElement>();
  const order = Array.from(new Set([chapters()[0]?.dataset.scene, ...ALL_SCENES.map((s) => s.file)]));
  const load = (file: string) => {
    const im = new Image();
    im.decoding = "async";
    im.addEventListener("load", request);
    im.src = `/scenes/${file}-${size}.jpg`;
    images.set(file, im);
    return im;
  };
  // The opening scene loads alone first so the first frame is never starved.
  const first = order[0] ? load(order[0]) : null;
  const loadRest = () => order.slice(1).forEach((f) => f && !images.has(f) && load(f));
  if (first) {
    first.addEventListener("load", loadRest, { once: true });
    first.addEventListener("error", loadRest, { once: true });
  }
  const ready = (file: string | undefined) => {
    const im = file ? images.get(file) : undefined;
    return im && im.complete && im.naturalWidth ? im : null;
  };

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 1.5);
    W = window.innerWidth;
    H = window.innerHeight;
    for (const c of [canvas, buffer, maskCanvas]) {
      c.width = Math.round(W * dpr);
      c.height = Math.round(H * dpr);
    }
    for (const c of [ctx, bctx, mctx] as Ctx[]) c.setTransform(dpr, 0, 0, dpr, 0, 0);
    request();
  }

  function cover(target: Ctx, im: HTMLImageElement, scale: number, drift: number) {
    const r = Math.max(W / im.naturalWidth, H / im.naturalHeight) * scale;
    const w = im.naturalWidth * r;
    const h = im.naturalHeight * r;
    target.drawImage(im, (W - w) / 2, (H - h) / 2 + drift, w, h);
  }

  function paintIncoming(file: string, p: number) {
    const im = ready(file);
    if (!im || p <= 0) return;
    const kind = TRANSITION_OF.get(file) ?? "silk";
    (mctx as Ctx).clearRect(0, 0, W, H);
    MASKS[kind](mctx as Ctx, W, H, p);
    const b = bctx as Ctx;
    b.globalCompositeOperation = "source-over";
    b.clearRect(0, 0, W, H);
    cover(b, im, 1.12, 24);
    b.globalCompositeOperation = "destination-in";
    b.save();
    b.setTransform(1, 0, 0, 1, 0, 0);
    b.drawImage(maskCanvas, 0, 0);
    b.restore();
    const c = ctx as Ctx;
    c.save();
    c.setTransform(1, 0, 0, 1, 0, 0);
    c.drawImage(buffer, 0, 0);
    c.restore();
    if (kind === "sweep" && p < 1) {
      // A thin light edge travels with the sweep.
      const f = W * 0.06;
      const x = -f + p * (W + f * 2);
      const g = c.createLinearGradient(x - 40, 0, x + 40, 0);
      g.addColorStop(0, "rgba(255,255,255,0)");
      g.addColorStop(0.5, "rgba(255,255,255,0.22)");
      g.addColorStop(1, "rgba(255,255,255,0)");
      c.fillStyle = g;
      c.fillRect(x - 40, 0, 80, H);
    }
  }

  function draw(now: number) {
    queued = false;
    const list = chapters();
    if (!list.length) return;
    const mid = H * 0.62;
    let active = 0;
    list.forEach((el, i) => {
      if (el.getBoundingClientRect().top < mid) active = i;
    });
    const top = list[active].getBoundingClientRect().top;
    const p = clamp((mid - top) / (H * 0.55));
    const next = list[active + 1];
    // The wipe completes exactly as the next chapter becomes active, so the hand-off is seamless.
    const wipe = next ? clamp((H * 0.92 - next.getBoundingClientRect().top) / (H * 0.3)) : 0;
    const file = list[active].dataset.scene ?? "";

    if (active !== lastChapter) {
      lastChapter = active;
      settled = file;
      timed = null;
      cb.onChapter(active);
    } else if (file !== settled && !timed) {
      timed = reduced ? null : { from: settled, to: file, t0: now };
      if (reduced) settled = file;
    }
    if (timed && timed.to !== file) timed = { from: timed.to, to: file, t0: now };
    if (file !== lastReported) {
      lastReported = file;
      cb.onScene(file);
    }

    const e = reduced ? 1 : ease(p);
    const c = ctx as Ctx;
    c.clearRect(0, 0, W, H);
    const base = ready(timed ? timed.from : settled) ?? ready(file);
    if (base) cover(c, base, reduced ? 1.02 : 1.12 - 0.08 * e, reduced ? 0 : (1 - e) * 24);

    let timedP = 0;
    if (timed) {
      timedP = clamp((now - timed.t0) / TIMED_MS);
      paintIncoming(timed.to, ease(timedP));
      if (timedP >= 1) {
        settled = timed.to;
        timed = null;
      } else {
        request();
      }
    }
    if (!reduced && wipe > 0 && next?.dataset.scene) paintIncoming(next.dataset.scene, ease(wipe));

    // Focus pull: soft on arrival, sharp once settled, softening while the next scene comes in.
    const pulse = timed ? Math.sin(timedP * Math.PI) * 4 : 0;
    const blur = reduced ? 0 : Math.max((1 - e) * 6, wipe * 6, pulse);
    canvas.style.filter = blur > 0.2 ? `blur(${blur.toFixed(1)}px) saturate(${(0.88 + 0.12 * e).toFixed(2)})` : "none";
    stage.dataset.dim = list[active].dataset.dim ?? "false";

    const steps = document.querySelector<HTMLElement>("[data-steps]");
    if (steps) steps.style.setProperty("--p", clamp((H * 0.95 - steps.getBoundingClientRect().top) / (H * 0.6)).toFixed(3));
    const max = document.documentElement.scrollHeight - H;
    document.documentElement.style.setProperty("--read", max > 0 ? clamp(window.scrollY / max).toFixed(4) : "0");
  }

  function request() {
    if (!queued) {
      queued = true;
      raf = requestAnimationFrame(draw);
    }
  }

  // Chapter contents rise in once, the first time they are seen.
  const io = new IntersectionObserver(
    (entries) =>
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add("in");
          io.unobserve(entry.target);
        }
      }),
    { threshold: 0.12 },
  );
  document.querySelectorAll("[data-reveal]").forEach((el) => io.observe(el));

  // Scene attributes change when the showcase picker is used; redraw then.
  const mo = new MutationObserver(request);
  chapters().forEach((el) => mo.observe(el, { attributes: true, attributeFilter: ["data-scene"] }));

  const onMotion = () => {
    reduced = motion.matches;
    request();
  };
  window.addEventListener("scroll", request, { passive: true });
  window.addEventListener("resize", resize);
  motion.addEventListener("change", onMotion);
  resize();

  return () => {
    cancelAnimationFrame(raf);
    io.disconnect();
    mo.disconnect();
    window.removeEventListener("scroll", request);
    window.removeEventListener("resize", resize);
    motion.removeEventListener("change", onMotion);
    document.documentElement.style.removeProperty("--read");
  };
}

export function CineStage({ onChapter, onScene }: CineStageProps) {
  const stageRef = useRef<HTMLDivElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const callbacks = useRef({ onChapter, onScene });

  useEffect(() => {
    callbacks.current = { onChapter, onScene };
  }, [onChapter, onScene]);

  useEffect(() => {
    const stage = stageRef.current;
    const canvas = canvasRef.current;
    if (!stage || !canvas) return;
    return startStage(stage, canvas, {
      onChapter: (i) => callbacks.current.onChapter(i),
      onScene: (f) => callbacks.current.onScene(f),
    });
  }, []);

  return (
    <div ref={stageRef} className="stage" aria-hidden="true" data-dim="false">
      <canvas ref={canvasRef} data-testid="stage" />
      <div className="stage-scrim" />
      <div className="stage-dim" />
      <div className="stage-grain" />
    </div>
  );
}
