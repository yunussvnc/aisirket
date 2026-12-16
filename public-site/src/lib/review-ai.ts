/**
 * Yorum Asistanı sunucu tarafı AI katmanı.
 *
 * Güvenlik ve maliyet kuralları:
 * - API anahtarları yalnız sunucu ortamından okunur; istemciye, yanıta veya loglara yazılmaz.
 * - Anahtar yoksa veya sağlayıcı hata verirse "mock" (demo) moduna düşülür.
 * - Yorum metinleri saklanmaz, loglanmaz, analitiğe gönderilmez; yalnız istek sırasında işlenir.
 * - İstek sayacı yalnız gün + sayaç tutar; yorum içeriği tutmaz.
 */

import { REVIEW_LIMITS, type ReviewInput, type ToneId } from "@/config/review-assistant";

export type ProviderId = "claude" | "gemini" | "mock";
export type RequestedProvider = "auto" | "claude" | "gemini" | "mock";

export interface ReviewAiConfig {
  requested: RequestedProvider;
  provider: ProviderId;
  mode: "live" | "demo";
  claude: { model: string; available: boolean };
  gemini: { model: string; fallbackModel: string; available: boolean };
}

const DEFAULT_CLAUDE_MODEL = "claude-haiku-5-5";
const DEFAULT_GEMINI_MODEL = "gemini-3.5-flash-lite";
const DEFAULT_GEMINI_FALLBACK_MODEL = "gemini-3.1-flash-lite";
const MODEL_PATTERN = /^[A-Za-z0-9][A-Za-z0-9._:/-]{0,99}$/;
/** Tek bir sağlayıcı denemesi için üst sınır. */
const REQUEST_TIMEOUT_MS = 15_000;
/** Sağlayıcı denemelerinin toplam süre bütçesi; aşılırsa demo moduna düşülür. */
const TOTAL_BUDGET_MS = 32_000;
/** Model başına deneme sayısı (503/429 gibi geçici hatalarda kısa beklemeyle tekrar). */
const ATTEMPTS_PER_MODEL = 2;

/** 1 milyon token başına yaklaşık USD; maliyet meta'sı tahminidir, fatura yerine geçmez. */
const PRICING: Record<"claude" | "gemini", { inputPerM: number; outputPerM: number }> = {
  claude: { inputPerM: 1.0, outputPerM: 5.0 },
  gemini: { inputPerM: 0.1, outputPerM: 0.4 },
};

export const SYSTEM_PROMPT = [
  "You write public replies to customer reviews on behalf of a small business.",
  "",
  "Rules:",
  "- Write exactly one reply for each review, in the SAME language as that review.",
  "- Each reply MUST be 40-90 words (strict minimum 40 words, maximum 90 words; count every word before finalizing). Keep it natural and human, with no markdown or emojis unless the review uses them.",
  "- Follow the requested tone and the brand voice description as a style guide only. NEVER quote or copy the brand voice text verbatim.",
  "- NEVER promise or mention refunds, returns, discounts, coupons, free shipping, compensation, price changes, or delivery dates. If the customer asks for one, thank them, acknowledge the issue and say the team will follow up through the business's contact channels.",
  "- Never blame, argue with, or accuse the customer. Apologize sincerely for bad experiences.",
  "- Do not invent facts: no order numbers, personal names, dates, policies, or medical/legal claims.",
  "- Never mention that the reply was written by AI or that you are a language model.",
  "- Positive reviews (4-5 stars): thank the reviewer and mention something specific they praised.",
  "- Neutral reviews (3 stars): thank them, acknowledge both what worked and what fell short.",
  "- Critical reviews (1-2 stars): apologize for the experience, show the issue is taken seriously, and invite them to contact the team.",
  "- Output ONLY valid JSON in the form {\"replies\":[\"...\",\"...\"]} with exactly one string per review, in the same order as the reviews. No code fences, no explanations, no extra keys.",
].join("\n");

function cleanModel(value: string | undefined, fallback: string): string {
  const model = (value ?? "").trim();
  return MODEL_PATTERN.test(model) ? model : fallback;
}

function readEnv(name: string): string {
  return (process.env[name] ?? "").trim();
}

export function getConfig(): ReviewAiConfig {
  const rawRequested = readEnv("REVIEW_AI_PROVIDER").toLowerCase();
  const requested: RequestedProvider = ["auto", "claude", "gemini", "mock"].includes(rawRequested)
    ? (rawRequested as RequestedProvider)
    : "auto";
  const claudeKey = readEnv("REVIEW_ANTHROPIC_API_KEY") || readEnv("ANTHROPIC_API_KEY");
  const geminiKey = readEnv("REVIEW_GEMINI_API_KEY") || readEnv("GEMINI_API_KEY");
  const claudeModel = cleanModel(readEnv("REVIEW_CLAUDE_MODEL"), DEFAULT_CLAUDE_MODEL);
  const geminiModel = cleanModel(readEnv("REVIEW_GEMINI_MODEL"), DEFAULT_GEMINI_MODEL);
  const rawFallback = readEnv("REVIEW_GEMINI_FALLBACK_MODEL").toLowerCase();
  const geminiFallbackModel =
    rawFallback === "none" || rawFallback === "off"
      ? ""
      : cleanModel(rawFallback, DEFAULT_GEMINI_FALLBACK_MODEL);

  let provider: ProviderId;
  if (requested === "mock") provider = "mock";
  else if (requested === "claude") provider = claudeKey ? "claude" : "mock";
  else if (requested === "gemini") provider = geminiKey ? "gemini" : "mock";
  else provider = claudeKey ? "claude" : geminiKey ? "gemini" : "mock";

  return {
    requested,
    provider,
    mode: provider === "mock" ? "demo" : "live",
    claude: { model: claudeModel, available: Boolean(claudeKey) },
    gemini: { model: geminiModel, fallbackModel: geminiFallbackModel, available: Boolean(geminiKey) },
  };
}

export function publicHealth() {
  const cfg = getConfig();
  return {
    ok: true,
    provider: cfg.provider,
    mode: cfg.mode,
    requested: cfg.requested,
    keys: { anthropic: cfg.claude.available, gemini: cfg.gemini.available },
    models: { claude: cfg.claude.model, gemini: cfg.gemini.model, geminiFallback: cfg.gemini.fallbackModel || null },
    limits: {
      perIpDaily: dailyLimit("REVIEW_DAILY_LIMIT_PER_IP", REVIEW_LIMITS.perIpDaily),
      globalDaily: dailyLimit("REVIEW_DAILY_LIMIT_GLOBAL", REVIEW_LIMITS.globalDaily),
      warnRatio: REVIEW_LIMITS.warnRatio,
      maxReviews: REVIEW_LIMITS.maxReviews,
    },
    privacy: "Yorum metinleri saklanmaz, loglanmaz ve analitiğe gönderilmez.",
  };
}

function dailyLimit(name: string, fallback: number): number {
  const parsed = Number.parseInt(readEnv(name), 10);
  return Number.isFinite(parsed) && parsed > 0 ? Math.min(parsed, 10_000) : fallback;
}

/* ------------------------------------------------------------------ */
/* Toleranslı JSON ayrıştırma                                          */
/* ------------------------------------------------------------------ */

function fitReplies(list: string[], expected: number): string[] | null {
  const cleaned = list
    .map((item) => item.replace(/^["'“”]+|["'“”]+$/g, "").trim().slice(0, 1500))
    .filter(Boolean);
  if (cleaned.length === expected) return cleaned;
  if (cleaned.length > expected) return cleaned.slice(0, expected);
  return null;
}

/** Model çıktısından code fence ve fazla metni temizleyip `replies` dizisini çıkarır. */
export function parseReplies(raw: string, expected: number): string[] | null {
  if (!raw || expected < 1) return null;
  let text = raw.replace(/^\uFEFF/, "").trim();
  const fence = /```(?:json)?\s*([\s\S]*?)```/i.exec(text);
  if (fence) text = fence[1].trim();
  const start = text.indexOf("{");
  const end = text.lastIndexOf("}");
  const candidate = start >= 0 && end > start ? text.slice(start, end + 1) : text;

  try {
    const parsed: unknown = JSON.parse(candidate);
    if (parsed && typeof parsed === "object" && !Array.isArray(parsed)) {
      const replies = (parsed as { replies?: unknown }).replies;
      if (Array.isArray(replies)) {
        const strings = replies.filter((item): item is string => typeof item === "string");
        const fitted = fitReplies(strings, expected);
        if (fitted) return fitted;
      }
    }
  } catch {
    // Aşağıdaki gevşek ayrıştırmayı dene.
  }

  const block = /"replies"\s*:\s*\[([\s\S]*?)\]\s*\}?/i.exec(text);
  if (block) {
    const items: string[] = [];
    const literal = /"((?:[^"\\]|\\.)*)"/g;
    let match: RegExpExecArray | null;
    while ((match = literal.exec(block[1])) !== null) {
      try {
        const value = JSON.parse(`"${match[1]}"`) as unknown;
        if (typeof value === "string" && value.trim()) items.push(value.trim());
      } catch {
        // Bozuk dizeyi atla.
      }
    }
    const fitted = fitReplies(items, expected);
    if (fitted) return fitted;
  }
  return null;
}

/* ------------------------------------------------------------------ */
/* Mock (demo) yanıtları                                               */
/* ------------------------------------------------------------------ */

type Bucket = "positive" | "neutral" | "negative";
type Style = "warm" | "formal" | "plain" | "playful";
type Lang = "tr" | "en";

function bucketFor(rating: number): Bucket {
  if (rating <= 2) return "negative";
  if (rating === 3) return "neutral";
  return "positive";
}

function detectLang(text: string): Lang {
  if (/[çğıöşüÇĞİÖŞÜ]/.test(text)) return "tr";
  const words = text.toLowerCase().split(/[^a-zçğıöşü]+/).filter(Boolean);
  const trWords = new Set([
    "ve", "ama", "için", "çok", "bir", "değil", "güzel", "güzeldi", "değildi", "istiyorum",
    "ürün", "kargo", "servis", "geldi", "yorum", "teşekkürler", "fakat", "ancak", "çünkü",
  ]);
  const hits = words.filter((word) => trWords.has(word)).length;
  return hits >= 2 || (words.length > 0 && hits / words.length >= 0.15) ? "tr" : "en";
}

function styleFor(tone: ToneId, brandVoice: string): Style {
  const voice = brandVoice.toLocaleLowerCase("tr");
  const playful = /espri|eğlence|hareket|canlı|enerjik|neşe|genç/.test(voice);
  const formal = /resmi|kurumsal|profesyonel|ciddi|ölçülü|mesafeli/.test(voice);
  const plain = /sade|net|kısa|yalın|minimal/.test(voice);
  const warm = /samimi|sıcak|içten|güler|pozitif|şefkat/.test(voice);
  if (tone === "enerjik") return "playful";
  if (tone === "resmi") return "formal";
  if (tone === "profesyonel") return formal ? "formal" : "warm";
  if (tone === "sade") return "plain";
  if (playful) return "playful";
  if (formal) return "formal";
  if (plain) return "plain";
  if (warm) return "warm";
  return "warm";
}

interface MockPack {
  openers: Record<Style, string>;
  closers: Record<Style, string>;
  positive: { body: string };
  neutral: { body: string };
  negative: { body: string };
}

const MOCK: Record<Lang, MockPack> = {
  tr: {
    openers: {
      warm: "Bizi tercih ettiğiniz ve deneyiminizi bizimle paylaştığınız için çok teşekkür ederiz.",
      formal: "Değerlendirmeniz ve işletmemizi tercih ettiğiniz için teşekkür ederiz.",
      plain: "Yorumunuz için teşekkür ederiz.",
      playful: "Böyle güzel bir yorum okumak günümüzü gerçekten güzelleştirdi, teşekkürler!",
    },
    closers: {
      warm: "Görüşlerinizi paylaşmaya devam ederseniz çok seviniriz; sizi yeniden ağırlamak isteriz.",
      formal: "Sizi yeniden ağırlamaktan memnuniyet duyarız.",
      plain: "Sizi yeniden ağırlamak isteriz.",
      playful: "Bir sonraki gelişinizde görüşmek üzere, kendinize iyi bakın!",
    },
    positive: {
      body: "Yazdıklarınız ekibimizi çok mutlu etti; özellikle beğendiğiniz noktaları duymak bize büyük moral verdi. Amacımız her misafirimizin aynı özenle ve keyifle ayrılması. Sizi yeniden ağırlamaktan ve aynı güzel deneyimi bir kez daha yaşatabilmekten mutluluk duyarız.",
    },
    neutral: {
      body: "Deneyiminizin tam beklediğiniz gibi olmaması bizi üzdü; olumlu bulduğunuz yanları da eksik kalan noktaları da dikkatle not aldık. Bu tür yorumlar hizmetimizi geliştirmemiz için çok değerli. Ekibimizle birlikte eksik kalan konuları değerlendirip bir sonraki deneyiminizde daha iyisini sunmak için çalışacağız. Bize ulaşmak istediğinizde her zaman yanınızdayız.",
    },
    negative: {
      body: "Yaşadığınız olumsuz deneyim için içtenlikle özür dileriz. Belirttiğiniz aksaklığı ciddiye alıyoruz; bu durumun tekrar yaşanmaması için ekibimizle birlikte değerlendirip gerekli adımları atacağız. Yaşadıklarınızın bizim için ne kadar önemli olduğunu bilmenizi isteriz. Konuyu birlikte gözden geçirmek için ekibimize ulaşabilirsiniz; anlayışınız ve geri bildiriminiz için teşekkür ederiz.",
    },
  },
  en: {
    openers: {
      warm: "Thank you so much for choosing us and for taking the time to share your experience.",
      formal: "Thank you for your review and for choosing our business.",
      plain: "Thank you for your feedback.",
      playful: "Reading a review like this honestly made our day, thank you!",
    },
    closers: {
      warm: "We would love to hear from you again and to welcome you back soon.",
      formal: "We would be glad to welcome you again.",
      plain: "We hope to see you again.",
      playful: "See you next time, take care!",
    },
    positive: {
      body: "Your kind words truly made our team's day, and it means a lot to hear which parts of your visit stood out. We care deeply about making sure every guest feels looked after from start to finish, and we will keep working to make each visit just as enjoyable.",
    },
    neutral: {
      body: "We are sorry your experience did not fully meet your expectations, and we have carefully noted both what you enjoyed and what fell short. Feedback like yours is valuable in helping us improve our service. Our team will review the points you raised and work on making your next visit better.",
    },
    negative: {
      body: "We sincerely apologize for the disappointing experience you had with us. We take your feedback seriously and will review what happened with our team so that it does not happen again. Please know that your experience matters a great deal to us. We would like to look into this with you, so please reach out to our team through our contact channels. Thank you for your understanding and for letting us know.",
    },
  },
};

function countWords(text: string): number {
  return text.trim().split(/\s+/).filter(Boolean).length;
}

/** Mock cevap: marka sesi metnini kopyalamaz; yalnız üslup seçimini etkiler. */
export function mockReply(review: ReviewInput, tone: ToneId, brandVoice: string): string {
  const lang = detectLang(review.text);
  const bucket = bucketFor(review.rating);
  const requested = styleFor(tone, brandVoice);
  // Olumsuz/nötr yorumda neşeli açılış kullanılmaz; üslup sıcak-profesyonel kalır.
  const style: Style = bucket === "positive" ? requested : requested === "playful" ? "warm" : requested;
  const pack = MOCK[lang];
  let reply = `${pack.openers[style]} ${pack[bucket].body} ${pack.closers[style]}`;

  if (tone === "sade") {
    // Sade ton: orta cümleyi kısalt, yine 40 kelimenin altına düşme.
    reply = reply.replace(pack[bucket].body, pack[bucket].body.split(". ").slice(0, 2).join(". ") + ".");
  }
  if (countWords(reply) < 40) {
    reply = `${reply} ${lang === "tr" ? "Düşüncelerinizi bizimle paylaştığınız için ayrıca teşekkür ederiz." : "Thank you again for sharing your thoughts with us."}`;
  }
  return reply;
}

export function mockReplies(reviews: ReviewInput[], tone: ToneId, brandVoice: string): string[] {
  return reviews.map((review) => mockReply(review, tone, brandVoice));
}

/* ------------------------------------------------------------------ */
/* Sağlayıcı çağrıları                                                 */
/* ------------------------------------------------------------------ */

export interface ModelUsage {
  inputTokens: number;
  outputTokens: number;
}

export interface ProviderResult {
  raw: string;
  usage: ModelUsage | null;
}

export function estimateTokens(inputChars: number, replyCount: number): ModelUsage {
  return {
    inputTokens: Math.max(1, Math.ceil(inputChars / 4)),
    outputTokens: Math.max(1, replyCount * 120),
  };
}

export function estimateCostUsd(
  provider: "claude" | "gemini",
  usage: ModelUsage,
): number {
  const price = PRICING[provider];
  const usd = (usage.inputTokens * price.inputPerM + usage.outputTokens * price.outputPerM) / 1_000_000;
  return Math.round(usd * 1_000_000) / 1_000_000;
}

function buildUserPayload(reviews: ReviewInput[], tone: ToneId, brandVoice: string): string {
  const toneHint: Record<ToneId, string> = {
    samimi: "warm and friendly",
    profesyonel: "professional and measured",
    sade: "plain and concise",
    resmi: "formal and corporate",
    enerjik: "lively and upbeat",
  };
  return JSON.stringify({
    task: `Write ${reviews.length} review ${reviews.length === 1 ? "reply" : "replies"} in the same order as the reviews.`,
    wordCountRule: "Every reply must be 40-90 words (never fewer than 40). Count words and expand with a relevant, non-promissory sentence if short.",
    tone,
    toneHint: toneHint[tone],
    brandVoice: brandVoice.trim() || "(not specified — use a natural, warm small-business voice)",
    reviews: reviews.map((review) => ({ rating: review.rating, text: review.text })),
  });
}

function asRecord(value: unknown): Record<string, unknown> | null {
  return value && typeof value === "object" && !Array.isArray(value)
    ? (value as Record<string, unknown>)
    : null;
}

async function callClaude(
  apiKey: string,
  model: string,
  userPayload: string,
): Promise<ProviderResult> {
  const response = await fetch("https://api.anthropic.com/v1/messages", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      "x-api-key": apiKey,
      "anthropic-version": "2023-06-01",
    },
    body: JSON.stringify({
      model,
      max_tokens: 2048,
      temperature: 0.6,
      system: SYSTEM_PROMPT,
      messages: [{ role: "user", content: userPayload }],
    }),
    signal: AbortSignal.timeout(REQUEST_TIMEOUT_MS),
    cache: "no-store",
  });
  if (!response.ok) throw new Error(`claude_http_${response.status}`);
  const data = asRecord(await response.json());
  if (!data) throw new Error("claude_invalid");
  const content = Array.isArray(data.content) ? data.content : [];
  const raw = content
    .map((block) => {
      const item = asRecord(block);
      return item && item.type === "text" && typeof item.text === "string" ? item.text : "";
    })
    .join("");
  const usage = asRecord(data.usage);
  return {
    raw,
    usage:
      usage && typeof usage.input_tokens === "number" && typeof usage.output_tokens === "number"
        ? { inputTokens: usage.input_tokens, outputTokens: usage.output_tokens }
        : null,
  };
}

async function callGemini(
  apiKey: string,
  model: string,
  userPayload: string,
  timeoutMs = REQUEST_TIMEOUT_MS,
): Promise<ProviderResult> {
  const response = await fetch(
    `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:generateContent`,
    {
      method: "POST",
      headers: { "content-type": "application/json", "x-goog-api-key": apiKey },
      body: JSON.stringify({
        systemInstruction: { parts: [{ text: SYSTEM_PROMPT }] },
        contents: [{ role: "user", parts: [{ text: userPayload }] }],
        generationConfig: {
          temperature: 0.6,
          maxOutputTokens: 2048,
          responseMimeType: "application/json",
        },
      }),
      signal: AbortSignal.timeout(Math.max(1_000, timeoutMs)),
      cache: "no-store",
    },
  );
  if (!response.ok) throw new Error(`gemini_http_${response.status}`);
  const data = asRecord(await response.json());
  if (!data) throw new Error("gemini_invalid");
  const candidates = Array.isArray(data.candidates) ? data.candidates : [];
  const first = asRecord(candidates[0]);
  const content = first ? asRecord(first.content) : null;
  const parts = content && Array.isArray(content.parts) ? content.parts : [];
  const raw = parts
    .map((part) => {
      const item = asRecord(part);
      return item && typeof item.text === "string" ? item.text : "";
    })
    .join("");
  const usage = asRecord(data.usageMetadata);
  return {
    raw,
    usage:
      usage &&
      typeof usage.promptTokenCount === "number" &&
      typeof usage.candidatesTokenCount === "number"
        ? { inputTokens: usage.promptTokenCount, outputTokens: usage.candidatesTokenCount }
        : null,
  };
}

/** 429 ve 5xx ile ağ/zaman aşımı hataları geçici sayılır; 4xx (400/401/403/404) kalıcıdır. */
function isTransientProviderError(error: unknown): boolean {
  if (!(error instanceof Error)) return false;
  const status = /^gemini_http_(\d{3})$/.exec(error.message);
  if (status) {
    const code = Number(status[1]);
    return code === 429 || code >= 500;
  }
  if (error.name === "TimeoutError" || error.name === "AbortError") return true;
  return error.name === "TypeError";
}

function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * Gemini çağrısı: birincil model yoğun/hatalıysa kısa beklemeyle tekrar dener,
 * ardından yedek modele geçer. Toplam süre TOTAL_BUDGET_MS ile sınırlıdır.
 */
async function callGeminiWithFallback(
  apiKey: string,
  cfg: ReviewAiConfig,
  userPayload: string,
): Promise<{ result: ProviderResult; model: string }> {
  const models = [cfg.gemini.model, cfg.gemini.fallbackModel].filter(
    (model, index, list): model is string => Boolean(model) && list.indexOf(model) === index,
  );
  const deadline = Date.now() + TOTAL_BUDGET_MS;
  let lastError: unknown = new Error("gemini_no_model");
  for (const model of models) {
    for (let attempt = 0; attempt < ATTEMPTS_PER_MODEL; attempt += 1) {
      const remaining = deadline - Date.now();
      if (remaining < 1_500) throw lastError;
      try {
        const result = await callGemini(
          apiKey,
          model,
          userPayload,
          Math.min(REQUEST_TIMEOUT_MS, remaining),
        );
        return { result, model };
      } catch (error) {
        lastError = error;
        if (!isTransientProviderError(error)) break;
        if (attempt + 1 < ATTEMPTS_PER_MODEL) await sleep(350 * (attempt + 1));
      }
    }
  }
  throw lastError;
}

/* ------------------------------------------------------------------ */
/* Günlük istek sayaçları (yalnız sayı; yorum metni tutulmaz)          */
/* ------------------------------------------------------------------ */

interface DayBucket {
  day: string;
  count: number;
}

const ipDaily = new Map<string, DayBucket>();
let globalDaily: DayBucket = { day: "", count: 0 };
const ipHourly = new Map<string, { hour: string; count: number }>();
const DEMO_HOURLY_PER_IP = 60;

function dayKey(now: Date): string {
  return now.toISOString().slice(0, 10);
}

function hourKey(now: Date): string {
  return now.toISOString().slice(0, 13);
}

export interface LimitResult {
  allowed: boolean;
  scope: "ip" | "global";
  limit: number;
  used: number;
  remaining: number;
  warning: boolean;
  resetAt: string;
}

export function consumeGenerateLimit(ip: string, now = new Date()): LimitResult {
  const day = dayKey(now);
  const limit = dailyLimit("REVIEW_DAILY_LIMIT_PER_IP", REVIEW_LIMITS.perIpDaily);
  const globalLimit = dailyLimit("REVIEW_DAILY_LIMIT_GLOBAL", REVIEW_LIMITS.globalDaily);
  if (globalDaily.day !== day) globalDaily = { day, count: 0 };
  if (ipDaily.size > 5000) {
    for (const [key, bucket] of ipDaily) if (bucket.day !== day) ipDaily.delete(key);
  }
  let bucket = ipDaily.get(ip);
  if (!bucket || bucket.day !== day) {
    bucket = { day, count: 0 };
    ipDaily.set(ip, bucket);
  }
  const resetAt = new Date(Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate() + 1)).toISOString();
  if (bucket.count >= limit) {
    return { allowed: false, scope: "ip", limit, used: bucket.count, remaining: 0, warning: true, resetAt };
  }
  if (globalDaily.count >= globalLimit) {
    return { allowed: false, scope: "global", limit: globalLimit, used: globalDaily.count, remaining: 0, warning: true, resetAt };
  }
  bucket.count += 1;
  globalDaily.count += 1;
  const remaining = Math.max(0, limit - bucket.count);
  return {
    allowed: true,
    scope: "ip",
    limit,
    used: bucket.count,
    remaining,
    warning: bucket.count / limit >= REVIEW_LIMITS.warnRatio,
    resetAt,
  };
}

/** Ücretsiz demo uç noktası için hafif saatlik sınır (mock yanıtlar maliyetsizdir). */
export function consumeDemoLimit(ip: string, now = new Date()): { allowed: boolean; limit: number; remaining: number } {
  const hour = hourKey(now);
  if (ipHourly.size > 5000) {
    for (const [key, bucket] of ipHourly) if (bucket.hour !== hour) ipHourly.delete(key);
  }
  let bucket = ipHourly.get(ip);
  if (!bucket || bucket.hour !== hour) {
    bucket = { hour, count: 0 };
    ipHourly.set(ip, bucket);
  }
  if (bucket.count >= DEMO_HOURLY_PER_IP) {
    return { allowed: false, limit: DEMO_HOURLY_PER_IP, remaining: 0 };
  }
  bucket.count += 1;
  return { allowed: true, limit: DEMO_HOURLY_PER_IP, remaining: DEMO_HOURLY_PER_IP - bucket.count };
}

export function resetRateLimits(): void {
  ipDaily.clear();
  ipHourly.clear();
  globalDaily = { day: "", count: 0 };
}

/* ------------------------------------------------------------------ */
/* Ana üretim fonksiyonu                                               */
/* ------------------------------------------------------------------ */

export interface GenerateOutcome {
  provider: ProviderId;
  mode: "live" | "demo";
  model: string;
  replies: string[];
  meta: {
    estimated_cost_usd: number;
    input_tokens: number;
    output_tokens: number;
    replies_count: number;
    fallback: "provider_error" | "model_format" | null;
  };
}

export async function generateReplies(params: {
  reviews: ReviewInput[];
  tone: ToneId;
  brandVoice: string;
  allowLive: boolean;
}): Promise<GenerateOutcome> {
  const { reviews, tone, brandVoice, allowLive } = params;
  const cfg = getConfig();
  const inputChars = reviews.reduce((sum, review) => sum + review.text.length, 0) + SYSTEM_PROMPT.length + brandVoice.length;
  const estimate = estimateTokens(inputChars, reviews.length);

  const demo = (fallback: "provider_error" | "model_format" | null): GenerateOutcome => ({
    provider: "mock",
    mode: "demo",
    model: "mock",
    replies: mockReplies(reviews, tone, brandVoice),
    meta: {
      estimated_cost_usd: 0,
      input_tokens: estimate.inputTokens,
      output_tokens: estimate.outputTokens,
      replies_count: reviews.length,
      fallback,
    },
  });

  if (!allowLive || cfg.provider === "mock") return demo(null);

  const userPayload = buildUserPayload(reviews, tone, brandVoice);
  let result: ProviderResult;
  let usedModel = cfg.provider === "claude" ? cfg.claude.model : cfg.gemini.model;
  try {
    if (cfg.provider === "claude") {
      const key = readEnv("REVIEW_ANTHROPIC_API_KEY") || readEnv("ANTHROPIC_API_KEY");
      result = await callClaude(key, cfg.claude.model, userPayload);
    } else {
      const key = readEnv("REVIEW_GEMINI_API_KEY") || readEnv("GEMINI_API_KEY");
      const attempt = await callGeminiWithFallback(key, cfg, userPayload);
      result = attempt.result;
      usedModel = attempt.model;
    }
  } catch {
    return demo("provider_error");
  }

  const replies = parseReplies(result.raw, reviews.length);
  if (!replies) return demo("model_format");

  const usage = result.usage ?? estimate;
  const model = usedModel;
  return {
    provider: cfg.provider,
    mode: "live",
    model,
    replies,
    meta: {
      estimated_cost_usd: estimateCostUsd(cfg.provider, usage),
      input_tokens: usage.inputTokens,
      output_tokens: usage.outputTokens,
      replies_count: replies.length,
      fallback: null,
    },
  };
}
