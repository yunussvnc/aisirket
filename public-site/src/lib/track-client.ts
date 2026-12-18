"use client";

/**
 * Tarayıcı tarafı olay gönderimi. Çerez kullanmaz; oturum kimliği ve ilk giriş
 * kaynağı sessionStorage içinde tutulur ve sekme kapanınca kaybolur.
 *
 * Kaynak (`ref`) ve cihaz (`dev`) yalnız kaba kategori olarak gönderilir:
 * ham referrer adresi, tam URL veya ekran boyutu sunucuya yazılmaz.
 */
const SESSION_KEY = "butikai-session";
const SOURCE_KEY = "butikai-source";

function sessionId(): string | undefined {
  try {
    let id = window.sessionStorage.getItem(SESSION_KEY);
    if (!id) {
      id =
        typeof crypto !== "undefined" && "randomUUID" in crypto
          ? crypto.randomUUID().slice(0, 18)
          : Math.random().toString(36).slice(2, 20);
      window.sessionStorage.setItem(SESSION_KEY, id);
    }
    return id;
  } catch {
    return undefined;
  }
}

const SOURCE_RULES: [RegExp, string][] = [
  [/(^|\.)google\./, "google"],
  [/(^|\.)bing\.com$/, "google"],
  [/(^|\.)yandex\./, "google"],
  [/(^|\.)duckduckgo\.com$/, "google"],
  [/(^|\.)instagram\.com$/, "instagram"],
  [/(^|\.)ig\.me$/, "instagram"],
  [/(^|\.)whatsapp\.com$/, "whatsapp"],
  [/(^|\.)wa\.me$/, "whatsapp"],
  [/(^|\.)whatsapp\.net$/, "whatsapp"],
  [/(^|\.)facebook\.com$/, "facebook"],
  [/(^|\.)fb\.me$/, "facebook"],
  [/(^|\.)fb\.com$/, "facebook"],
];

const UTM_SOURCES: Record<string, string> = {
  google: "google",
  instagram: "instagram",
  ig: "instagram",
  whatsapp: "whatsapp",
  wa: "whatsapp",
  facebook: "facebook",
  fb: "facebook",
};

function classifyHost(host: string): string {
  for (const [pattern, source] of SOURCE_RULES) {
    if (pattern.test(host)) return source;
  }
  return "other";
}

/** Oturumun ilk giriş kaynağı: UTM varsa ondan, yoksa referrer alan adından, o da yoksa direkt. */
function trafficSource(): string | undefined {
  try {
    const cached = window.sessionStorage.getItem(SOURCE_KEY);
    if (cached) return cached;
    let source = "direct";
    const utm = (new URLSearchParams(window.location.search).get("utm_source") ?? "").trim().toLowerCase();
    if (utm) {
      source = UTM_SOURCES[utm] ?? "other";
    } else if (document.referrer) {
      const host = new URL(document.referrer).hostname.toLowerCase();
      const own = window.location.hostname.toLowerCase();
      if (host === own || host.endsWith(`.${own}`)) source = "direct";
      else source = classifyHost(host);
    }
    window.sessionStorage.setItem(SOURCE_KEY, source);
    return source;
  } catch {
    return undefined;
  }
}

function deviceClass(): "mobile" | "tablet" | "desktop" | undefined {
  try {
    const width = window.innerWidth;
    if (!width) return undefined;
    if (width < 640) return "mobile";
    if (width < 1024) return "tablet";
    return "desktop";
  } catch {
    return undefined;
  }
}

export interface TrackPayload {
  t: "pv" | "cta" | "wa" | "lead";
  p?: string;
  plan?: string;
}

export function track(payload: TrackPayload): void {
  try {
    const body = JSON.stringify({
      ...payload,
      s: sessionId(),
      ref: trafficSource(),
      dev: deviceClass(),
    });
    if (typeof navigator !== "undefined" && "sendBeacon" in navigator) {
      const blob = new Blob([body], { type: "application/json" });
      if (navigator.sendBeacon("/api/track", blob)) return;
    }
    void fetch("/api/track", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body,
      keepalive: true,
    }).catch(() => {});
  } catch {
    // Ölçüm asla kullanıcı akışını bozmaz.
  }
}
