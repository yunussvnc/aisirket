/**
 * Yorum Asistanı uç noktaları için ortak HTTP yardımcıları.
 * Gövde boyutu sınırlanır, Origin doğrulanır, istek gövdesi loglanmaz.
 */

export const REVIEW_BODY_LIMIT = 24_576;

export function isAllowedOrigin(request: Request): boolean {
  const origin = request.headers.get("origin");
  if (!origin) return true;
  try {
    const allowed = process.env.NEXT_PUBLIC_SITE_URL || "https://butikai.online";
    return origin === new URL(allowed).origin || origin === new URL(request.url).origin;
  } catch {
    return false;
  }
}

export function hasJsonContentType(request: Request): boolean {
  return Boolean(request.headers.get("content-type")?.startsWith("application/json"));
}

export function clientIp(request: Request): string {
  return request.headers.get("x-real-ip")?.slice(0, 100) || "unknown";
}

/** Gövdeyi akış halinde en fazla `limit` bayta kadar okur; aşılırsa "too_large" döner. */
export async function readBoundedJson(
  request: Request,
  limit = REVIEW_BODY_LIMIT,
): Promise<{ ok: true; body: unknown } | { ok: false; reason: "too_large" | "invalid" }> {
  try {
    const reader = request.body?.getReader();
    if (!reader) return { ok: false, reason: "invalid" };
    const chunks: Uint8Array[] = [];
    let size = 0;
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > limit) {
        await reader.cancel();
        return { ok: false, reason: "too_large" };
      }
      chunks.push(value);
    }
    const text = Buffer.concat(chunks).toString("utf8");
    return { ok: true, body: JSON.parse(text) as unknown };
  } catch {
    return { ok: false, reason: "invalid" };
  }
}
