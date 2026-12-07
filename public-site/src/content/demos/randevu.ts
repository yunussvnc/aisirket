import type { ServiceDemoScenario } from "./types";

/** Phase 0 placeholder — Phase 1 agent fills the full scenario. */
export const randevuDemo: ServiceDemoScenario = {
  slug: "randevu",
  serviceKey: "appointments",
  pattern: "chat",
  brandName: "Kuzey Diş",
  brandSector: { tr: "Diş kliniği", en: "Dental clinic" },
  title: {
    tr: "Randevu Otomasyonu",
    en: "Appointment Automation",
  },
  shortDescription: {
    tr: "Mesajlaşma kanalından randevu alma, hatırlatma ve iptal adımlarını gösteren simülasyon.",
    en: "A simulation showing appointment booking, reminders, and cancellation over messaging.",
  },
  benefits: [
    {
      tr: "Uygun saatleri sohbet içinde netleştirir.",
      en: "Confirms available time slots right inside chat.",
    },
    {
      tr: "Hatırlatma ve değişiklik taleplerini düzenli izler.",
      en: "Keeps reminders and rescheduling requests organised.",
    },
  ],
  chat: {
    channelLabel: { tr: "Randevu Simülasyonu", en: "Booking Simulation" },
    assistantName: { tr: "Kuzey Diş Randevu", en: "Kuzey Dental Booking" },
    initialMessages: [
      {
        id: "rnd-init-1",
        sender: "assistant",
        text: {
          tr: "Merhaba, Kuzey Diş randevu simülasyonu hazır. Örnek bir randevu adımı seçebilirsiniz.",
          en: "Hello, the Kuzey Dental booking simulation is ready. Pick a sample booking step.",
        },
        time: "11:00",
      },
    ],
    presets: [
      {
        id: "rnd-sample-1",
        label: { tr: "İlk muayene randevusu", en: "Book initial consultation" },
        userText: { tr: "Yarın öğleden sonra ilk muayene için uygun saat var mı?", en: "Are there any consultation slots tomorrow afternoon?" },
        replies: [
          {
            id: "rnd-rep-1",
            sender: "assistant",
            text: {
              tr: "Örnek yanıt: Yarın 14:30 ve 16:00 saatleri müsait görünüyor. Tercihinize göre taslak oluşturabiliriz.",
              en: "Sample reply: 14:30 and 16:00 appear available tomorrow. We can prepare a booking draft.",
            },
            time: "11:01",
          },
        ],
      },
    ],
    keywordRules: [],
    fallbackReply: {
      tr: "Bu demoda örnek sorulardan birini seçin.",
      en: "Please choose one of the sample questions in this demo.",
    },
  },
};
