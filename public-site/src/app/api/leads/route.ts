import { NextResponse } from "next/server";
import { readLeads } from "@/lib/metrics";

/**
 * AI OS worker'ın site taleplerini CRM'e aktarması için kilitli okuma uç noktası.
 * Yalnız sunucu tarafındaki METRICS_KEY ile erişilir; tarayıcıya anahtar gönderilmez.
 */
export async function GET(request: Request) {
  const key = process.env.METRICS_KEY?.trim();
  const url = new URL(request.url);

  if (!key || url.searchParams.get("key") !== key) {
    return NextResponse.json({ ok: false }, { status: 404 });
  }

  const rawLimit = Number(url.searchParams.get("limit") ?? "200");
  const limit = Number.isFinite(rawLimit)
    ? Math.min(500, Math.max(1, Math.trunc(rawLimit)))
    : 200;

  const leads = await readLeads();
  return NextResponse.json(
    { ok: true, leads: leads.slice(-limit) },
    { headers: { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" } },
  );
}
