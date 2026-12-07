import type { ServiceDemoScenario } from "./types";

/** Phase 0 placeholder — Phase 1 agent fills the full scenario. */
export const crmDemo: ServiceDemoScenario = {
  slug: "crm",
  serviceKey: "crm",
  pattern: "board",
  brandName: "Lodos Mutfak",
  brandSector: { tr: "Restoran", en: "Restaurant" },
  title: {
    tr: "CRM ve Müşteri Yönetimi",
    en: "CRM & Customer Management",
  },
  shortDescription: {
    tr: "Farklı kanallardan gelen müşteri taleplerini tek panoda toplayan aşama yönetimi simülasyonu.",
    en: "A pipeline board simulation uniting customer inquiries from multiple channels.",
  },
  benefits: [
    {
      tr: "Tüm müşteri taleplerini tek aşama panosunda toplar.",
      en: "Brings every customer inquiry onto a single stage board.",
    },
    {
      tr: "Kartları sürükleyerek veya klavye/düğmeyle kolayca ilerletir.",
      en: "Moves cards smoothly via drag-and-drop or keyboard controls.",
    },
  ],
  board: {
    stages: [
      { id: "yeni", title: { tr: "Yeni", en: "New" } },
      { id: "gorusuluyor", title: { tr: "Görüşülüyor", en: "In Discussion" } },
      { id: "teklif", title: { tr: "Teklif", en: "Proposal" } },
      { id: "kazanildi", title: { tr: "Kazanıldı", en: "Won" } },
    ],
    cards: [
      {
        id: "crm-sample-1",
        stageId: "yeni",
        title: { tr: "Örnek Grup Yemeği Talebi", en: "Sample Group Dinner Inquiry" },
        subtitle: { tr: "Akşam yemeği için masa planlaması", en: "Table planning for evening dining" },
        channel: { tr: "WhatsApp", en: "WhatsApp" },
        lead: {
          title: { tr: "Örnek Grup Yemeği Talebi", en: "Sample Group Dinner Inquiry" },
          status: { tr: "Yeni", en: "New" },
          channel: { tr: "WhatsApp", en: "WhatsApp" },
          fields: [
            { label: { tr: "Talep", en: "Request" }, value: { tr: "Grup yemeği", en: "Group dinner" } },
          ],
        },
      },
    ],
  },
};
