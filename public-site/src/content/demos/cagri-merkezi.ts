import type { ServiceDemoScenario } from "./types";

/** Phase 0 placeholder — Phase 1 agent fills the full scenario. */
export const cagriMerkeziDemo: ServiceDemoScenario = {
  slug: "cagri-merkezi",
  serviceKey: "callcenter",
  pattern: "chat",
  brandName: "Kuzey Diş",
  brandSector: { tr: "Diş kliniği", en: "Dental clinic" },
  title: {
    tr: "Yapay Zekâ Destekli Çağrı Merkezi",
    en: "AI-Powered Call Center",
  },
  shortDescription: {
    tr: "Sesli çağrı akışını metin dökümüyle gösteren, özet ve yönlendirme kartı üreten simülasyon.",
    en: "A text-transcript call simulation that produces a call summary and routing card.",
  },
  benefits: [
    {
      tr: "Gelen çağrıları karşılayıp konuyu hızlıca netleştirir.",
      en: "Greets incoming calls and clarifies intent quickly.",
    },
    {
      tr: "Görüşme sonunda ekip için net bir özet kartı çıkarır.",
      en: "Produces a concise summary and routing card after the call.",
    },
  ],
  chat: {
    channelLabel: { tr: "Çağrı Dökümü (Sessiz Simülasyon)", en: "Call Transcript (Silent Simulation)" },
    assistantName: { tr: "Kuzey Diş Karşılama", en: "Kuzey Dental Reception" },
    mode: "transcript",
    initialMessages: [
      {
        id: "cm-init-1",
        sender: "assistant",
        text: {
          tr: "Kuzey Diş karşılama hattına hoş geldiniz. Bu ekranda ses çalmaz; konuşma dökümü metin olarak akar.",
          en: "Welcome to Kuzey Dental reception. No audio plays here; the call transcript flows as text.",
        },
        time: "00:02",
      },
    ],
    presets: [
      {
        id: "cm-sample-1",
        label: { tr: "Randevu saati değişikliği", en: "Reschedule an appointment" },
        userText: { tr: "Merhaba, mevcut kontrol randevumun saatini değiştirmek istiyorum.", en: "Hello, I would like to reschedule my check-up appointment." },
        replies: [
          {
            id: "cm-rep-1",
            sender: "assistant",
            text: {
              tr: "Elbette, talebinizi not aldım. Uygun saatleri paylaşmak üzere klinik sekreterliğine özetinizi iletiyorum.",
              en: "Certainly, I have noted your request and forwarded a summary to the clinic desk.",
            },
            time: "00:14",
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "Çağrı Özeti", en: "Call Summary" },
          title: { tr: "Klinik Sekreterliğine Yönlendirildi", en: "Routed to Clinic Desk" },
          body: {
            tr: "Arayan kişi mevcut kontrol randevusunun saatini değiştirmek istiyor.",
            en: "Caller wants to reschedule an existing check-up appointment.",
          },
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
