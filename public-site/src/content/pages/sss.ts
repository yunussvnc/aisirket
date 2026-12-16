import { PLANS, PRICING_PUBLIC, type LocalizedText } from "@/config/pricing";

export const SSS_META = {
  title: "Sık sorulan sorular",
  description:
    "ButikAI ile çalışmaya dair merak edilenler: teslim süreleri, mevcut site, WhatsApp temsilci, içerik, bakım, demolar ve veri konuları.",
};

export const SSS_PAGE = {
  eyebrow: { tr: "SSS", en: "FAQ" },
  title: { tr: "Karar vermeden önce akla gelenler.", en: "What people ask before deciding." },
  lead: {
    tr: "Aklındaki soru burada yoksa yaz, aynı gün dönmeye çalışırız. Paketlerin kapsamı ve ticari koşullar için paketler sayfasına da bakabilirsin.",
    en: "If your question is not here, write to us and we try to reply the same day. Package scope and commercial terms are on the pricing page.",
  },
  leadNoPricing: {
    tr: "Aklındaki soru burada yoksa yaz, aynı gün dönmeye çalışırız. Paket kapsamı ve ticari koşulları kısa bir görüşmede birlikte netleştiririz.",
    en: "If your question is not here, write to us and we try to reply the same day. We settle package scope and commercial terms together in a short call.",
  },
  pricingLink: { tr: "Paketleri görün", en: "See packages" },
  ctaTitle: { tr: "Sorunun cevabı yoksa birlikte bakalım.", en: "No answer yet? Let us look together." },
  cta: { tr: "Bize yazın", en: "Write to us" },
} as const;

/** Teslim süreleri pricing.ts'ten türetilir; sayı değişirse bu metin de değişir. */
function days(id: string): string {
  const plan = PLANS.find((p) => p.id === id);
  return plan?.delivery.tr.match(/\d+/)?.[0] ?? "";
}
const D = { vitrin: days("vitrin"), randevu: days("randevu"), otomasyon: days("otomasyon") };

export interface SssItem {
  q: LocalizedText;
  a: LocalizedText;
}

export const SSS_ITEMS: SssItem[] = [
  {
    q: { tr: "Ne kadar sürede yayında olur?", en: "How long until it is live?" },
    a: {
      tr: `İçerik ve onaylar bizdeyse Vitrin ${D.vitrin}, Randevu ${D.randevu}, Otomasyon ${D.otomasyon} iş gününde yayına çıkar. Gecikmelerin çoğu fotoğraf ve metin beklemekten çıkar; bu nedenle ilk hafta içerik toplamaya ayrılır.`,
      en: `With content and approvals in hand, Showcase goes live in ${D.vitrin}, Appointments in ${D.randevu} and Automation in ${D.otomasyon} business days. Most delays come from waiting on photos and copy, so week one is for gathering content.`,
    },
  },
  {
    q: { tr: "Zaten bir sitem var; sıfırdan mı başlayacağız?", en: "I already have a site; do we start from scratch?" },
    a: {
      tr: "Hayır. Mevcut metinlerini, fotoğraflarını ve alan adını taşırız. Yeni tasarım aynı içerik üzerine kurulur; yeni site hazır olana kadar eskisi yayında kalır.",
      en: "No. We carry over your copy, photos and domain. The new design is built on the same content and the old site stays live until the new one is ready.",
    },
  },
  {
    q: { tr: "Hangi paketin bana uyduğunu nasıl anlarım?", en: "How do I know which package fits?" },
    a: {
      tr: "Müşterinin sana en çok hangi kanaldan ulaştığına bak: telefon ve arama için Vitrin, WhatsApp'tan randevu soruyorsa Randevu, birden çok kanaldan yazıyorsa Otomasyon. Emin değilsen 10 dakikalık görüşmede birlikte seçeriz; daha küçük paket yetiyorsa onu öneririz.",
      en: "Look at the channel customers use most: phone calls suggest Showcase, WhatsApp booking questions suggest Appointments, several channels at once suggest Automation. If unsure, we choose together in a 10-minute call and recommend the smaller package when it is enough.",
    },
  },
  {
    q: { tr: "Metin ve fotoğrafları ben mi getirmeliyim?", en: "Do I have to bring the copy and photos?" },
    a: {
      tr: "Elinde ne varsa onunla başlarız. Eksik metni birlikte yazarız. Fotoğraf konusunda demolardaki görseller temsili stok fotoğraflardır; gerçek projede işletmenin kendi fotoğrafları kullanılır.",
      en: "We start with whatever you have and write missing copy together. The demo photos are representative stock; a real project uses the business's own photos.",
    },
  },
  {
    q: { tr: "WhatsApp temsilci bilmediği bir soruyla karşılaşırsa ne olur?", en: "What does the WhatsApp agent do with a question it cannot answer?" },
    a: {
      tr: "Cevabından emin olmadığı konuyu uydurmaz; konuşmayı sana devreder. Yayına almadan önce temsilciyi işletmenin gerçek sorularıyla test ederiz.",
      en: "It does not invent an answer when unsure; it hands the conversation to you. Before launch we test the agent with your real questions.",
    },
  },
  {
    q: { tr: "Konuşmaları görebilir miyim?", en: "Can I read the conversations?" },
    a: {
      tr: "Evet. Her konuşmayı panelden okuyabilirsin; neyin cevaplandığını ve neyin sana devredildiğini görürsün.",
      en: "Yes. You can read every conversation in the panel and see what was answered and what was handed over.",
    },
  },
  {
    q: { tr: "Sitedeki demolar gerçek işletmeler mi?", en: "Are the demos real businesses?" },
    a: {
      tr: "Hayır. Demolar kurgu markalarla hazırlanmış simülasyonlardır; gerçek işletme, müşteri ya da müsaitlik bilgisi içermez ve formları hiçbir yere gönderim yapmaz. Neyi nasıl kurabileceğimizi göstermek içindir.",
      en: "No. The demos are simulations built on fictional brands; they contain no real business, customer or availability data and their forms send nothing anywhere. They show what we can build and how.",
    },
  },
  {
    q: { tr: "Revizyon hakkım kaç tur?", en: "How many revision rounds do I get?" },
    a: {
      tr: "Vitrin'de 1, Randevu'da 2, Otomasyon'da 3 tur. Teslimden sonra 14 gün boyunca hata düzeltmeleri ek tutar istemeden yapılır.",
      en: "1 in Showcase, 2 in Appointments, 3 in Automation. For 14 days after delivery, bug fixes are made at no extra charge.",
    },
  },
  {
    q: { tr: "Aylık bakımı bırakırsam site kapanır mı?", en: "If I stop the care plan, does the site go down?" },
    a: {
      tr: "Hayır. Site ve alan adı senin kalır. Bakımı bıraktığında güncelleme, yedek ve destek durur; site çalışmaya devam eder. Bakım taahhütsüzdür, istediğin ay bırakabilirsin.",
      en: "No. The site and domain stay yours. Without the plan, updates, backups and support stop and the site keeps running. There is no lock-in; stop in any month.",
    },
  },
  {
    q: { tr: "Yapay zekâ benim adıma kendi başına mesaj atar mı?", en: "Does the AI send messages on my behalf by itself?" },
    a: {
      tr: "Müşterinin sana yazdığı mesaja temsilci cevap verir ve bu cevapları panelden izlersin. Kendi iç işlerimizde ise ajanlar yalnızca taslak hazırlar; varsayılan ayarda dışarıya giden mesaj, canlıya alma ve ödeme gerektiren adımlar insan onayında bekler.",
      en: "The agent replies to messages customers send you, and you can watch those replies in the panel. In our own internal work, agents only prepare drafts; any outbound message, going live or paid step passes human approval.",
    },
  },
  {
    q: { tr: "Kişisel veriler ve silme talebi konusunda ne yapıyorsunuz?", en: "What about personal data and deletion requests?" },
    a: {
      tr: "Gizlilik politikası ve veri silme sayfamız yayında; silme talebini oradaki adımlarla iletebilirsin. Hukuki bir tavsiye vermiyoruz; işletmenin kendi yükümlülükleri için danışmanına başvurmanı öneririz.",
      en: "Our privacy policy and data deletion pages are published; you can submit a deletion request using the steps there. We do not give legal advice; for your own obligations please consult your adviser.",
    },
  },
  {
    q: { tr: "Listedeki dokuz sektör dışında bir işletmeye de kurar mısınız?", en: "Do you build for sectors outside the nine listed?" },
    a: {
      tr: "Evet. Demolar yalnızca başlangıç noktasıdır; farklı bir sektör için de renk, yazı ve akışı işletmenize göre baştan tasarlarız. Bir demoyu açıp beğendiğin yeri söylemen yeterli.",
      en: "Yes. The demos are only a starting point; for another sector we design colour, type and flow around the business. Open a demo and tell us what you like.",
    },
  },
  {
    q: { tr: "WhatsApp mesajları için bir sınır var mı?", en: "Is there a limit on WhatsApp messages?" },
    a: {
      tr: `Randevu ve Otomasyon paketlerinde numara başına aylık servis mesajı kotası dahildir; kotayı aşarsan önceden haber verir, kullanımı ay sonunda tek satırda yansıtırız. ${PRICING_PUBLIC ? "Ayrıntı ve rakamlar paketler sayfasındaki ticari koşullarda yazar." : "Ayrıntıları ve rakamları görüşmede paylaşırız."}`,
      en: `Appointments and Automation include a monthly service-message quota per number; if you go over we tell you first and show the usage as one line at month end. ${PRICING_PUBLIC ? "Details and figures are in the commercial terms on the pricing page." : "We share the details and figures in a call."}`,
    },
  },
  {
    q: { tr: "Nasıl başlarım?", en: "How do I start?" },
    a: {
      tr: "İletişim sayfasından ya da WhatsApp'tan işletmeni kısaca anlat. 10 dakikalık ilk görüşmede ne gerektiğini söyleriz; istersen önce 30 dakikalık hazırlık denetimiyle başlarız.",
      en: "Describe your business briefly on the contact page or WhatsApp. In a 10-minute first call we tell you what is needed; if you prefer, start with the 30-minute readiness audit.",
    },
  },
];
