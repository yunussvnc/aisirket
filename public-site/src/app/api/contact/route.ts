import { NextResponse } from "next/server";
import { z } from "zod";
import nodemailer from "nodemailer";
import { recordLead } from "@/lib/metrics";

const contactSchema = z.object({
  name: z.string().trim().min(2).max(100),
  email: z.string().trim().email().max(160),
  company: z.string().trim().max(120).optional().default(""),
  topic: z.string().trim().min(1).max(120),
  plan: z.string().trim().max(40).optional().default(""),
  // Mesaj isteğe bağlı: kısa yoldan dönüşümü engellememek için.
  message: z.string().trim().max(2000).optional().default(""),
  // Onay kutusu kaldırıldı; gönderim eylemi aydınlatma metniyle birlikte onay sayılır.
  consent: z.literal(true).optional(),
  website: z.string().max(200).optional().default(""),
});

const RATE_WINDOW_MS = 15 * 60 * 1000;
const RATE_MAX = 5;
const rateBucket = new Map<string, number[]>();
let globalAttempts: number[] = [];

function isRateLimited(ip: string): boolean {
  const now = Date.now();
  globalAttempts = globalAttempts.filter((ts) => now - ts < RATE_WINDOW_MS);
  // A single public instance may send at most 15 messages per window, even
  // when bots rotate IPs. The reverse proxy supplies x-real-ip itself.
  if (globalAttempts.length >= 15) return true;
  for (const [key, values] of rateBucket) {
    if (!values.some((ts) => now - ts < RATE_WINDOW_MS)) rateBucket.delete(key);
  }
  if (rateBucket.size >= 10000 && !rateBucket.has(ip)) return true;
  const timestamps = (rateBucket.get(ip) ?? []).filter(
    (ts) => now - ts < RATE_WINDOW_MS
  );
  if (timestamps.length >= RATE_MAX) {
    rateBucket.set(ip, timestamps);
    return true;
  }
  timestamps.push(now);
  globalAttempts.push(now);
  rateBucket.set(ip, timestamps);
  return false;
}

function escapeHtml(value: string): string {
  return value
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function stripHeaderBreaks(value: string): string {
  return value.replace(/[\r\n]+/g, " ").trim();
}

export async function POST(request: Request) {
  const origin = request.headers.get("origin");
  const allowedOrigin = process.env.NEXT_PUBLIC_SITE_URL || "https://butikai.online";
  if (origin && origin !== new URL(allowedOrigin).origin && origin !== new URL(request.url).origin) {
    return NextResponse.json({ ok: false, code: "FORBIDDEN" }, { status: 403 });
  }
  if (!request.headers.get("content-type")?.startsWith("application/json")) {
    return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 415 });
  }
  const ip = request.headers.get("x-real-ip")?.slice(0, 100) || "unknown";

  if (isRateLimited(ip)) {
    return NextResponse.json(
      { ok: false, code: "RATE_LIMITED" },
      { status: 429 }
    );
  }

  let body: unknown;
  try {
    // Bound streamed/chunked bodies too; Content-Length is not trustworthy.
    const reader = request.body?.getReader();
    if (!reader) throw new Error("missing_body");
    const chunks: Uint8Array[] = [];
    let size = 0;
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      size += value.byteLength;
      if (size > 16384) {
        await reader.cancel();
        return NextResponse.json({ ok: false, code: "VALIDATION_ERROR" }, { status: 413 });
      }
      chunks.push(value);
    }
    body = JSON.parse(Buffer.concat(chunks).toString("utf8"));
  } catch {
    return NextResponse.json(
      { ok: false, code: "VALIDATION_ERROR" },
      { status: 400 }
    );
  }

  const parsed = contactSchema.safeParse(body);
  if (!parsed.success) {
    return NextResponse.json(
      { ok: false, code: "VALIDATION_ERROR" },
      { status: 400 }
    );
  }

  const { name, email, company, topic, plan, message, website } = parsed.data;
  const messageText =
    message || `(Mesaj yazılmadı. Seçilen konu: ${topic}. Kişiyle bu konu üzerinden iletişime geçin.)`;

  // Honeypot trap for spam bots
  if (website.trim().length > 0) {
    return NextResponse.json(
      { ok: false, code: "VALIDATION_ERROR" },
      { status: 400 }
    );
  }

  const apiKey = process.env.RESEND_API_KEY?.trim();
  const toEmail = process.env.CONTACT_TO_EMAIL?.trim() || "yunusemree.sevinc@gmail.com";
  const gmailAddress = process.env.GMAIL_ADDRESS?.trim();
  const gmailPassword = process.env.GMAIL_APP_PASSWORD?.trim();
  const fromEmail =
    process.env.CONTACT_FROM_EMAIL?.trim() || "ButikAI <onboarding@resend.dev>";

  // Never pretend a submission succeeded when transport is not configured
  if ((!gmailAddress || !gmailPassword) && !apiKey) {
    return NextResponse.json(
      { ok: false, code: "NOT_CONFIGURED" },
      { status: 503 }
    );
  }

  // E-posta gönderilmeden önce kaydet: taşıma hatasında talep yine de CRM'e girer.
  // Kimlik e-posta+konudan türetilir; aynı kişi tekrar yazarsa worker tek kayıt oluşturur.
  try {
    await recordLead({ name, email, company, topic, plan, message });
  } catch {
    return NextResponse.json({ ok: false, code: "DELIVERY_FAILED" }, { status: 502 });
  }

  const safeSubject = `[ButikAI] ${stripHeaderBreaks(topic)} — ${stripHeaderBreaks(name)}`;
  const html = `
    <div style="font-family:system-ui,sans-serif;line-height:1.6;color:#0f172a">
      <h2 style="margin:0 0 12px">Yeni ButikAI İletişim Mesajı</h2>
      <p><strong>Ad Soyad:</strong> ${escapeHtml(name)}</p>
      <p><strong>E-posta:</strong> ${escapeHtml(email)}</p>
      ${company ? `<p><strong>İşletme:</strong> ${escapeHtml(company)}</p>` : ""}
      <p><strong>Konu:</strong> ${escapeHtml(topic)}</p>
      <hr style="border:none;border-top:1px solid #e2e8f0;margin:16px 0" />
      <p style="white-space:pre-wrap">${escapeHtml(messageText)}</p>
    </div>
  `;

  try {
    if (gmailAddress && gmailPassword) {
      const transport = nodemailer.createTransport({
        host: "smtp.gmail.com",
        port: 465,
        secure: true,
        auth: { user: gmailAddress, pass: gmailPassword },
        connectionTimeout: 10000,
        greetingTimeout: 10000,
        socketTimeout: 15000,
        disableFileAccess: true,
        disableUrlAccess: true,
        logger: false,
        debug: false,
      });
      const result = await transport.sendMail({
        from: { name: "ButikAI", address: gmailAddress },
        to: toEmail,
        replyTo: email,
        subject: safeSubject,
        text: `Ad: ${name}\nE-posta: ${email}\nİşletme: ${company}\nKonu: ${topic}\n\n${messageText}`,
        html,
      });
      if (!result.accepted?.length) throw new Error("not_accepted");
      return NextResponse.json({ ok: true }, { status: 200 });
    }
    const resendRes = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: {
        Authorization: `Bearer ${apiKey}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        from: fromEmail,
        to: [toEmail],
        reply_to: email,
        subject: safeSubject,
        html,
      }),
      signal: AbortSignal.timeout(15000),
    });

    if (!resendRes.ok) {
      return NextResponse.json(
        { ok: false, code: "DELIVERY_FAILED" },
        { status: 502 }
      );
    }

    return NextResponse.json({ ok: true }, { status: 200 });
  } catch {
    return NextResponse.json(
      { ok: false, code: "DELIVERY_FAILED" },
      { status: 502 }
    );
  }
}
