import { NextResponse } from "next/server";
import { z } from "zod";
import { REVIEW_LIMITS, TONES } from "@/config/review-assistant";
import { generateReplies, consumeDemoLimit, getConfig } from "@/lib/review-ai";
import {
  clientIp,
  hasJsonContentType,
  isAllowedOrigin,
  readBoundedJson,
} from "@/lib/review-http";

const toneIds = TONES.map((tone) => tone.id) as [string, ...string[]];

const reviewSchema = z.object({
  reviews: z
    .array(
      z.object({
        rating: z.number().int().min(1).max(5),
        text: z.string().trim().min(2).max(REVIEW_LIMITS.maxReviewChars),
      }),
    )
    .min(1)
    .max(REVIEW_LIMITS.maxReviews),
  tone: z.enum(toneIds).catch("profesyonel"),
  brandVoice: z.string().trim().max(REVIEW_LIMITS.maxBrandVoiceChars).optional().default(""),
});

const NO_STORE = { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" };

/**
 * POST /api/review/demo — ücretsiz örnek cevaplar.
 * Hiçbir API anahtarı kullanılmaz; her zaman yerel mock üretici çalışır.
 */
export async function POST(request: Request) {
  if (!isAllowedOrigin(request)) {
    return NextResponse.json({ ok: false, code: "FORBIDDEN" }, { status: 403, headers: NO_STORE });
  }
  if (!hasJsonContentType(request)) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 415, headers: NO_STORE });
  }
  const limited = consumeDemoLimit(clientIp(request));
  if (!limited.allowed) {
    return NextResponse.json(
      { ok: false, code: "RATE_LIMITED", limit: limited.limit },
      { status: 429, headers: NO_STORE },
    );
  }
  const parsedBody = await readBoundedJson(request);
  if (!parsedBody.ok) {
    return NextResponse.json(
      { ok: false, code: "VALIDATION_ERROR" },
      { status: parsedBody.reason === "too_large" ? 413 : 400, headers: NO_STORE },
    );
  }
  const parsed = reviewSchema.safeParse(parsedBody.body);
  if (!parsed.success) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 400, headers: NO_STORE });
  }
  const totalChars = parsed.data.reviews.reduce((sum, review) => sum + review.text.length, 0);
  if (totalChars > REVIEW_LIMITS.maxTotalChars) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 400, headers: NO_STORE });
  }

  const outcome = await generateReplies({
    reviews: parsed.data.reviews,
    tone: parsed.data.tone as (typeof TONES)[number]["id"],
    brandVoice: parsed.data.brandVoice,
    allowLive: false,
  });

  return NextResponse.json(
    {
      ok: true,
      mode: "demo",
      provider: "mock",
      model: "mock",
      replies: outcome.replies,
      meta: outcome.meta,
      serverMode: getConfig().mode,
    },
    { headers: NO_STORE },
  );
}
