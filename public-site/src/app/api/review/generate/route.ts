import { NextResponse } from "next/server";
import { z } from "zod";
import { REVIEW_LIMITS, TONES } from "@/config/review-assistant";
import { consumeGenerateLimit, generateReplies } from "@/lib/review-ai";
import {
  clientIp,
  hasJsonContentType,
  isAllowedOrigin,
  readBoundedJson,
} from "@/lib/review-http";

const toneIds = TONES.map((tone) => tone.id) as [string, ...string[]];

const generateSchema = z.object({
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
 * POST /api/review/generate — gerçek model (anahtar varsa) veya demo cevapları.
 * IP başına günlük 30 istek (REVIEW_DAILY_LIMIT_PER_IP ile değiştirilebilir).
 * Yorum metinleri saklanmaz/loglanmaz; yalnız istek sırasında işlenir.
 */
export async function POST(request: Request) {
  if (!isAllowedOrigin(request)) {
    return NextResponse.json({ ok: false, code: "FORBIDDEN" }, { status: 403, headers: NO_STORE });
  }
  if (!hasJsonContentType(request)) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 415, headers: NO_STORE });
  }

  const limit = consumeGenerateLimit(clientIp(request));
  const limitHeaders: Record<string, string> = {
    ...NO_STORE,
    "X-RateLimit-Limit": String(limit.limit),
    "X-RateLimit-Remaining": String(limit.remaining),
    "X-RateLimit-Reset": limit.resetAt,
    "X-RateLimit-Warning": limit.warning ? "true" : "false",
  };
  if (!limit.allowed) {
    return NextResponse.json(
      { ok: false, code: "RATE_LIMITED", scope: limit.scope, limit: limit.limit, resetAt: limit.resetAt },
      { status: 429, headers: limitHeaders },
    );
  }

  const parsedBody = await readBoundedJson(request);
  if (!parsedBody.ok) {
    return NextResponse.json(
      { ok: false, code: "VALIDATION_ERROR" },
      { status: parsedBody.reason === "too_large" ? 413 : 400, headers: limitHeaders },
    );
  }
  const parsed = generateSchema.safeParse(parsedBody.body);
  if (!parsed.success) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 400, headers: limitHeaders });
  }
  const totalChars = parsed.data.reviews.reduce((sum, review) => sum + review.text.length, 0);
  if (totalChars > REVIEW_LIMITS.maxTotalChars) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 400, headers: limitHeaders });
  }

  const outcome = await generateReplies({
    reviews: parsed.data.reviews,
    tone: parsed.data.tone as (typeof TONES)[number]["id"],
    brandVoice: parsed.data.brandVoice,
    allowLive: true,
  });

  return NextResponse.json(
    {
      ok: true,
      mode: outcome.mode,
      provider: outcome.provider,
      model: outcome.model,
      replies: outcome.replies,
      meta: {
        ...outcome.meta,
        limit: {
          used: limit.used,
          remaining: limit.remaining,
          limit: limit.limit,
          warning: limit.warning,
          resetAt: limit.resetAt,
        },
      },
    },
    { headers: limitHeaders },
  );
}
