import type { Bilingual, ServiceKey } from "./service-catalog";

/** Ana sayfa "Ne kurabiliriz" bölümünde öne çıkan 8 hizmet. */
export const FEATURED_KEYS: ServiceKey[] = [
  "whatsapp",
  "instagram",
  "appointments",
  "crm",
  "leadfinder",
  "content",
  "erp",
  "team",
];

export const HOME_BUILD = {
  eyebrow: { tr: "Ne kurabiliriz", en: "What we can build" },
  title: {
    tr: "İşin neresi yoruyorsa, oradan başlayalım.",
    en: "Start wherever the work wears you down.",
  },
  lead: {
    tr: "Her kart kurgusal bir örnek simülasyona açılır. Beğendiğin akışı kendi işine uyarlayarak kurarız.",
    en: "Every card opens a fictional sample simulation. We adapt the flow you like to your own business.",
  },
  all: { tr: "Tüm hizmetleri gör", en: "See every service" },
  open: { tr: "Örneği aç", en: "Open the sample" },
} satisfies Record<string, Bilingual>;

/** AI Company OS: yalnızca repoda (backend/agents.py) doğrulanabilir gerçekler. */
export const OS_ROLES: Bilingual[] = [
  { tr: "Genel Müdür", en: "General Manager" },
  { tr: "İşletme araştırmacısı", en: "Business researcher" },
  { tr: "Satış temsilcisi", en: "Sales representative" },
  { tr: "Teklif uzmanı", en: "Proposal specialist" },
  { tr: "İçerik üreticisi", en: "Content creator" },
  { tr: "SEO uzmanı", en: "SEO specialist" },
  { tr: "Pazar araştırmacısı", en: "Market researcher" },
  { tr: "Full Stack Developer", en: "Full Stack Developer" },
  { tr: "UI/UX Designer", en: "UI/UX Designer" },
  { tr: "QA ve güvenlik uzmanı", en: "QA and security specialist" },
  { tr: "Maliyet analisti", en: "Cost analyst" },
  { tr: "Fiyatlandırma uzmanı", en: "Pricing specialist" },
  { tr: "Tahsilat uzmanı", en: "Collections specialist" },
  { tr: "Destek temsilcisi", en: "Support representative" },
  { tr: "CRM uzmanı", en: "CRM specialist" },
  { tr: "Müşteri başarı uzmanı", en: "Customer success specialist" },
  { tr: "İş ilanı araştırmacısı", en: "Job-listing researcher" },
  { tr: "Kariyer uzmanı", en: "Career specialist" },
  { tr: "Freelance proje uzmanı", en: "Freelance project specialist" },
];

export const HOME_PROOF = {
  eyebrow: { tr: "Kendi sistemimiz", en: "Our own system" },
  title: {
    tr: "Kendi şirketimizi kendi sistemimizle yönetiyoruz.",
    en: "We run our own company on our own system.",
  },
  lead: {
    tr: "AI Şirket OS, ButikAI'nin iç çalışma düzenidir. Aşağıdakiler kod tabanından doğrulanabilen gerçeklerdir; müşteri sayısı ya da sonuç iddiası değildir.",
    en: "AI Company OS is ButikAI's own working routine. What follows can be verified in the codebase; none of it is a customer count or a results claim.",
  },
  rolesTitle: { tr: "19 tanımlı ajan rolü", en: "19 defined agent roles" },
  rolesText: {
    tr: "Her rolün görev tanımı, becerileri ve kullanabileceği araçlar ayrı ayrı yazılmıştır. Ayrıca altı departman için müdür rolü vardır.",
    en: "Each role has its own job description, skills and permitted tools. There is also a manager role for each of the six departments.",
  },
  gatesTitle: { tr: "Onay kapıları", en: "Approval gates" },
  gatesText: {
    tr: "Mesaj göndermek, satın almak, reklam yayınlamak, müşteriyle iletişime geçmek ve iş başvurusu yapmak ajanlara kapalıdır; bu kararları yalnızca yönetici (insan) verir.",
    en: "Sending messages, buying, publishing ads, contacting customers and submitting applications are closed to agents; only a human manager makes those calls.",
  },
  sendTitle: { tr: "Gönderim varsayılan olarak kapalı", en: "Sending is off by default" },
  sendText: {
    tr: "Otomatik gönderim ayrı bir anahtardır ve kapalı gelir. Hazırlanan taslaklar önce kural tabanlı bir kontrolden geçer, sonra elle gönderilir.",
    en: "Automatic sending is a separate switch and ships turned off. Drafts pass a rule-based check first, then are sent by hand.",
  },
  status: {
    tr: "Durum: geliştirme aşamasında. Müşteri hesaplarında canlı çalışan bir kurulum olarak sunulmuyor.",
    en: "Status: in development. It is not offered as a live installation on customer accounts.",
  },
  cta: { tr: "AI Şirket OS'i incele", en: "Explore AI Company OS" },
};

export const HOME_STEPS: { title: Bilingual; desc: Bilingual }[] = [
  {
    title: { tr: "Ölç", en: "Measure" },
    desc: {
      tr: "Önce işinde nerede zaman ve mesaj kaybedildiğine birlikte bakarız.",
      en: "First we look together at where time and messages are being lost.",
    },
  },
  {
    title: { tr: "Gör", en: "See" },
    desc: {
      tr: "Uygun akışı kurgusal bir örnek simülasyonda adım adım izlersin.",
      en: "You watch the fitting flow step by step in a fictional sample simulation.",
    },
  },
  {
    title: { tr: "Kur", en: "Build" },
    desc: {
      tr: "Kapsamı yazılı netleştirir, resmi kanallar ve senin yetkinle bağlantıyı kurarız.",
      en: "We confirm scope in writing and connect through official channels with your authorization.",
    },
  },
  {
    title: { tr: "Onayla", en: "Approve" },
    desc: {
      tr: "Kritik adımlar sana düşer; sistem hazırlar, kararı sen verirsin.",
      en: "Critical steps land with you; the system prepares, you decide.",
    },
  },
];

export const HOME_STEPS_META = {
  eyebrow: { tr: "Dört adım", en: "Four steps" },
  title: { tr: "Ölç, gör, kur, onayla.", en: "Measure, see, build, approve." },
};

export const HOME_CTA = {
  title: {
    tr: "Hangi demo sana uygun? Beş soruda bulalım.",
    en: "Which demo fits you? Let's find out in five questions.",
  },
  lead: {
    tr: "Cevapların tarayıcından çıkmaz. Sonunda uygun örneği, nedenleriyle birlikte gösteririz.",
    en: "Your answers never leave your browser. At the end we show the fitting sample, with reasons.",
  },
  primary: { tr: "İşimi ölçmek istiyorum", en: "Measure my business" },
  audit: { tr: "Denetim için yaz", en: "Write about the audit" },
  auditNote: { tr: "AI Hazırlık Denetimi", en: "AI Readiness Audit" },
  vat: { tr: "KDV hariç, 30 dakika", en: "excl. VAT, 30 minutes" },
  waMessage: {
    tr: "Merhaba, ana sayfanızdan yazıyorum. AI Hazırlık Denetimi hakkında konuşabilir miyiz?",
    en: "Hello, I am writing from your home page. Can we talk about the AI Readiness Audit?",
  },
};
