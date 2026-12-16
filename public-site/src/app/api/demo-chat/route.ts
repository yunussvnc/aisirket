import { NextResponse } from "next/server";
import { z } from "zod";
import {
  DEMO_AI_LIMITS,
  consumeDemoAiLimit,
  generateDemoReply,
  isChatDemoSlug,
  isDemoAiEnabled,
} from "@/lib/demo-ai";
import { clientIp, hasJsonContentType, isAllowedOrigin, readBoundedJson } from "@/lib/review-http";

const NO_STORE = { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" };

const bodySchema = z.object({
  slug: z.string().min(1).max(60),
  locale: z.enum(["tr", "en"]).catch("tr"),
  turns: z
    .array(
      z.object({
        role: z.enum(["user", "assistant"]),
        text: z.string().trim().min(1).max(DEMO_AI_LIMITS.maxAssistantChars),
      }),
    )
    .min(1)
    .max(DEMO_AI_LIMITS.maxTurns),
});

/** GET: yapay zekâ cevabı açık mı? (Anahtar ya da ayar bilgisi dönmez.) */
export function GET() {
  return NextResponse.json({ enabled: isDemoAiEnabled() }, { headers: NO_STORE });
}

/**
 * POST /api/demo-chat — sohbet demosunda eşleşmeyen serbest metne yapay zekâ cevabı.
 * DEMO_AI_ENABLED=true değilse hiçbir sağlayıcı çağrılmaz. IP başına ve genel günlük sınır vardır.
 */
export async function POST(request: Request) {
  if (!isAllowedOrigin(request)) {
    return NextResponse.json({ ok: false, code: "FORBIDDEN" }, { status: 403, headers: NO_STORE });
  }
  if (!hasJsonContentType(request)) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 415, headers: NO_STORE });
  }
  if (!isDemoAiEnabled()) {
    return NextResponse.json({ ok: false, code: "AI_DISABLED" }, { headers: NO_STORE });
  }

  const parsedBody = await readBoundedJson(request, 8_192);
  if (!parsedBody.ok) {
    return NextResponse.json(
      { ok: false, code: "VALIDATION_ERROR" },
      { status: parsedBody.reason === "too_large" ? 413 : 400, headers: NO_STORE },
    );
  }
  const parsed = bodySchema.safeParse(parsedBody.body);
  if (!parsed.success || !isChatDemoSlug(parsed.data.slug)) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 400, headers: NO_STORE });
  }
  const { slug, locale, turns } = parsed.data;
  const last = turns[turns.length - 1];
  if (last.role !== "user" || last.text.length > DEMO_AI_LIMITS.maxUserChars || turns[0].role !== "user") {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 400, headers: NO_STORE });
  }

  const limit = consumeDemoAiLimit(clientIp(request));
  if (!limit.allowed) {
    return NextResponse.json(
      { ok: false, code: "RATE_LIMITED", scope: limit.scope },
      { status: 429, headers: NO_STORE },
    );
  }

  const outcome = await generateDemoReply(slug, locale, turns);
  if (!outcome.ok) {
    return NextResponse.json({ ok: false, code: outcome.code }, { headers: NO_STORE });
  }
  return NextResponse.json(
    { ok: true, reply: outcome.reply, remaining: limit.remaining },
    { headers: NO_STORE },
  );
}
