import type { ServiceDemoSlug } from "./demos/types";
import type { Bilingual } from "./service-catalog";

export interface BulOption {
  id: string;
  label: Bilingual;
  /** Bu cevabın hizmet demolarına verdiği puanlar (deterministik). */
  to: Partial<Record<ServiceDemoSlug, number>>;
}

export interface BulQuestion {
  id: string;
  short: Bilingual;
  title: Bilingual;
  hint?: Bilingual;
  options: BulOption[];
}

export const BUL_QUESTIONS: BulQuestion[] = [
  {
    id: "pain",
    short: { tr: "En çok yoran konu", en: "Biggest pain" },
    title: {
      tr: "Şu an işinde seni en çok ne yoruyor?",
      en: "What wears you down most in your business right now?",
    },
    options: [
      {
        id: "replies",
        label: { tr: "Mesajlara geç yanıt veriyorum", en: "I reply to messages too late" },
        to: { "whatsapp-temsilci": 5, "instagram-dm": 4, "cagri-merkezi": 3 },
      },
      {
        id: "leads",
        label: { tr: "Yeni müşteri bulmak zor", en: "Finding new customers is hard" },
        to: { "musteri-bulma": 6, crm: 2, "reklam-yonetimi": 2 },
      },
      {
        id: "content",
        label: { tr: "İçerik, reklam ve marka işi yetişmiyor", en: "Content, ads and brand work can't keep up" },
        to: { "icerik-uretimi": 5, "sosyal-medya": 4, "reklam-yonetimi": 4, "marka-danismani": 3 },
      },
      {
        id: "ops",
        label: { tr: "Sipariş, stok ve ofis işleri dağınık", en: "Orders, stock and office work are scattered" },
        to: { "erp-panel": 5, "is-surecleri": 5, "fabrika-b2b": 1 },
      },
      {
        id: "agents",
        label: { tr: "Yazılım, araştırma ya da bir ajan ekibi kurmak istiyorum", en: "I want software, research or an agent team" },
        to: { "ajan-ekibi": 5, "ai-ajanlar": 4, "yazilim-ajani": 4, "ar-ge": 4 },
      },
    ],
  },
  {
    id: "kind",
    short: { tr: "İş türü", en: "Business type" },
    title: { tr: "İşin en çok hangisine benziyor?", en: "Which describes your business best?" },
    options: [
      {
        id: "appointments",
        label: { tr: "Randevuyla çalışan bir işletme", en: "An appointment-based business" },
        to: { randevu: 5, "whatsapp-temsilci": 2, "cagri-merkezi": 1 },
      },
      {
        id: "factory",
        label: { tr: "Fabrika, toptan ya da B2B satış", en: "Factory, wholesale or B2B sales" },
        to: { "fabrika-b2b": 5, crm: 2, "musteri-bulma": 2, "erp-panel": 1 },
      },
      {
        id: "retail",
        label: { tr: "Mağaza, kafe, restoran ya da e-ticaret", en: "Shop, cafe, restaurant or e-commerce" },
        to: { "instagram-dm": 3, "sosyal-medya": 3, "whatsapp-temsilci": 2 },
      },
      {
        id: "office",
        label: { tr: "Ofis, ajans ya da hizmet firması", en: "Office, agency or services firm" },
        to: { "is-surecleri": 3, crm: 2, "marka-danismani": 2, "ajan-ekibi": 1 },
      },
      {
        id: "starting",
        label: { tr: "Yeni kuruyorum, düzen arıyorum", en: "I'm just starting and need a routine" },
        to: { "marka-danismani": 3, "icerik-uretimi": 2, "ar-ge": 2 },
      },
    ],
  },
  {
    id: "channel",
    short: { tr: "Ana kanal", en: "Main channel" },
    title: { tr: "Müşterilerin sana en çok nereden ulaşıyor?", en: "Where do customers reach you most?" },
    options: [
      {
        id: "whatsapp",
        label: { tr: "WhatsApp", en: "WhatsApp" },
        to: { "whatsapp-temsilci": 4, randevu: 1, crm: 1 },
      },
      {
        id: "instagram",
        label: { tr: "Instagram mesajları", en: "Instagram messages" },
        to: { "instagram-dm": 4, "sosyal-medya": 2 },
      },
      {
        id: "phone",
        label: { tr: "Telefon", en: "Phone" },
        to: { "cagri-merkezi": 4, randevu: 2 },
      },
      {
        id: "web",
        label: { tr: "Web formu ya da e-posta", en: "Web form or e-mail" },
        to: { crm: 3, "is-surecleri": 2, "musteri-bulma": 1 },
      },
      {
        id: "none",
        label: { tr: "Henüz düzenli bir kanal yok", en: "No steady channel yet" },
        to: { "musteri-bulma": 3, "icerik-uretimi": 2, "reklam-yonetimi": 4 },
      },
    ],
  },
  {
    id: "team",
    short: { tr: "Ekip", en: "Team" },
    title: { tr: "Kaç kişilik bir ekiple çalışıyorsun?", en: "How big is your team?" },
    options: [
      {
        id: "solo",
        label: { tr: "Tek başıma", en: "Just me" },
        to: { "whatsapp-temsilci": 2, "instagram-dm": 2, "icerik-uretimi": 2 },
      },
      {
        id: "small",
        label: { tr: "2 ile 5 kişi", en: "2 to 5 people" },
        to: { crm: 2, randevu: 2, "sosyal-medya": 1 },
      },
      {
        id: "mid",
        label: { tr: "6 ile 20 kişi", en: "6 to 20 people" },
        to: { "is-surecleri": 2, "erp-panel": 2, crm: 1 },
      },
      {
        id: "large",
        label: { tr: "20 kişiden fazla", en: "More than 20 people" },
        to: { "erp-panel": 3, "ajan-ekibi": 3, "ai-ajanlar": 2 },
      },
    ],
  },
  {
    id: "time",
    short: { tr: "Zaman yiyen iş", en: "Time sink" },
    title: { tr: "Zamanını en çok hangi iş yiyor?", en: "Which task eats most of your time?" },
    options: [
      {
        id: "writing",
        label: { tr: "Aynı soruları tekrar tekrar yanıtlamak", en: "Answering the same questions again and again" },
        to: { "whatsapp-temsilci": 3, "instagram-dm": 3, "cagri-merkezi": 2 },
      },
      {
        id: "followup",
        label: { tr: "Takip etmek ve hatırlatmak", en: "Following up and sending reminders" },
        to: { randevu: 3, crm: 3, "musteri-bulma": 1 },
      },
      {
        id: "data",
        label: { tr: "Veri girmek, rapor ve tablo hazırlamak", en: "Entering data, building reports and sheets" },
        to: { "is-surecleri": 3, "erp-panel": 3, "ai-ajanlar": 1 },
      },
      {
        id: "create",
        label: { tr: "Gönderi, görsel ve reklam hazırlamak", en: "Preparing posts, visuals and ads" },
        to: { "icerik-uretimi": 3, "sosyal-medya": 3, "reklam-yonetimi": 3 },
      },
      {
        id: "software",
        label: { tr: "Küçük yazılım işleri ve düzeltmeler bekliyor", en: "Small software tasks and fixes keep waiting" },
        to: { "yazilim-ajani": 5, "ai-ajanlar": 2, "is-surecleri": 1 },
      },
      {
        id: "research",
        label: { tr: "Pazar, rakip ve fikir araştırmak", en: "Researching markets, rivals and ideas" },
        to: { "ar-ge": 3, "marka-danismani": 3, "ajan-ekibi": 1 },
      },
    ],
  },
];

export const BUL_COPY = {
  eyebrow: { tr: "Bana uygun demo", en: "Find my demo" },
  title: { tr: "Beş soruda sana uygun demoyu bulalım.", en: "Five questions to find the demo that fits." },
  lead: {
    tr: "Cevaplar yalnızca bu sayfada, tarayıcında değerlendirilir. Sunucuya gönderilmez, adres çubuğuna yazılmaz.",
    en: "Answers are evaluated only on this page, in your browser. Nothing is sent to a server or written into the address bar.",
  },
  question: { tr: "Soru", en: "Question" },
  of: { tr: "/", en: "/" },
  back: { tr: "Geri", en: "Back" },
  next: { tr: "İleri", en: "Next" },
  show: { tr: "Önerimi göster", en: "Show my pick" },
  pick: { tr: "Önce şunu öneriyoruz", en: "We suggest this first" },
  why: { tr: "Neden bu?", en: "Why this?" },
  openDemo: { tr: "Örnek simülasyonu aç", en: "Open the sample simulation" },
  others: { tr: "Bakmaya değer diğerleri", en: "Also worth a look" },
  restart: { tr: "Baştan başla", en: "Start over" },
  demoNote: {
    tr: "Demolar kurgusal örnek simülasyondur; gerçek bir müşteriyi ya da sonucu göstermez.",
    en: "Demos are fictional sample simulations; they do not show a real customer or result.",
  },
  guide: {
    tr: "Bu öneri cevaplarına göre yol göstermek içindir, bir teklif değildir.",
    en: "This pick is a guide based on your answers, not a quote.",
  },
  auditTitle: { tr: "Sonraki adım: AI Hazırlık Denetimi", en: "Next step: AI Readiness Audit" },
  auditVat: { tr: "KDV hariç", en: "excl. VAT" },
  auditCredit: {
    tr: "Bir pakete geçersen denetim tutarı kurulumdan düşer (paketler sayfasındaki koşullarla).",
    en: "If you move to a package, the audit amount is deducted from setup (per the terms on the packages page).",
  },
  pricing: { tr: "Paketleri gör", en: "See the packages" },
  contact: { tr: "İletişim formu", en: "Contact form" },
  waPick: {
    tr: "Merhaba, 'Bana uygun demo' sayfasında şu demo bana uygun çıktı:",
    en: "Hello, on your 'Find my demo' page this demo came out as a fit for me:",
  },
  waAudit: { tr: "Denetim için yaz", en: "Ask about the audit" },
  waTalk: { tr: "WhatsApp'tan yaz", en: "Write on WhatsApp" },
};

export interface BulResult {
  ranking: ServiceDemoSlug[];
  /** Birinci öneriye puan veren (soru, seçenek) çiftleri. */
  reasons: { question: BulQuestion; option: BulOption }[];
}

/** Saf ve deterministik: aynı cevaplar her zaman aynı sonucu verir; eşitlikte slug sırası belirler. */
export function scoreAnswers(
  answers: Record<string, string>,
  order: readonly ServiceDemoSlug[],
): BulResult {
  const totals = new Map<ServiceDemoSlug, number>(order.map((s) => [s, 0]));
  const chosen: { question: BulQuestion; option: BulOption }[] = [];
  for (const question of BUL_QUESTIONS) {
    const option = question.options.find((o) => o.id === answers[question.id]);
    if (!option) continue;
    chosen.push({ question, option });
    for (const [slug, pts] of Object.entries(option.to) as [ServiceDemoSlug, number][]) {
      totals.set(slug, (totals.get(slug) ?? 0) + pts);
    }
  }
  const ranking = [...order].sort(
    (a, b) => (totals.get(b) ?? 0) - (totals.get(a) ?? 0) || order.indexOf(a) - order.indexOf(b),
  );
  const top = ranking[0];
  const reasons = chosen
    .filter(({ option }) => (option.to[top] ?? 0) > 0)
    .sort((x, y) => (y.option.to[top] ?? 0) - (x.option.to[top] ?? 0));
  return { ranking, reasons };
}
