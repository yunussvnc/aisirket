/**
 * Fiyatlar sitede herkese açık mı? Patron kararıyla geçici olarak kapalı (17 Aralık 2026).
 * false iken: /fiyatlar 307 ile /contact'a gider; menü, altbilgi, sitemap ve diğer
 * sayfalardaki fiyat rakamları ile paketler sayfası bağlantıları gizlenir.
 * Geri açmak için true yapın; başka değişiklik gerekmez.
 */
export const PRICING_PUBLIC = false;

/**
 * Fiyat ve paket tanımları — tek kaynak.
 *
 * Fiyatı, kapsamı veya metni değiştirmek için yalnızca bu dosyayı düzenleyin.
 * Rakamlar "başlangıç" fiyatıdır; görüşmede kapsama göre netleşir.
 * KDV hariçtir (sayfada bu not her zaman görünür).
 */

export type PlanId = "vitrin" | "randevu" | "otomasyon";
export type PricingLocale = "tr" | "en";
export type LocalizedText = Record<PricingLocale, string>;

export interface Plan {
  id: PlanId;
  name: LocalizedText;
  tagline: LocalizedText;
  /** Tek seferlik kurulum ücreti (₺, KDV hariç). */
  setup: number;
  /** Aylık bakım ücreti (₺, KDV hariç). 0 ise aylık satır gizlenir. */
  monthly: number;
  delivery: LocalizedText;
  featured?: boolean;
  badge?: LocalizedText;
  features: LocalizedText[];
  audience: LocalizedText;
}

export const PLANS: Plan[] = [
  {
    id: "vitrin",
    name: { tr: "Vitrin", en: "Showcase" },
    tagline: {
      tr: "İşletmenin vitrini: hızlı, mobil uyumlu, aranabilir.",
      en: "The storefront: fast, mobile-first, findable.",
    },
    setup: 14900,
    monthly: 990,
    delivery: { tr: "7 iş gününde yayında", en: "Live in 7 business days" },
    audience: {
      tr: "Henüz sitesi olmayan ya da eski sitesi telefonda bozuk görünen işletmeler.",
      en: "Businesses with no site, or a site that breaks on a phone.",
    },
    features: [
      { tr: "5 sayfalık mobil uyumlu site", en: "5-page mobile-first site" },
      { tr: "Sektörüne özel tasarım (9 hazır demo)", en: "Sector-specific design (9 ready demos)" },
      { tr: "İletişim formu ve WhatsApp butonu", en: "Contact form and WhatsApp button" },
      { tr: "Temel SEO ve Google Haritalar kaydı", en: "Basic SEO and Google Maps listing" },
      { tr: "Alan adı ve barındırma bakımda dahil", en: "Domain and hosting included in care plan" },
      { tr: "1 revizyon turu", en: "1 revision round" },
    ],
  },
  {
    id: "randevu",
    name: { tr: "Randevu", en: "Appointments" },
    tagline: {
      tr: "Site artı 7/24 yanıt veren WhatsApp temsilcisi.",
      en: "Site plus a WhatsApp agent that answers 24/7.",
    },
    setup: 29900,
    monthly: 2400,
    delivery: { tr: "10 iş gününde yayında", en: "Live in 10 business days" },
    featured: true,
    badge: { tr: "En çok seçilen", en: "Most chosen" },
    audience: {
      tr: "Randevuyla çalışan klinik, kuaför, güzellik merkezi, pilates stüdyosu ve veterinerler.",
      en: "Appointment-based clinics, salons, studios and vets.",
    },
    features: [
      { tr: "Vitrin paketindeki her şey", en: "Everything in Showcase" },
      { tr: "WhatsApp AI temsilci (7/24)", en: "WhatsApp AI agent (24/7)" },
      { tr: "Randevu defteri ve otomatik hatırlatma", en: "Appointment book and auto reminders" },
      { tr: "Kaçırılan mesajı geri kazanma", en: "Missed-message recovery" },
      { tr: "Google yorum daveti", en: "Google review requests" },
      { tr: "Aylık performans özeti", en: "Monthly performance summary" },
      { tr: "2 revizyon turu", en: "2 revision rounds" },
    ],
  },
  {
    id: "otomasyon",
    name: { tr: "Otomasyon", en: "Automation" },
    tagline: {
      tr: "Satış, randevu, içerik ve müşteri kaydı tek akışta.",
      en: "Sales, appointments, content and records in one flow.",
    },
    setup: 49900,
    monthly: 4900,
    delivery: { tr: "15 iş gününde yayında", en: "Live in 15 business days" },
    audience: {
      tr: "Birden fazla kanaldan talep alan, büyümek isteyen işletmeler.",
      en: "Businesses taking requests from several channels.",
    },
    features: [
      { tr: "Randevu paketindeki her şey", en: "Everything in Appointments" },
      { tr: "Instagram DM otomasyonu", en: "Instagram DM automation" },
      { tr: "CRM ve tek müşteri kaydı", en: "CRM with one customer record" },
      { tr: "Ayda 4 içerik (Reels / kart)", en: "4 pieces of content a month (Reels / cards)" },
      { tr: "Aylık rapor ve strateji görüşmesi", en: "Monthly report and strategy call" },
      { tr: "Öncelikli destek hattı", en: "Priority support line" },
      { tr: "3 revizyon turu", en: "3 revision rounds" },
    ],
  },
];

/** Paket alımından önce satılan düşük riskli giriş ürünü (SITE-LEADS-01). */
export const AUDIT_OFFER = {
  price: 3900,
  title: {
    tr: "Önce ölçelim, sonra teklif verelim.",
    en: "Measure first. Then we quote.",
  },
  lead: {
    tr: "30 dakikalık AI Hazırlık Denetimi: sitenin telefonda açılışını, kaçırılan mesajları ve randevu akışını birlikte bakarız. Tek sayfalık rapor aynı gün gelir.",
    en: "A 30-minute AI Readiness Audit: we look at your mobile site, missed messages and booking flow together. You get a one-page report the same day.",
  },
  bullets: [
    { tr: "Telefonda açılış ve hız kontrolü", en: "Mobile load and speed check" },
    { tr: "Kaçırılan mesaj / randevu talebi analizi", en: "Missed-message and booking request analysis" },
    { tr: "1 sayfalık öncelik raporu", en: "One-page priority report" },
  ],
  note: {
    tr: "Ücret KDV hariçtir. Bir paketi alırsan denetim ücreti kurulumdan düşülür.",
    en: "Fee excludes VAT. If you buy a package, the audit fee is deducted from setup.",
  },
  cta: { tr: "Denetim için yaz", en: "Book the audit" },
  waMessage: {
    tr: "Merhaba, fiyatlar sayfanızdan yazıyorum. İşletmem için AI Hazırlık Denetimi istiyorum; 30 dakikada birlikte bakabilir miyiz?",
    en: "Hello, I am writing from your pricing page. I would like the AI Readiness Audit for my business — can we take 30 minutes together?",
  },
} as const;

/** Paketlerin altında her zaman görünen ticari koşullar. */
export const PRICING_NOTES: LocalizedText[] = [
  {
    tr: "Randevu ve Otomasyon: WhatsApp için numara başına ayda 1.000 servis mesajı dahildir; üstü kullanım gerçek maliyet + %15 operasyon tamponuyla faturalanır.",
    en: "Appointments and Automation: 1,000 WhatsApp service messages per number per month are included; extra usage is billed at actual cost plus a 15% operations buffer.",
  },
  {
    tr: "İstersen önce 3.900 ₺ AI Hazırlık Denetimi yaparız; paketi alırsan bu tutar kurulumdan düşülür.",
    en: "You can start with a 3,900 ₺ AI Readiness Audit; if you buy a package, the fee is deducted from setup.",
  },
  {
    tr: "Fiyatlar KDV hariçtir ve “başlangıç” tutarıdır; kapsam görüşmede netleşir.",
    en: "Prices exclude VAT and are starting amounts; scope is fixed in the call.",
  },
  {
    tr: "Kurulumun %50'si başlangıçta, %50'si teslimde ödenir.",
    en: "50% of setup up front, 50% on delivery.",
  },
  {
    tr: "Aylık bakım taahhütsüzdür; istediğin ay bırakabilirsin.",
    en: "The care plan has no lock-in; cancel any month.",
  },
  {
    tr: "Teslimden sonra 14 gün boyunca hata düzeltmeleri ücretsizdir.",
    en: "Bug fixes are free for 14 days after delivery.",
  },
];

export const PRICING_FAQ: { q: LocalizedText; a: LocalizedText }[] = [
  {
    q: { tr: "Neden “başlangıç” fiyatı yazıyor?", en: "Why do the prices say “starting”?" },
    a: {
      tr: "Çünkü sayfa sayısı, dil, entegrasyon ve fotoğraf ihtiyacı işletmeye göre değişiyor. Görüşmede tek bir net tutar ve tek sayfalık kapsam veriyoruz; sonradan sürpriz kalem eklemiyoruz.",
      en: "Page count, languages, integrations and photography differ per business. In the call we give one fixed amount and a one-page scope; nothing is added later.",
    },
  },
  {
    q: { tr: "Sitem var, sıfırdan mı başlayacağız?", en: "I already have a site — do we start over?" },
    a: {
      tr: "Hayır. Mevcut metinlerini, fotoğraflarını ve alan adını taşıyoruz. Yeni tasarım aynı içerik üzerine kurulur; eski site yayında kalır, yeni site hazır olunca geçiş yapılır.",
      en: "No. We carry over your copy, photos and domain. The new design is built on the same content; the old site stays live until the new one is ready.",
    },
  },
  {
    q: { tr: "Ne kadar sürede yayında olur?", en: "How long until it is live?" },
    a: {
      tr: "İçerik ve onay bizdeyse Vitrin 7, Randevu 10, Otomasyon 15 iş günü. Gecikmelerin çoğu fotoğraf ve metin beklemekten çıkıyor; bu yüzden ilk hafta içerik toplamaya ayırıyoruz.",
      en: "With content and approvals in hand: 7, 10 and 15 business days. Most delays come from waiting on photos and copy, so week one is for gathering content.",
    },
  },
  {
    q: { tr: "Aylık bakımı bırakırsam site kapanır mı?", en: "If I stop the care plan, does the site go down?" },
    a: {
      tr: "Hayır. Site ve alan adı senin kalır. Bakımı bıraktığında güncelleme, yedek ve destek durur; site çalışmaya devam eder.",
      en: "No. The site and domain stay yours. Without the plan, updates, backups and support stop; the site keeps running.",
    },
  },
  {
    q: { tr: "Sözleşme ve taahhüt var mı?", en: "Is there a contract or commitment?" },
    a: {
      tr: "Tek sayfalık kapsam sözleşmesi imzalıyoruz: ne yapılacak, ne zaman teslim edilecek, ne kadar ödenecek. Aylık taahhüt yok.",
      en: "We sign a one-page scope: what is built, when it is delivered, what it costs. No monthly commitment.",
    },
  },
  {
    q: { tr: "Ödeme nasıl yapılıyor?", en: "How do I pay?" },
    a: {
      tr: "Kurulum için havale/EFT veya kart; iki taksit. Aylık bakım otomatik kart talimatı ya da aylık havale ile.",
      en: "Bank transfer or card for setup, in two instalments. The care plan by card mandate or monthly transfer.",
    },
  },
  {
    q: { tr: "Yapay zekâ temsilci gerçekten iş yapar mı?", en: "Does the AI agent actually work?" },
    a: {
      tr: "Yayına almadan önce kendi işletmenin gerçek sorularıyla test ediyoruz. Cevabından emin olmadığı konuyu uydurmuyor, sana devrediyor. Ayrıca her konuşmayı panelden okuyabiliyorsun.",
      en: "Before launch we test it with your real questions. It does not invent answers it is unsure of — it hands over to you. You can read every conversation in the panel.",
    },
  },
  {
    q: { tr: "Denetim ücreti ne işe yarıyor?", en: "What does the audit fee do?" },
    a: {
      tr: "Paket almadan önce işletmeni tanımamızı sağlıyor: hangi sorunun önce çözülmesi gerektiğini net görüyoruz. 30 dakika sürer, aynı gün 1 sayfalık raporu paylaşırız. Bir pakete geçersen 3.900 ₺ kurulum tutarından düşer; yani ek masraf olmaz.",
      en: "It lets us understand your business before you commit: we see which problem to solve first. It takes 30 minutes and we share a one-page report the same day. If you move to a package, the 3,900 ₺ comes off setup — it is not an extra cost.",
    },
  },
  {
    q: { tr: "WhatsApp mesaj limiti var mı?", en: "Is there a WhatsApp message limit?" },
    a: {
      tr: "Meta, 1 Ekim 2026'dan itibaren her iş numarasına ayda 1.000 servis mesajı ücretsiz veriyor; 1.001'den itibaren ücret alıyor. Randevu ve Otomasyon paketlerinde bu 1.000 mesaj dahildir. Üst sınırı aşarsan sana önceden haber verir, gerçek maliyet ve %15 operasyon tamponuyla ay sonunda tek satır olarak faturalarız. Ödeme yöntemi tanımlı olmazsa Meta ek mesajları teslim etmediği için sözleşmeyi baştan bu kurala göre kuruyoruz.",
      en: "Since 1 October 2026 Meta gives every business number 1,000 free service messages a month and charges from the 1,001st. Appointments and Automation include those 1,000 messages. If you go over, we tell you first and bill one line at month end at actual cost plus a 15% operations buffer. Meta stops delivering extra messages when no payment method is set, so we set the contract up around that rule from day one.",
    },
  },
];

/** Sayfa başlığı ve giriş metni. */
export const PRICING_PAGE = {
  eyebrow: { tr: "Fiyatlar", en: "Pricing" },
  title: { tr: "Net fiyat. Sürpriz kalem yok.", en: "Clear price. No surprise line items." },
  lead: {
    tr: "Üç paket, tek sayfalık kapsam. Hangisinin sana uyduğundan emin değilsen tek mesaj yeter: işletmeni anlat, doğru paketi birlikte seçelim.",
    en: "Three packages, one-page scope. If you are unsure which fits, one message is enough: describe your business and we pick it together.",
  },
  setupLabel: { tr: "kurulum", en: "setup" },
  monthlyLabel: { tr: "aylık bakım", en: "per month" },
  perMonth: { tr: "/ay", en: "/mo" },
  fromLabel: { tr: "başlangıç", en: "from" },
  vatNote: { tr: "KDV hariç", en: "excl. VAT" },
  audienceLabel: { tr: "Kimler için", en: "Who it is for" },
  includedLabel: { tr: "Neler dahil", en: "What is included" },
  ctaPrimary: { tr: "Bu paketi konuşalım", en: "Discuss this package" },
  ctaWhatsApp: { tr: "WhatsApp'tan yaz", en: "Message on WhatsApp" },
  ctaFallback: { tr: "Fiyat teklifi al", en: "Request a quote" },
  notesTitle: { tr: "Ticari koşullar", en: "Commercial terms" },
  faqTitle: { tr: "Sık sorulan sorular", en: "Frequently asked questions" },
  compareTitle: { tr: "Hangi paket bana uygun?", en: "Which package fits me?" },
  compareLead: {
    tr: "Tek bir soruyla başla: müşteri sana en çok hangi kanaldan ulaşıyor?",
    en: "Start with one question: which channel do customers use most?",
  },
  compare: [
    {
      q: { tr: "Telefonla arıyor, “siteniz var mı” diye soruyor", en: "They call and ask “do you have a site?”" },
      a: { tr: "Vitrin", en: "Showcase" },
    },
    {
      q: { tr: "WhatsApp'tan “boş yer var mı” yazıyor", en: "They message “any slots?” on WhatsApp" },
      a: { tr: "Randevu", en: "Appointments" },
    },
    {
      q: { tr: "Instagram'dan, WhatsApp'tan ve formdan aynı anda yazıyor", en: "They write on Instagram, WhatsApp and the form at once" },
      a: { tr: "Otomasyon", en: "Automation" },
    },
  ],
  finalTitle: { tr: "Fiyatı gördün. Şimdi 10 dakika konuşalım.", en: "You have seen the price. Now let us talk for 10 minutes." },
  finalLead: {
    tr: "Görüşmede işletmeni dinliyor, hangi paketin gerçekten gerekli olduğunu söylüyoruz. Gerekmiyorsa daha küçük paketi öneriyoruz.",
    en: "We listen, then tell you which package you actually need. If a smaller one fits, we say so.",
  },
  finalCta: { tr: "Görüşme planla", en: "Book a call" },
} as const;

export function pick(text: LocalizedText, locale: PricingLocale): string {
  return text[locale] ?? text.tr;
}

export function formatTry(amount: number, locale: PricingLocale): string {
  return new Intl.NumberFormat(locale === "tr" ? "tr-TR" : "en-US", {
    maximumFractionDigits: 0,
  }).format(amount);
}
