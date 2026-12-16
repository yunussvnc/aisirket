/**
 * ButikAI Yorum Asistanı — istemci ve sunucunun paylaştığı içerik ve tipler.
 * Burada sır tutulmaz; API anahtarları yalnız sunucu tarafında `src/lib/review-ai.ts` içinde okunur.
 */

export interface ReviewInput {
  rating: number;
  text: string;
}

export type ToneId = "samimi" | "profesyonel" | "sade" | "resmi" | "enerjik";

export interface ToneOption {
  id: ToneId;
  label: string;
  hint: string;
}

export const TONES: ToneOption[] = [
  { id: "samimi", label: "Samimi", hint: "Sıcak, doğal ve içten bir dil" },
  { id: "profesyonel", label: "Profesyonel", hint: "Net, ölçülü ve güven veren" },
  { id: "sade", label: "Sade", hint: "Kısa cümleler, gereksiz süs yok" },
  { id: "resmi", label: "Resmi", hint: "Kurumsal ve mesafeli" },
  { id: "enerjik", label: "Enerjik", hint: "Canlı, pozitif ve hareketli" },
];

export const REVIEW_LIMITS = {
  maxReviews: 10,
  maxReviewChars: 1000,
  maxTotalChars: 6000,
  maxBrandVoiceChars: 200,
  perIpDaily: 30,
  globalDaily: 300,
  warnRatio: 0.8,
} as const;

export const SAMPLE_REVIEWS = [
  "5 | Kahvaltı tabağı taze ve doyurucuydu, servis çok ilgiliydi. Hafta sonu yine geleceğiz.",
  "1 | Sipariş ettiğim ürün 5 gün gecikti, kargo takibi de çalışmadı. Bu konuda hiçbir bilgilendirme yapılmadı.",
  "3 | Ürün güzel ama paketleme beklediğim kadar özenli değildi. İade süreciyle ilgili bilgi almak istiyorum.",
].join("\n");

export const SAMPLE_REVIEW_TEXT = SAMPLE_REVIEWS;

export type ReviewBadge = "kritik" | "incele" | "olumlu";

export function badgeForRating(rating: number): { kind: ReviewBadge; label: string } {
  if (rating <= 2) return { kind: "kritik", label: "Kritik" };
  if (rating === 3) return { kind: "incele", label: "İncele" };
  return { kind: "olumlu", label: "Olumlu" };
}

/**
 * "5 | yorum metni" satırlarını ayrıştırır. Puan belirtilmemişse 3 kabul edilir.
 * Sunucu da aynı ayrıştırıcıyı kullanır; istemciden gelen puan her zaman yeniden doğrulanır.
 */
export function parseReviewLines(raw: string): { reviews: ReviewInput[]; invalid: string[] } {
  const reviews: ReviewInput[] = [];
  const invalid: string[] = [];
  const lines = raw
    .split(/\r?\n/)
    .map((line) => line.trim())
    .filter(Boolean);
  for (const line of lines) {
    const match = /^([1-5])\s*[|:]\s*(.+)$/.exec(line);
    if (match) {
      const text = match[2].trim().slice(0, REVIEW_LIMITS.maxReviewChars);
      if (text.length >= 2) reviews.push({ rating: Number(match[1]), text });
      else invalid.push(line.slice(0, 40));
      continue;
    }
    // Puan yazılmamışsa 3 yıldız kabul edilir; yalnız "|" ile ayrılmış satırlar da desteklenir.
    const loose = /^[|:]\s*(.+)$/.exec(line);
    const text = (loose ? loose[1] : line).trim().slice(0, REVIEW_LIMITS.maxReviewChars);
    if (text.length >= 2) reviews.push({ rating: 3, text });
    else invalid.push(line.slice(0, 40));
    if (reviews.length >= REVIEW_LIMITS.maxReviews) break;
  }
  return { reviews: reviews.slice(0, REVIEW_LIMITS.maxReviews), invalid };
}

export interface ReviewPlan {
  id: string;
  name: string;
  price: number;
  tagline: string;
  replies: string;
  features: string[];
  featured?: boolean;
}

/** Sınırsız paket yoktur; her paket aylık yanıt sayısıyla sınırlıdır. Fiyatlar KDV hariç TL'dir. */
export const REVIEW_PLANS: ReviewPlan[] = [
  {
    id: "free",
    name: "Ücretsiz",
    price: 0,
    tagline: "Denemek ve alışmak için",
    replies: "Ayda 20 yanıt",
    features: [
      "Ayda 20 yanıt taslağı",
      "2 kaynak: Google ve Instagram",
      "1 marka sesi profili",
      "Standart ton seçenekleri",
    ],
  },
  {
    id: "starter",
    name: "Başlangıç",
    price: 349,
    tagline: "Yeni başlayan küçük işletmeler",
    replies: "Ayda 150 yanıt",
    features: [
      "Ayda 150 yanıt taslağı",
      "Tüm kaynaklar: Google, Instagram, WhatsApp, mağaza",
      "1 marka sesi profili",
      "E-posta desteği",
    ],
  },
  {
    id: "pro",
    name: "Pro",
    price: 749,
    tagline: "Düzenli yorum alan mağazalar",
    replies: "Ayda 500 yanıt",
    features: [
      "Ayda 500 yanıt taslağı",
      "3 marka sesi profili",
      "Toplu yorum yapıştırma (10 yoruma kadar)",
      "Haftalık yanıt özeti",
      "Öncelikli e-posta desteği",
    ],
    featured: true,
  },
  {
    id: "growth",
    name: "Growth",
    price: 1990,
    tagline: "Çok kanallı satış yapan ekipler",
    replies: "Ayda 2.000 yanıt",
    features: [
      "Ayda 2.000 yanıt taslağı",
      "5 marka sesi profili",
      "3 kullanıcılı ekip erişimi",
      "Öncelikli destek ve kurulum görüşmesi",
      "Aylık yanıt kalitesi değerlendirmesi",
    ],
  },
];

export const REVIEW_PLATFORMS = [
  "Google İşletme Profili",
  "Instagram",
  "WhatsApp",
  "Trendyol / Hepsiburada",
  "Kendi web sitem",
  "Birden fazla kanal",
] as const;

export const REVIEW_VOLUMES = [
  "0–20 yorum / ay",
  "21–100 yorum / ay",
  "101–300 yorum / ay",
  "300+ yorum / ay",
] as const;

export const REVIEW_HOW_IT_WORKS = [
  {
    step: "01",
    title: "Bağla",
    body: "Google İşletme Profili, Instagram, WhatsApp ve pazar yeri yorumlarını tek kutuya getirin. Erken erişimde yorumları yapıştırarak başlarsınız; otomatik bağlantılar davetli işletmelerle açılır.",
  },
  {
    step: "02",
    title: "Tasla",
    body: "Marka sesinizi bir kez yazın. Her yorum için yorumun diliyle aynı dilde, 40–90 kelimelik nazik bir cevap taslağı üretilir. İade, indirim veya kargo sözü verilmez.",
  },
  {
    step: "03",
    title: "Onayla",
    body: "Taslağı düzenleyin, onaylayın ve kopyalayıp yayınlayın. Hiçbir cevap sizin onayınız olmadan gönderilmez; yorum metinleriniz sunucuda saklanmaz.",
  },
] as const;

export const REVIEW_FAQ = [
  {
    q: "Yorum metinlerim kaydediliyor mu?",
    a: "Hayır. Yorum metinleri yalnızca taslak üretilirken işlenir; veritabanına yazılmaz, loglara eklenmez ve analitiğe gönderilmez. Sayfa yalnızca kaç istek yapıldığını sayar.",
  },
  {
    q: "Taslaklar hangi dilde yazılır?",
    a: "Her cevap, ilgili yorumun diliyle aynı dilde yazılır. Türkçe yoruma Türkçe, İngilizce yoruma İngilizce taslak üretilir.",
  },
  {
    q: "Yanıtlar otomatik gönderiliyor mu?",
    a: "Hayır. Yorum Asistanı taslak üretir; gönderme adımı her zaman sizin onayınıza bağlıdır. Böylece markanız adına yanlış bir söz verilmez.",
  },
  {
    q: "Sınırsız paket var mı?",
    a: "Yok. Her paket ayda belirli sayıda yanıtla sınırlıdır. İhtiyacınız artarsa bir üst pakete geçebilirsiniz.",
  },
] as const;

export const formatTry = (value: number): string =>
  new Intl.NumberFormat("tr-TR", { maximumFractionDigits: 0 }).format(value);

export const formatUsd = (value: number): string =>
  `$${value.toFixed(value < 0.01 ? 4 : 2)}`;

export function ratingStars(rating: number): string {
  return "★".repeat(Math.max(0, Math.min(5, rating))) + "☆".repeat(Math.max(0, 5 - Math.min(5, rating)));
}
