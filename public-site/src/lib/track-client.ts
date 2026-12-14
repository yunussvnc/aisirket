"use client";

/**
 * Tarayıcı tarafı olay gönderimi. Çerez kullanmaz; oturum kimliği
 * sessionStorage içinde rastgele üretilir ve sekme kapanınca kaybolur.
 */
const SESSION_KEY = "butikai-session";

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

export interface TrackPayload {
  t: "pv" | "cta" | "wa" | "lead";
  p?: string;
  plan?: string;
}

export function track(payload: TrackPayload): void {
  try {
    const body = JSON.stringify({ ...payload, s: sessionId() });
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
