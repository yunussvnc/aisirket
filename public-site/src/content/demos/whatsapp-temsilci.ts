import type { ServiceDemoScenario } from "./types";

/** Phase 0 placeholder — Phase 1 agent fills the full scenario. */
export const whatsappTemsilciDemo: ServiceDemoScenario = {
  slug: "whatsapp-temsilci",
  serviceKey: "whatsapp",
  pattern: "chat",
  brandName: "Tane Kahve",
  brandSector: { tr: "Kafe", en: "Café" },
  title: {
    tr: "WhatsApp AI Müşteri Temsilcisi",
    en: "WhatsApp AI Customer Agent",
  },
  shortDescription: {
    tr: "Sık sorulan soruları yanıtlayan, talepleri sınıflandıran ve gerektiğinde ekibe devreden sohbet simülasyonu.",
    en: "A chat simulation that answers common questions, classifies requests, and hands over to your team when needed.",
  },
  benefits: [
    {
      tr: "Gelen soruları tutarlı yanıtlarla karşılar.",
      en: "Greets incoming questions with consistent replies.",
    },
    {
      tr: "Karmaşık talepleri özetleyip ekibinize devreder.",
      en: "Summarises complex requests and hands them to your team.",
    },
  ],
  chat: {
    channelLabel: { tr: "WhatsApp Simülasyonu", en: "WhatsApp Simulation" },
    assistantName: { tr: "Tane Kahve Asistanı", en: "Tane Kahve Assistant" },
    initialMessages: [
      {
        id: "init-1",
        sender: "assistant",
        text: {
          tr: "Merhaba, Tane Kahve örnek simülasyonuna hoş geldiniz. Aşağıdaki örnek adımı deneyebilirsiniz.",
          en: "Hello, welcome to the Tane Kahve simulation. Try the sample prompt below.",
        },
        time: "09:10",
      },
    ],
    presets: [
      {
        id: "sample-1",
        label: { tr: "Çalışma saatleri nedir?", en: "What are your opening hours?" },
        userText: { tr: "Çalışma saatlerinizi öğrenebilir miyim?", en: "Could you share your opening hours?" },
        replies: [
          {
            id: "rep-1",
            sender: "assistant",
            text: {
              tr: "Örnek yanıt: Hafta içi 08:00–21:00, hafta sonu 09:00–22:00 saatleri arasında açığız.",
              en: "Sample reply: We are open 08:00–21:00 on weekdays and 09:00–22:00 on weekends.",
            },
            time: "09:11",
          },
        ],
      },
    ],
    keywordRules: [
      {
        id: "kw-hours",
        keywords: ["saat", "açık", "open", "hours"],
        replies: [
          {
            id: "kw-rep-1",
            sender: "assistant",
            text: {
              tr: "Örnek yanıt: Hafta içi 08:00–21:00, hafta sonu 09:00–22:00 saatleri arasında hizmet veriyoruz.",
              en: "Sample reply: We are open 08:00–21:00 on weekdays and 09:00–22:00 on weekends.",
            },
            time: "09:11",
          },
        ],
      },
    ],
    fallbackReply: {
      tr: "Bu demoda örnek sorulardan birini seçin.",
      en: "Please choose one of the sample questions in this demo.",
    },
  },
};
