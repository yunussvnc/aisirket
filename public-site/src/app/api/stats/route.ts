import { NextResponse } from "next/server";
import { readEvents, summarize } from "@/lib/metrics";

export async function GET(request: Request) {
  const key = process.env.METRICS_KEY?.trim();
  const url = new URL(request.url);

  // Anahtar tanımlı değilse uç nokta yok sayılır (404), böylece veri sızmaz.
  if (!key || url.searchParams.get("key") !== key) {
    return NextResponse.json({ ok: false }, { status: 404 });
  }

  const rawDays = Number(url.searchParams.get("days") ?? "7");
  const days = Number.isFinite(rawDays) ? Math.min(90, Math.max(1, Math.trunc(rawDays))) : 7;

  const summary = summarize(await readEvents(), days);
  return NextResponse.json({ ok: true, ...summary }, { headers: { "Cache-Control": "no-store" } });
}
