import type { ServiceDemoScenario } from "./types";

/** Phase 0 placeholder — Phase 1 agent fills the full scenario. */
export const isSurecleriDemo: ServiceDemoScenario = {
  slug: "is-surecleri",
  serviceKey: "process",
  pattern: "steps",
  brandName: "Çizgi & Taş",
  brandSector: { tr: "Mimarlık ofisi", en: "Architecture office" },
  title: {
    tr: "İş Süreçleri Otomasyonu",
    en: "Business Process Automation",
  },
  shortDescription: {
    tr: "Form, tablo ve e-posta adımlarını sırayla birbirine bağlayan iş akışı simülasyonu.",
    en: "A workflow simulation connecting form, spreadsheet, and e-mail steps in sequence.",
  },
  benefits: [
    {
      tr: "Tekrarlayan ofis aktarımlarını tek akışta birleştirir.",
      en: "Connects repetitive office handoffs into one clear flow.",
    },
    {
      tr: "Her adımın çıktısını şeffaf biçimde gösterir.",
      en: "Shows the structured output of each step transparently.",
    },
  ],
  steps: {
    runLabel: { tr: "Akışı çalıştır", en: "Run workflow" },
    steps: [
      {
        id: "is-step-1",
        title: { tr: "Form talebi alındı", en: "Form inquiry captured" },
        detail: {
          tr: "Web formundan gelen yeni proje keşif talebi yapılandırılır.",
          en: "Structures a new project discovery inquiry from the web form.",
        },
        output: {
          tr: "Kayıt: Konut yenileme keşif talebi · Çizgi & Taş proje tablosuna hazırlandı.",
          en: "Record: Residential renovation discovery inquiry prepared for Çizgi & Taş sheet.",
        },
      },
    ],
  },
};
