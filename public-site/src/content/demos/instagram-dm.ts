import type { ServiceDemoScenario } from "./types";

/** Phase 0 placeholder — Phase 1 agent fills the full scenario. */
export const instagramDmDemo: ServiceDemoScenario = {
  slug: "instagram-dm",
  serviceKey: "instagram",
  pattern: "chat",
  brandName: "Denge Stüdyo",
  brandSector: { tr: "Pilates stüdyosu", en: "Pilates studio" },
  title: {
    tr: "Instagram DM Otomasyonu",
    en: "Instagram DM Automation",
  },
  shortDescription: {
    tr: "DM kutusuna gelen soruları yanıtlayan ve yan panelde potansiyel müşteri kaydı oluşturan simülasyon.",
    en: "A simulation that replies to Instagram DMs and builds a lead card in the side panel.",
  },
  benefits: [
    {
      tr: "Ders ve program sorularını hızlıca yanıtlar.",
      en: "Answers class and schedule questions promptly.",
    },
    {
      tr: "İlgilenen ziyaretçileri düzenli müşteri kaydına dönüştürür.",
      en: "Turns interested visitors into structured lead records.",
    },
  ],
  chat: {
    channelLabel: { tr: "Instagram DM Simülasyonu", en: "Instagram DM Simulation" },
    assistantName: { tr: "Denge Stüdyo", en: "Denge Studio" },
    initialMessages: [
      {
        id: "ig-init-1",
        sender: "assistant",
        text: {
          tr: "Merhaba, Denge Stüdyo DM simülasyonuna hoş geldiniz. Örnek bir soru seçebilirsiniz.",
          en: "Hello, welcome to the Denge Studio DM simulation. Select a sample prompt.",
        },
        time: "10:05",
      },
    ],
    presets: [
      {
        id: "ig-sample-1",
        label: { tr: "Ders programı hakkında bilgi", en: "Ask about class schedule" },
        userText: { tr: "Hafta içi akşam reformer dersleriniz var mı?", en: "Do you have weekday evening reformer classes?" },
        replies: [
          {
            id: "ig-rep-1",
            sender: "assistant",
            text: {
              tr: "Örnek yanıt: Hafta içi 18:30 ve 19:45 gruplarımız bulunuyor. Tanışma seansı için kaydınızı oluşturabiliriz.",
              en: "Sample reply: We run 18:30 and 19:45 weekday groups. We can log your interest for an intro session.",
            },
            time: "10:06",
          },
        ],
        leadUpdate: {
          title: { tr: "Yeni DM Kaydı", en: "New DM Lead" },
          status: { tr: "Yeni talep", en: "New inquiry" },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            { label: { tr: "İlgi alanı", en: "Interest" }, value: { tr: "Akşam Reformer", en: "Evening Reformer" } },
          ],
        },
      },
    ],
    keywordRules: [],
    fallbackReply: {
      tr: "Bu demoda örnek sorulardan birini seçin.",
      en: "Please choose one of the sample questions in this demo.",
    },
  },
};
