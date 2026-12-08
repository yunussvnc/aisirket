import { continueRender, delayRender, staticFile } from "remotion";

export const VIDEO_WIDTH = 1080;
export const VIDEO_HEIGHT = 1920;
export const VIDEO_FPS = 30;

/**
 * Instagram Reels safe-area margins (px on 1080x1920):
 * - Top 250px: Reels header / camera bar
 * - Bottom 420px: caption / audio / account bar (max y = 1500)
 * - Right 120px: like / comment / share action stack (max x = 960)
 */
export const SAFE = {
  top: 260,
  bottom: 440,
  left: 64,
  right: 140,
  width: VIDEO_WIDTH - 64 - 140, // 876px (x: 64..940, strictly <= 960)
  height: VIDEO_HEIGHT - 260 - 440, // 1220px (y: 260..1480, strictly <= 1500)
} as const;

/** Color tokens mirrored from public-site/src/app/globals.css */
export const COLORS = {
  deep: "#0d0b0a",
  deep2: "#15110f",
  deepGlow: "#1d1713",
  ink: "#f4efe8",
  inkSoft: "rgba(244, 239, 232, 0.78)",
  inkFaint: "rgba(244, 239, 232, 0.56)",
  line: "rgba(244, 239, 232, 0.18)",
  borderSubtle: "rgba(244, 239, 232, 0.12)",
  accent: "#f0a57a",
  accent2: "#d79f93",
  surfaceGlass: "rgba(21, 17, 15, 0.82)",
} as const;

export const FONTS = {
  display: '"Bricolage Grotesque", system-ui, sans-serif',
  serif: '"Cormorant Garamond", Georgia, serif',
  sans: '"Figtree", system-ui, sans-serif',
} as const;

/** Turkish-aware uppercase helper that preserves "AI" as "AI" (never "Aİ"). */
export function trUpper(text: string): string {
  return text
    .replaceAll("AI", "__AI_TOKEN__")
    .toLocaleUpperCase("tr-TR")
    .replaceAll("__Aİ_TOKEN__", "AI")
    .replaceAll("__AI_TOKEN__", "AI");
}

let fontsPromise: Promise<void> | null = null;

/** Load self-hosted SIL OFL fonts (latin + latin-ext for Turkish) before rendering frames. */
export function ensureFontsLoaded(): void {
  if (typeof window === "undefined" || typeof FontFace === "undefined") return;
  if (fontsPromise) return;

  const handle = delayRender("Loading local ButikAI fonts");
  const specs: Array<{ family: string; file: string; weight: string }> = [
    { family: "Bricolage Grotesque", file: "fonts/bricolage.woff2", weight: "400 600" },
    { family: "Bricolage Grotesque", file: "fonts/bricolage-ext.woff2", weight: "400 600" },
    { family: "Cormorant Garamond", file: "fonts/cormorant.woff2", weight: "400 500" },
    { family: "Cormorant Garamond", file: "fonts/cormorant-ext.woff2", weight: "400 500" },
    { family: "Figtree", file: "fonts/figtree.woff2", weight: "400 600" },
    { family: "Figtree", file: "fonts/figtree-ext.woff2", weight: "400 600" },
  ];

  fontsPromise = Promise.all(
    specs.map(async ({ family, file, weight }) => {
      const face = new FontFace(family, `url(${staticFile(file)}) format("woff2")`, {
        weight,
        style: "normal",
      });
      const loaded = await face.load();
      document.fonts.add(loaded);
    }),
  )
    .then(() => document.fonts.ready)
    .then(() => {
      continueRender(handle);
    })
    .catch(() => {
      continueRender(handle);
    });
}
