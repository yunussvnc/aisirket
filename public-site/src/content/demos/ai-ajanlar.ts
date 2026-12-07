import type { ServiceDemoScenario } from "./types";

/** Phase 0 placeholder — Phase 1 agent fills the full scenario. */
export const aiAjanlarDemo: ServiceDemoScenario = {
  slug: "ai-ajanlar",
  serviceKey: "agents",
  pattern: "steps",
  brandName: "Çizgi & Taş",
  brandSector: { tr: "Mimarlık ofisi", en: "Architecture office" },
  title: {
    tr: "İşletmeye Özel AI Ajanları",
    en: "Custom Business AI Agents",
  },
  shortDescription: {
    tr: "İşletme kurallarınızla çalışan, belirli bir görevi adım adım tamamlayan özel ajan simülasyonu.",
    en: "A focused AI agent simulation operating strictly within your business rules.",
  },
  benefits: [
    {
      tr: "Yalnız tanımlı kurallar ve kapsam içinde çalışır.",
      en: "Operates strictly within your defined rules and scope.",
    },
    {
      tr: "Sonucu ekibinizin onayına hazır taslak olarak sunar.",
      en: "Delivers a clean draft ready for your team's review.",
    },
  ],
  steps: {
    runLabel: { tr: "Ajanı çalıştır", en: "Run agent" },
    steps: [
      {
        id: "aj-step-1",
        title: { tr: "Kapsam ve kuralları oku", en: "Read scope and rules" },
        detail: {
          tr: "Örnek teklif hazırlama ajanı proje ölçeğini ve ofis kurallarını kontrol eder.",
          en: "The sample proposal agent reviews project scope and studio rules.",
        },
        output: {
          tr: "Örnek çıktı: Keşif görüşmesi sonrası teklif taslağı iskeleti hazırlandı.",
          en: "Sample output: Discovery-call proposal outline drafted for review.",
        },
      },
    ],
  },
};
