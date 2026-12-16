import { NextResponse } from "next/server";
import { z } from "zod";
import { recordLead } from "@/lib/metrics";
import { clientIp, hasJsonContentType, isAllowedOrigin, readBoundedJson } from "@/lib/review-http";

const leadSchema = z.object({
  email: z.string().trim().email().max(160),
  platform: z.string().trim().min(1).max(60),
  volume: z.string().trim().min(1).max(60),
  pain: z.string().trim().max(1500).optional().default(""),
  website: z.string().max(200).optional().default(""),
});

const WINDOW_MS = 15 * 60 * 1000;
const MAX_PER_IP = 5;
const buckets = new Map<string, number[]>();

function isRateLimited(ip: string): boolean {
  const now = Date.now();
  for (const [key, values] of buckets) {
    if (!values.some((ts) => now - ts < WINDOW_MS)) buckets.delete(key);
  }
  if (buckets.size >= 5000 && !buckets.has(ip)) return true;
  const recent = (buckets.get(ip) ?? []).filter((ts) => now - ts < WINDOW_MS);
  if (recent.length >= MAX_PER_IP) {
    buckets.set(ip, recent);
    return true;
  }
  recent.push(now);
  buckets.set(ip, recent);
  return false;
}

const NO_STORE = { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" };

/**
 * POST /api/review/lead — Yorum Asistanı erken erişim formu.
 * Site talepleriyle aynı `data/leads.jsonl` dosyasına yazılır; worker bunu CRM'e aktarır.
 */
export async function POST(request: Request) {
  if (!isAllowedOrigin(request)) {
    return NextResponse.json({ ok: false, code: "FORBIDDEN" }, { status: 403, headers: NO_STORE });
  }
  if (!hasJsonContentType(request)) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 415, headers: NO_STORE });
  }
  if (isRateLimited(clientIp(request))) {
    return NextResponse.json({ ok: false, code: "RATE_LIMITED" }, { status: 429, headers: NO_STORE });
  }
  const parsedBody = await readBoundedJson(request, 16_384);
  if (!parsedBody.ok) {
    return NextResponse.json(
      { ok: false, code: "VALIDATION_ERROR" },
      { status: parsedBody.reason === "too_large" ? 413 : 400, headers: NO_STORE },
    );
  }
  const parsed = leadSchema.safeParse(parsedBody.body);
  if (!parsed.success) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 400, headers: NO_STORE });
  }
  const { email, platform, volume, pain, website } = parsed.data;
  if (website.trim().length > 0) {
    // Honeypot: bot kaydı sessizce yut, dosyaya yazma.
    return NextResponse.json({ ok: true }, { status: 200, headers: NO_STORE });
  }
  const message = [
    `Platform: ${platform}`,
    `Aylık yorum hacmi: ${volume}`,
    `En çok zorlandığı: ${pain || "(belirtilmedi)"}`,
  ].join("\n");
  try {
    await recordLead({
      name: email.split("@")[0].slice(0, 60) || "Erken erişim",
      email,
      company: "",
      topic: "Yorum Asistanı — Erken Erişim",
      plan: "yorum-asistani",
      message,
    });
  } catch {
    return NextResponse.json({ ok: false, code: "DELIVERY_FAILED" }, { status: 502, headers: NO_STORE });
  }
  return NextResponse.json({ ok: true }, { status: 200, headers: NO_STORE });
}
