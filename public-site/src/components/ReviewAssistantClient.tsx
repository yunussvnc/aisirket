"use client";

import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import Link from "next/link";
import {
  ArrowRight,
  BadgeCheck,
  Check,
  Copy,
  Loader2,
  Pencil,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  Star,
} from "lucide-react";
import seoData from "@/config/review-seo.json";
import {
  REVIEW_FAQ,
  REVIEW_HOW_IT_WORKS,
  REVIEW_LIMITS,
  REVIEW_PLANS,
  REVIEW_PLATFORMS,
  REVIEW_VOLUMES,
  SAMPLE_REVIEWS,
  TONES,
  badgeForRating,
  formatTry,
  formatUsd,
  parseReviewLines,
  ratingStars,
  type ReviewInput,
  type ToneId,
} from "@/config/review-assistant";
import { track } from "@/lib/track-client";

interface HealthResponse {
  provider: string;
  mode: "live" | "demo";
  keys: { anthropic: boolean; gemini: boolean };
  models: { claude: string; gemini: string };
  limits: { perIpDaily: number; globalDaily: number; warnRatio: number };
}

interface ResultMeta {
  mode: "live" | "demo";
  provider: string;
  model: string;
  estimated_cost_usd: number;
  replies_count: number;
  fallback: string | null;
  limit?: { used: number; remaining: number; limit: number; warning: boolean };
}

interface ResultItem {
  review: ReviewInput;
  reply: string;
  approved: boolean;
  editing: boolean;
  busy: boolean;
  error: string;
}

interface ApiReply {
  ok: boolean;
  code?: string;
  mode?: "live" | "demo";
  provider?: string;
  model?: string;
  replies?: string[];
  meta?: ResultMeta;
}

const CARD = "rounded-[14px] border border-white/10 bg-white/[0.035]";
const LABEL = "mb-1.5 block text-sm font-medium text-[var(--ink)]";
const INPUT =
  "w-full rounded-[14px] border border-white/15 bg-[#15110f]/80 px-4 py-3 text-sm text-[var(--ink)] placeholder:text-[var(--ink-faint)] focus:border-[var(--accent)] focus:outline-none";

function badgeClasses(kind: "kritik" | "incele" | "olumlu"): string {
  if (kind === "kritik") return "border-red-400/40 bg-red-400/10 text-red-200";
  if (kind === "incele") return "border-amber-300/40 bg-amber-300/10 text-amber-100";
  return "border-emerald-400/40 bg-emerald-400/10 text-emerald-200";
}

function formatCost(usd: number): string {
  if (usd <= 0) return "$0";
  return formatUsd(usd);
}

export function ReviewAssistantClient() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [rawText, setRawText] = useState(SAMPLE_REVIEWS);
  const [tone, setTone] = useState<ToneId>("profesyonel");
  const [brandVoice, setBrandVoice] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [results, setResults] = useState<ResultItem[]>([]);
  const [meta, setMeta] = useState<ResultMeta | null>(null);
  const resultsRef = useRef<HTMLDivElement | null>(null);

  // Erken erişim formu durumu
  const [leadEmail, setLeadEmail] = useState("");
  const [leadPlatform, setLeadPlatform] = useState<string>(REVIEW_PLATFORMS[0]);
  const [leadVolume, setLeadVolume] = useState<string>(REVIEW_VOLUMES[1]);
  const [leadPain, setLeadPain] = useState("");
  const [leadWebsite, setLeadWebsite] = useState("");
  const [leadState, setLeadState] = useState<"idle" | "sending" | "done" | "error">("idle");
  const [leadError, setLeadError] = useState("");

  useEffect(() => {
    let active = true;
    fetch("/api/review/health", { cache: "no-store" })
      .then((response) => (response.ok ? response.json() : null))
      .then((data: HealthResponse | null) => {
        if (active && data) setHealth(data);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const runGenerate = useCallback(
    async (reviews: ReviewInput[], targetIndex?: number) => {
      setError("");
      const payload = {
        reviews,
        tone,
        brandVoice: brandVoice.trim().slice(0, REVIEW_LIMITS.maxBrandVoiceChars),
      };
      const response = await fetch("/api/review/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
      const data = (await response.json().catch(() => null)) as ApiReply | null;
      if (!response.ok || !data?.ok || !Array.isArray(data.replies)) {
        if (data?.code === "RATE_LIMITED") {
          throw new Error(
            `Günlük ücretsiz deneme sınırına ulaştınız (${health?.limits.perIpDaily ?? REVIEW_LIMITS.perIpDaily} istek). Yarın tekrar deneyebilirsiniz.`,
          );
        }
        throw new Error("Taslaklar şu anda üretilemedi. Lütfen biraz sonra tekrar deneyin.");
      }
      if (targetIndex !== undefined) {
        const reply = data.replies[0] ?? "";
        setResults((current) =>
          current.map((item, index) =>
            index === targetIndex
              ? { ...item, reply, approved: false, editing: false, busy: false, error: "" }
              : item,
          ),
        );
      } else {
        setResults(
          reviews.map((review, index) => ({
            review,
            reply: data.replies?.[index] ?? "",
            approved: false,
            editing: false,
            busy: false,
            error: "",
          })),
        );
      }
      if (data.meta) setMeta({ ...data.meta, mode: data.mode ?? data.meta.mode });
    },
    [brandVoice, health, tone],
  );

  async function handleGenerate(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (loading) return;
    const { reviews, invalid } = parseReviewLines(rawText);
    if (reviews.length === 0) {
      setError("En az bir yorum yazın. Biçim: 5 | yorum metni");
      return;
    }
    if (rawText.length > REVIEW_LIMITS.maxTotalChars) {
      setError(`Yorumların toplamı en fazla ${REVIEW_LIMITS.maxTotalChars} karakter olabilir.`);
      return;
    }
    if (invalid.length > 0 && reviews.length === 0) {
      setError("Yorum satırları okunamadı. Her satırı 5 | yorum metni biçiminde yazın.");
      return;
    }
    setLoading(true);
    setResults([]);
    setMeta(null);
    try {
      await runGenerate(reviews);
      track({ t: "cta", p: "/yorum-asistani", plan: "review-demo" });
      window.setTimeout(() => resultsRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Bir hata oluştu.");
    } finally {
      setLoading(false);
    }
  }

  async function handleRegenerate(index: number) {
    const item = results[index];
    if (!item || item.busy) return;
    setResults((current) =>
      current.map((entry, i) => (i === index ? { ...entry, busy: true, error: "" } : entry)),
    );
    try {
      await runGenerate([item.review], index);
    } catch (err) {
      const message = err instanceof Error ? err.message : "Yeniden üretilemedi.";
      setResults((current) =>
        current.map((entry, i) => (i === index ? { ...entry, busy: false, error: message } : entry)),
      );
    }
  }

  async function handleApprove(index: number) {
    const item = results[index];
    if (!item) return;
    try {
      await navigator.clipboard.writeText(item.reply);
    } catch {
      // Pano izni yoksa onay yine de işaretlenir; kullanıcı metni elle kopyalayabilir.
    }
    setResults((current) =>
      current.map((entry, i) =>
        i === index ? { ...entry, approved: true, editing: false, error: "" } : entry,
      ),
    );
  }

  function handleEdit(index: number) {
    setResults((current) =>
      current.map((entry, i) =>
        i === index ? { ...entry, editing: !entry.editing, approved: false } : entry,
      ),
    );
  }

  function handleReplyChange(index: number, value: string) {
    setResults((current) =>
      current.map((entry, i) => (i === index ? { ...entry, reply: value, approved: false } : entry)),
    );
  }

  async function handleLeadSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (leadState === "sending") return;
    setLeadError("");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(leadEmail.trim())) {
      setLeadError("Geçerli bir e-posta adresi yazın.");
      return;
    }
    setLeadState("sending");
    try {
      const response = await fetch("/api/review/lead", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: leadEmail.trim(),
          platform: leadPlatform,
          volume: leadVolume,
          pain: leadPain.trim(),
          website: leadWebsite,
        }),
      });
      const data = (await response.json().catch(() => null)) as { ok?: boolean; code?: string } | null;
      if (!response.ok || !data?.ok) {
        setLeadState("error");
        setLeadError(
          data?.code === "RATE_LIMITED"
            ? "Çok fazla deneme yapıldı. Lütfen birkaç dakika sonra tekrar deneyin."
            : "Kayıt alınamadı. Lütfen tekrar deneyin.",
        );
        return;
      }
      setLeadState("done");
      track({ t: "lead", p: "/yorum-asistani", plan: "yorum-asistani" });
    } catch {
      setLeadState("error");
      setLeadError("Bağlantı kurulamadı. Lütfen tekrar deneyin.");
    }
  }

  const liveMode = health?.mode === "live";
  const limit = meta?.limit;

  return (
    <div className="mx-auto max-w-6xl px-4 pb-20 sm:px-6">
      {/* 1. Hero */}
      <section className="grid items-center gap-10 pt-12 pb-14 sm:pt-16 lg:grid-cols-[1.05fr_0.95fr] max-[900px]:gap-8">
        <div>
          <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
            ButikAI · Yorum Asistanı
          </p>
          <h1 className="mt-4 text-[clamp(2.1rem,5vw,3.9rem)] leading-[1.04] font-semibold text-[var(--ink)]">
            {"Bütün yorumların tek yerde. Cevaplar senin sesinle."}
          </h1>
          <p className="mt-5 max-w-xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
            Google, Instagram, WhatsApp ve mağaza yorumlarını tek kutuya toplayın. Yorum Asistanı her yorum için
            markanızın sesiyle, 40–90 kelimelik nazik bir cevap taslağı yazar; onaylamak size kalır.
          </p>
          <div className="mt-7 flex flex-wrap gap-3 max-[600px]:flex-col">
            <a
              href="#demo"
              className="inline-flex items-center justify-center gap-2 rounded-[14px] bg-[var(--accent)] px-5 py-3 text-sm font-semibold text-[#1a120c] transition-colors hover:bg-[#f6bf9c]"
            >
              Ücretsiz dene <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </a>
            <a
              href="#erken-erisim"
              className="inline-flex items-center justify-center gap-2 rounded-[14px] border border-white/20 px-5 py-3 text-sm font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)]"
            >
              Erken erişime katıl
            </a>
          </div>
          <ul className="mt-6 flex flex-wrap gap-x-5 gap-y-2 text-xs text-[var(--ink-faint)]">
            <li className="inline-flex items-center gap-1.5">
              <ShieldCheck className="h-3.5 w-3.5 text-[var(--accent)]" aria-hidden="true" /> Yorumlar saklanmaz
            </li>
            <li className="inline-flex items-center gap-1.5">
              <Check className="h-3.5 w-3.5 text-[var(--accent)]" aria-hidden="true" /> İade, indirim veya kargo sözü yok
            </li>
            <li className="inline-flex items-center gap-1.5">
              <Check className="h-3.5 w-3.5 text-[var(--accent)]" aria-hidden="true" /> Sınırsız paket yok
            </li>
          </ul>
          <nav aria-label="Sayfa bölümleri" className="mt-7 flex flex-wrap gap-2 text-xs">
            {[
              ["#demo", "Demo"],
              ["#nasil-calisir", "Nasıl çalışır"],
              ["#fiyatlar", "Fiyatlar"],
              ["#erken-erisim", "Erken erişim"],
            ].map(([href, label]) => (
              <a
                key={href}
                href={href}
                className="rounded-[14px] border border-white/10 px-3 py-1.5 text-[var(--ink-soft)] transition-colors hover:border-[var(--accent)] hover:text-[var(--ink)]"
              >
                {label}
              </a>
            ))}
          </nav>
        </div>

        {/* Sahte gelen kutusu görseli (CSS) */}
        <div aria-hidden="true" className={`${CARD} p-4 sm:p-5`}>
          <div className="flex items-center justify-between border-b border-white/10 pb-3">
            <p className="text-sm font-semibold text-[var(--ink)]">Gelen kutusu</p>
            <span className="rounded-full border border-[var(--accent)]/40 bg-[var(--accent)]/10 px-2.5 py-0.5 text-[11px] font-medium text-[var(--accent)]">
              3 yeni yorum
            </span>
          </div>
          <div className="mt-4 space-y-3">
            {[
              { src: "Google", rating: 5, text: "Servis çok ilgiliydi, kahvaltı tazeydi.", reply: "Bizi tercih ettiğiniz için çok teşekkür ederiz…" },
              { src: "Instagram", rating: 3, text: "Ürün güzel ama paketleme daha özenli olabilirdi.", reply: "Geri bildiriminiz için teşekkür ederiz…" },
              { src: "Trendyol", rating: 1, text: "Kargo 5 gün gecikti, bilgilendirme yapılmadı.", reply: "Yaşadığınız olumsuz deneyim için özür dileriz…" },
            ].map((item) => (
              <div key={item.src} className="rounded-[14px] border border-white/10 bg-[#15110f]/70 p-3.5">
                <div className="flex items-center justify-between text-[11px] text-[var(--ink-faint)]">
                  <span className="font-semibold tracking-wide uppercase">{item.src}</span>
                  <span className="text-[var(--accent)]">{ratingStars(item.rating)}</span>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-[var(--ink)]">{item.text}</p>
                <div className="mt-3 rounded-[14px] border border-[var(--accent)]/25 bg-[var(--accent)]/[0.07] px-3 py-2">
                  <p className="text-[11px] font-semibold text-[var(--accent)]">Taslak hazır</p>
                  <p className="mt-1 text-xs leading-relaxed text-[var(--ink-soft)]">{item.reply}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 2. Demo */}
      <section id="demo" className="scroll-mt-24 border-t border-white/10 py-14">
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">Ücretsiz demo</p>
        <h2 className="mt-3 text-[clamp(1.7rem,3.6vw,2.6rem)] leading-tight font-semibold text-[var(--ink)]">
          Yorumları yapıştırın, taslakları görün.
        </h2>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)]">
          Her satıra bir yorum yazın: <code className="rounded bg-white/10 px-1.5 py-0.5 text-xs">5 | yorum metni</code>.
          Puanı 1–5 arasında girin; puan yazmazsanız 3 kabul edilir. En fazla {REVIEW_LIMITS.maxReviews} yorum.
        </p>

        <div
          className={`mt-5 flex flex-wrap items-center gap-2 rounded-[14px] border px-4 py-3 text-xs leading-relaxed ${
            liveMode
              ? "border-emerald-400/30 bg-emerald-400/[0.06] text-emerald-100"
              : "border-amber-300/35 bg-amber-300/[0.07] text-amber-100"
          }`}
          role="status"
        >
          <Sparkles className="h-4 w-4 shrink-0" aria-hidden="true" />
          {liveMode ? (
            <span>
              Canlı mod: taslaklar sunucudaki AI modeliyle üretiliyor. Yorum metinleri saklanmaz, loglanmaz.
            </span>
          ) : (
            <span>
              Demo modu: sunucuda AI anahtarı tanımlı değil; örnek taslaklar yerel olarak üretiliyor. Anahtar
              eklendiğinde aynı ekran gerçek modele geçer.
            </span>
          )}
        </div>

        <form onSubmit={handleGenerate} className={`mt-6 ${CARD} p-5 sm:p-6`}>
          <div className="grid gap-5 lg:grid-cols-[1.4fr_0.6fr] max-[900px]:grid-cols-1">
            <div>
              <label htmlFor="reviews-input" className={LABEL}>
                Yorumlar
              </label>
              <textarea
                id="reviews-input"
                name="reviews"
                rows={7}
                value={rawText}
                onChange={(event) => setRawText(event.target.value)}
                className={`${INPUT} min-h-[170px] resize-y font-mono text-[13px] leading-relaxed`}
                placeholder={"5 | Kahvaltı çok güzeldi.\n1 | Siparişim geç geldi."}
                spellCheck={false}
              />
              <p className="mt-2 text-xs text-[var(--ink-faint)]">
                Yorumlarınız yalnız taslak üretilirken işlenir; sunucuda dosyaya yazılmaz.
              </p>
            </div>
            <div className="space-y-4">
              <div>
                <label htmlFor="tone-select" className={LABEL}>
                  Ton
                </label>
                <select
                  id="tone-select"
                  value={tone}
                  onChange={(event) => setTone(event.target.value as ToneId)}
                  className={INPUT}
                >
                  {TONES.map((option) => (
                    <option key={option.id} value={option.id} className="bg-[#15110f]">
                      {option.label}
                    </option>
                  ))}
                </select>
                <p className="mt-1.5 text-xs text-[var(--ink-faint)]">
                  {TONES.find((option) => option.id === tone)?.hint}
                </p>
              </div>
              <div>
                <label htmlFor="brand-voice" className={LABEL}>
                  Marka sesi <span className="font-normal text-[var(--ink-faint)]">(isteğe bağlı)</span>
                </label>
                <input
                  id="brand-voice"
                  type="text"
                  maxLength={REVIEW_LIMITS.maxBrandVoiceChars}
                  value={brandVoice}
                  onChange={(event) => setBrandVoice(event.target.value)}
                  className={INPUT}
                  placeholder="Örn. sıcak, samimi, abartısız"
                />
                <p className="mt-1.5 text-xs text-[var(--ink-faint)]">
                  Marka sesiniz olduğu gibi kopyalanmaz; üslup için yönlendirme olarak kullanılır.
                </p>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="inline-flex w-full items-center justify-center gap-2 rounded-[14px] bg-[var(--accent)] px-5 py-3 text-sm font-semibold text-[#1a120c] transition-colors hover:bg-[#f6bf9c] disabled:cursor-not-allowed disabled:opacity-60"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> Taslaklar yazılıyor…
                  </>
                ) : (
                  <>
                    Taslakları üret <ArrowRight className="h-4 w-4" aria-hidden="true" />
                  </>
                )}
              </button>
            </div>
          </div>
          {error && (
            <p role="alert" className="mt-4 rounded-[14px] border border-red-400/40 bg-red-400/10 px-4 py-3 text-sm text-red-200">
              {error}
            </p>
          )}
        </form>

        {limit?.warning && limit.remaining > 0 && (
          <p className="mt-4 rounded-[14px] border border-amber-300/35 bg-amber-300/[0.07] px-4 py-3 text-xs text-amber-100">
            Günlük ücretsiz deneme hakkınızın %80&apos;ini kullandınız: kalan {limit.remaining} istek.
          </p>
        )}

        <div ref={resultsRef} className="scroll-mt-24">
          {results.length > 0 && (
            <div className="mt-8">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-lg font-semibold text-[var(--ink)]">Taslak cevaplar</h3>
                {meta && (
                  <p className="text-xs text-[var(--ink-faint)]">
                    {meta.mode === "live" ? `Canlı · ${meta.provider} / ${meta.model}` : "Demo modu · yerel örnek"}
                    {" · "}tahmini maliyet {formatCost(meta.estimated_cost_usd)}
                    {meta.fallback === "provider_error" && " · sağlayıcıya ulaşılamadı, demo yanıtı gösteriliyor"}
                    {meta.fallback === "model_format" && " · model yanıtı okunamadı, demo yanıtı gösteriliyor"}
                  </p>
                )}
              </div>
              <div className="mt-4 space-y-4">
                {results.map((item, index) => {
                  const badge = badgeForRating(item.review.rating);
                  return (
                    <article key={`${index}-${item.review.text.slice(0, 16)}`} className={`${CARD} p-5`}>
                      <div className="flex flex-wrap items-start justify-between gap-3">
                        <div className="min-w-0">
                          <div className="flex flex-wrap items-center gap-2">
                            <span
                              className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${badgeClasses(badge.kind)}`}
                            >
                              <Star className="h-3 w-3" aria-hidden="true" /> {badge.label}
                            </span>
                            <span className="text-sm text-[var(--accent)]" aria-label={`${item.review.rating} yıldız`}>
                              {ratingStars(item.review.rating)}
                            </span>
                            <span className="text-[11px] text-[var(--ink-faint)]">{item.review.rating}/5</span>
                          </div>
                          <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">{item.review.text}</p>
                        </div>
                      </div>

                      <div className="mt-4">
                        <label htmlFor={`reply-${index}`} className="mb-1.5 block text-xs font-medium text-[var(--ink-faint)]">
                          Taslak cevap
                        </label>
                        <textarea
                          id={`reply-${index}`}
                          rows={4}
                          value={item.reply}
                          onChange={(event) => handleReplyChange(index, event.target.value)}
                          className={`${INPUT} min-h-[110px] resize-y leading-relaxed`}
                          readOnly={!item.editing}
                        />
                      </div>

                      {item.error && (
                        <p role="alert" className="mt-2 text-xs text-red-200">
                          {item.error}
                        </p>
                      )}

                      <div className="mt-3 flex flex-wrap items-center gap-2 max-[600px]:flex-col max-[600px]:items-stretch">
                        <button
                          type="button"
                          onClick={() => handleApprove(index)}
                          className={`inline-flex items-center justify-center gap-1.5 rounded-[14px] px-4 py-2 text-xs font-semibold transition-colors ${
                            item.approved
                              ? "bg-emerald-400/20 text-emerald-100"
                              : "bg-[var(--accent)] text-[#1a120c] hover:bg-[#f6bf9c]"
                          }`}
                        >
                          {item.approved ? (
                            <>
                              <BadgeCheck className="h-3.5 w-3.5" aria-hidden="true" /> Onaylandı · kopyalandı
                            </>
                          ) : (
                            <>
                              <Copy className="h-3.5 w-3.5" aria-hidden="true" /> Onayla
                            </>
                          )}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleEdit(index)}
                          aria-pressed={item.editing}
                          className="inline-flex items-center justify-center gap-1.5 rounded-[14px] border border-white/20 px-4 py-2 text-xs font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)]"
                        >
                          <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
                          {item.editing ? "Düzenlemeyi bitir" : "Düzenle"}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleRegenerate(index)}
                          disabled={item.busy}
                          className="inline-flex items-center justify-center gap-1.5 rounded-[14px] border border-white/20 px-4 py-2 text-xs font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)] disabled:cursor-not-allowed disabled:opacity-60"
                        >
                          {item.busy ? (
                            <Loader2 className="h-3.5 w-3.5 animate-spin" aria-hidden="true" />
                          ) : (
                            <RefreshCw className="h-3.5 w-3.5" aria-hidden="true" />
                          )}
                          Yeniden üret
                        </button>
                      </div>
                    </article>
                  );
                })}
              </div>
            </div>
          )}
        </div>
      </section>

      {/* 3. Nasıl çalışır */}
      <section id="nasil-calisir" className="scroll-mt-24 border-t border-white/10 py-14">
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">Nasıl çalışır</p>
        <h2 className="mt-3 text-[clamp(1.7rem,3.6vw,2.6rem)] leading-tight font-semibold text-[var(--ink)]">
          Bağla, tasla, onayla.
        </h2>
        <div className="mt-7 grid gap-4 md:grid-cols-3 max-[900px]:grid-cols-1">
          {REVIEW_HOW_IT_WORKS.map((step) => (
            <article key={step.step} className={`${CARD} p-5`}>
              <p className="text-xs font-semibold tracking-[0.18em] text-[var(--accent)]">{step.step}</p>
              <h3 className="mt-2 text-lg font-semibold text-[var(--ink)]">{step.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">{step.body}</p>
            </article>
          ))}
        </div>
      </section>

      {/* 4. Fiyatlar */}
      <section id="fiyatlar" className="scroll-mt-24 border-t border-white/10 py-14">
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">Fiyatlar</p>
        <h2 className="mt-3 text-[clamp(1.7rem,3.6vw,2.6rem)] leading-tight font-semibold text-[var(--ink)]">
          Aylık yanıt sayısına göre sade paketler.
        </h2>
        <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)]">
          Sınırsız paket yok; her paket ayda belirli sayıda yanıt içerir. Fiyatlar KDV hariçdir. Erken erişim
          döneminde ödeme alınmaz; paketler önce davetli işletmelerle test edilir.
        </p>
        <div className="mt-7 grid gap-4 sm:grid-cols-2 lg:grid-cols-4 max-[900px]:grid-cols-2 max-[600px]:grid-cols-1">
          {REVIEW_PLANS.map((plan) => (
            <article
              key={plan.id}
              className={`${CARD} flex flex-col p-5 ${plan.featured ? "border-[var(--accent)]/60 bg-[var(--accent)]/[0.05]" : ""}`}
            >
              <div className="flex items-center justify-between gap-2">
                <h3 className="text-base font-semibold text-[var(--ink)]">{plan.name}</h3>
                {plan.featured && (
                  <span className="rounded-full border border-[var(--accent)]/50 px-2 py-0.5 text-[10px] font-semibold text-[var(--accent)]">
                    Popüler
                  </span>
                )}
              </div>
              <p className="mt-1 text-xs text-[var(--ink-faint)]">{plan.tagline}</p>
              <p className="mt-4 text-3xl font-semibold tabular-nums text-[var(--ink)]">
                {plan.price === 0 ? "₺0" : `${formatTry(plan.price)} ₺`}
                <span className="text-sm font-normal text-[var(--ink-faint)]">/ay</span>
              </p>
              <p className="mt-1 text-sm font-medium text-[var(--accent)]">{plan.replies}</p>
              <ul className="mt-4 flex-1 space-y-2">
                {plan.features.map((feature) => (
                  <li key={feature} className="flex gap-2 text-xs leading-relaxed text-[var(--ink-soft)]">
                    <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
                    <span>{feature}</span>
                  </li>
                ))}
              </ul>
              <a
                href="#erken-erisim"
                className={`mt-5 inline-flex items-center justify-center rounded-[14px] px-4 py-2.5 text-xs font-semibold transition-colors ${
                  plan.featured
                    ? "bg-[var(--accent)] text-[#1a120c] hover:bg-[#f6bf9c]"
                    : "border border-white/20 text-[var(--ink)] hover:border-[var(--accent)]"
                }`}
              >
                Erken erişime katıl
              </a>
            </article>
          ))}
        </div>
      </section>

      {/* 5. Erken erişim */}
      <section id="erken-erisim" className="scroll-mt-24 border-t border-white/10 py-14">
        <div className="grid gap-8 lg:grid-cols-[0.9fr_1.1fr] max-[900px]:grid-cols-1">
          <div>
            <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">Erken erişim</p>
            <h2 className="mt-3 text-[clamp(1.7rem,3.6vw,2.6rem)] leading-tight font-semibold text-[var(--ink)]">
              İşletmenizi davetli gruba ekleyelim.
            </h2>
            <p className="mt-3 max-w-md text-sm leading-relaxed text-[var(--ink-soft)]">
              Yorum Asistanı şu anda davetli işletmelerle test ediliyor. Formu doldurun; erişim açıldığında
              e-posta ile haber verelim. Kayıt olmak ücretli bir taahhüt doğurmaz.
            </p>
            <div className="mt-6 rounded-[14px] border border-white/10 bg-white/[0.03] p-4 text-xs leading-relaxed text-[var(--ink-soft)]">
              <p className="font-semibold text-[var(--ink)]">Gizlilik notu</p>
              <p className="mt-1.5">
                Yorum metinleri sunucuda saklanmaz, loglanmaz ve analitiğe gönderilmez; yalnız taslak üretimi
                sırasında işlenir. Formda paylaştığınız e-posta ve sektör bilgisi yalnız sizinle iletişim için
                kullanılır.
              </p>
            </div>
          </div>

          <div className={`${CARD} p-5 sm:p-6`}>
            {leadState === "done" ? (
              <div role="status" className="rounded-[14px] border border-emerald-400/35 bg-emerald-400/[0.08] p-5">
                <p className="inline-flex items-center gap-2 text-sm font-semibold text-emerald-100">
                  <BadgeCheck className="h-4 w-4" aria-hidden="true" /> Kaydınız alındı
                </p>
                <p className="mt-2 text-sm leading-relaxed text-emerald-100/80">
                  Erken erişim açıldığında <strong>{leadEmail}</strong> adresine yazacağız. İlginiz için
                  teşekkür ederiz.
                </p>
              </div>
            ) : (
              <form onSubmit={handleLeadSubmit} noValidate>
                <div className="grid gap-4 sm:grid-cols-2 max-[600px]:grid-cols-1">
                  <div className="sm:col-span-2">
                    <label htmlFor="lead-email" className={LABEL}>
                      E-posta
                    </label>
                    <input
                      id="lead-email"
                      type="email"
                      required
                      autoComplete="email"
                      value={leadEmail}
                      onChange={(event) => setLeadEmail(event.target.value)}
                      className={INPUT}
                      placeholder="siz@isletmeniz.com"
                    />
                  </div>
                  <div>
                    <label htmlFor="lead-platform" className={LABEL}>
                      Platform
                    </label>
                    <select
                      id="lead-platform"
                      value={leadPlatform}
                      onChange={(event) => setLeadPlatform(event.target.value)}
                      className={INPUT}
                    >
                      {REVIEW_PLATFORMS.map((platform) => (
                        <option key={platform} value={platform} className="bg-[#15110f]">
                          {platform}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label htmlFor="lead-volume" className={LABEL}>
                      Aylık yorum hacmi
                    </label>
                    <select
                      id="lead-volume"
                      value={leadVolume}
                      onChange={(event) => setLeadVolume(event.target.value)}
                      className={INPUT}
                    >
                      {REVIEW_VOLUMES.map((volume) => (
                        <option key={volume} value={volume} className="bg-[#15110f]">
                          {volume}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="sm:col-span-2">
                    <label htmlFor="lead-pain" className={LABEL}>
                      En çok zorlandığınız şey
                    </label>
                    <textarea
                      id="lead-pain"
                      rows={3}
                      maxLength={1500}
                      value={leadPain}
                      onChange={(event) => setLeadPain(event.target.value)}
                      className={`${INPUT} resize-y`}
                      placeholder="Örn. olumsuz yorumlara ne yazacağımı bilemiyorum, cevaplar çok geç kalıyor."
                    />
                  </div>
                </div>
                {/* Honeypot */}
                <div className="hidden" aria-hidden="true">
                  <label htmlFor="lead-website">Web sitesi</label>
                  <input
                    id="lead-website"
                    type="text"
                    tabIndex={-1}
                    autoComplete="off"
                    value={leadWebsite}
                    onChange={(event) => setLeadWebsite(event.target.value)}
                  />
                </div>
                {leadError && (
                  <p role="alert" className="mt-4 rounded-[14px] border border-red-400/40 bg-red-400/10 px-4 py-3 text-sm text-red-200">
                    {leadError}
                  </p>
                )}
                <button
                  type="submit"
                  disabled={leadState === "sending"}
                  className="mt-5 inline-flex w-full items-center justify-center gap-2 rounded-[14px] bg-[var(--accent)] px-5 py-3 text-sm font-semibold text-[#1a120c] transition-colors hover:bg-[#f6bf9c] disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {leadState === "sending" ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" /> Gönderiliyor…
                    </>
                  ) : (
                    <>
                      Erken erişim kaydı oluştur <ArrowRight className="h-4 w-4" aria-hidden="true" />
                    </>
                  )}
                </button>
                <p className="mt-3 text-xs leading-relaxed text-[var(--ink-faint)]">
                  Formu göndererek iletişim bilgilerinizin yalnızca erken erişim bilgilendirmesi için
                  kullanılmasına onay vermiş olursunuz. Dilediğiniz zaman kaydınızı sildirebilirsiniz.
                </p>
              </form>
            )}
          </div>
        </div>
      </section>

      {/* 6. SSS */}
      <section className="border-t border-white/10 py-14">
        <h2 className="text-[clamp(1.5rem,3vw,2.1rem)] font-semibold text-[var(--ink)]">Sık sorulan sorular</h2>
        <div className="mt-5 divide-y divide-white/10 overflow-hidden rounded-[14px] border border-white/10 bg-white/[0.03]">
          {REVIEW_FAQ.map((item) => (
            <details key={item.q} className="group px-5 py-4">
              <summary className="flex cursor-pointer list-none items-center justify-between gap-3 text-sm font-medium text-[var(--ink)]">
                {item.q}
                <span className="text-[var(--accent)] transition-transform group-open:rotate-45" aria-hidden="true">
                  +
                </span>
              </summary>
              <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">{item.a}</p>
            </details>
          ))}
        </div>
      </section>

      {/* 7. Sektöre özel örnekler */}
      <section className="border-t border-white/10 py-10">
        <h2 className="text-sm font-semibold text-[var(--ink)]">Sektörünüze özel yorum cevabı örnekleri</h2>
        <p className="mt-1.5 text-xs text-[var(--ink-faint)]">
          Google yorumları için hazırlanmış örnek sayfalar; diğer kanallar için sayfa altındaki bağlantıları
          kullanabilirsiniz.
        </p>
        <ul className="mt-4 flex flex-wrap gap-2">
          {seoData.sectors.map((sector) => (
            <li key={sector.slug}>
              <Link
                href={`/seo/yorum-asistani/${sector.slug}-google-yorumlari.html`}
                className="inline-block rounded-[14px] border border-white/10 px-3 py-1.5 text-xs text-[var(--ink-soft)] transition-colors hover:border-[var(--accent)] hover:text-[var(--ink)]"
              >
                {sector.name}
              </Link>
            </li>
          ))}
        </ul>
      </section>

      {/* 8. Alt gizlilik notu */}
      <section className="border-t border-white/10 pt-8">
        <p className="flex items-start gap-2 text-xs leading-relaxed text-[var(--ink-faint)]">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
          <span>
            Yorumlarınız saklanmaz: metinler veritabanına yazılmaz, sunucu loglarına eklenmez ve analitiğe
            gönderilmez. Sayfa yalnızca günlük istek sayısını tutar; demo ve canlı mod aynı ekranı kullanır.
          </span>
        </p>
      </section>
    </div>
  );
}
