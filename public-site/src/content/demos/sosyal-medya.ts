import type { ServiceDemoScenario } from "./types";

/** Phase 0 placeholder — Phase 1 agent fills the full scenario. */
export const sosyalMedyaDemo: ServiceDemoScenario = {
  slug: "sosyal-medya",
  serviceKey: "social",
  pattern: "steps",
  brandName: "Kıyı Evleri",
  brandSector: { tr: "Butik otel", en: "Boutique hotel" },
  title: {
    tr: "Sosyal Medya Otomasyonu",
    en: "Social Media Automation",
  },
  shortDescription: {
    tr: "Haftalık içerik takvimi, gönderi taslağı hazırlama ve yorum takibi simülasyonu.",
    en: "A simulation for weekly content calendars, post drafting, and comment tracking.",
  },
  benefits: [
    {
      tr: "Haftalık gönderi planını düzenli taslaklara dönüştürür.",
      en: "Turns weekly content plans into structured post drafts.",
    },
    {
      tr: "Yayın öncesi onay kontrolünü ekibinizde tutar.",
      en: "Keeps final approval in your team's hands before publishing.",
    },
  ],
  steps: {
    runLabel: { tr: "Örnek akışı çalıştır", en: "Run sample flow" },
    steps: [
      {
        id: "sm-step-1",
        title: { tr: "Haftalık tema taslağı", en: "Weekly theme draft" },
        detail: {
          tr: "Kıyı Evleri için sabah ışığı ve avlu temalı örnek gönderi taslağı hazırlanır.",
          en: "Prepares a sample morning-light and courtyard post draft for Kıyı Evleri.",
        },
        output: {
          tr: "Örnek taslak: Panjurlar aralanırken sakin bir sabah başlangıcı.",
          en: "Sample draft: A calm morning opening as the shutters lift.",
        },
      },
    ],
  },
};
