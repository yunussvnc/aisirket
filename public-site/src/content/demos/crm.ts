import type { ServiceDemoScenario } from "./types";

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
    tr: "WhatsApp, Instagram DM ve web formundan gelen masa ve grup taleplerini tek aşama panosunda izleyin.",
    en: "Track table and group dining inquiries from WhatsApp, Instagram DM, and your web form on one stage board.",
  },
  benefits: [
    {
      tr: "WhatsApp, Instagram DM ve web formu taleplerini tek panoda toplar.",
      en: "Unifies inquiries from WhatsApp, Instagram DM, and web forms on one board.",
    },
    {
      tr: "Her talebin kişi sayısı, tarih notu ve sonraki adımını görünür kılar.",
      en: "Keeps guest count, date notes, and next actions visible on every record.",
    },
    {
      tr: "Kartları sürükleyerek veya ok düğmeleriyle aşamalar arasında kolayca ilerletir.",
      en: "Advances deals smoothly across stages via drag-and-drop or keyboard arrows.",
    },
    {
      tr: "Ekip vardiyası değişse bile hiçbir müşteri konuşması arada kaybolmaz.",
      en: "Prevents any customer thread from slipping through the cracks across shifts.",
    },
  ],
  initialSummary: {
    eyebrow: { tr: "Pano Özeti · Lodos Mutfak", en: "Pipeline Summary · Lodos Mutfak" },
    title: {
      tr: "3 kanaldan gelen 6 aktif talep tek ekranda",
      en: "6 active inquiries from 3 channels in one view",
    },
    body: {
      tr: "Grup yemeği, kutlama ve kurumsal rezervasyon talepleri geldiği kanaldan bağımsız olarak aynı aşama düzeninde izlenir. Bir karta tıklayın ya da sağ-sol oklarla aşamasını değiştirin.",
      en: "Group dinners, celebrations, and corporate bookings follow one shared pipeline regardless of channel. Click any card or use the arrows to move it across stages.",
    },
    tags: [
      { tr: "WhatsApp", en: "WhatsApp" },
      { tr: "Instagram DM", en: "Instagram DM" },
      { tr: "Web Formu", en: "Web Form" },
      { tr: "4 Aşama", en: "4 Stages" },
    ],
    nextAction: {
      tr: "Kart seçerek sağdaki canlı müşteri kaydını inceleyin veya sürükleyip taşıyın.",
      en: "Select a card to inspect its live record on the right, or drag it to a new stage.",
    },
  },
  board: {
    stages: [
      { id: "yeni", title: { tr: "Yeni", en: "New" } },
      { id: "gorusuluyor", title: { tr: "Görüşülüyor", en: "In Discussion" } },
      { id: "teklif", title: { tr: "Teklif", en: "Proposal" } },
      { id: "kazanildi", title: { tr: "Kazanıldı", en: "Won" } },
    ],
    cards: [
      {
        id: "crm-selin",
        stageId: "yeni",
        title: { tr: "Selin · Cuma Grup Yemeği", en: "Selin · Friday Group Dinner" },
        subtitle: { tr: "12 kişi · Cuma 20:00 · Teras", en: "12 guests · Friday 20:00 · Terrace" },
        channel: { tr: "WhatsApp", en: "WhatsApp" },
        lead: {
          title: { tr: "Selin · Cuma Grup Yemeği", en: "Selin · Friday Group Dinner" },
          status: { tr: "Yeni", en: "New" },
          channel: { tr: "WhatsApp · 05xx xxx xx xx", en: "WhatsApp · 05xx xxx xx xx" },
          fields: [
            {
              label: { tr: "Talep Özeti", en: "Request Summary" },
              value: { tr: "Doğum günü için uzun teras masası", en: "Long terrace table for a birthday dinner" },
            },
            {
              label: { tr: "Kişi Sayısı", en: "Party Size" },
              value: { tr: "12 kişi", en: "12 guests" },
            },
            {
              label: { tr: "Tarih & Saat", en: "Date & Time" },
              value: { tr: "Cuma · 20:00", en: "Friday · 20:00" },
            },
            {
              label: { tr: "Sonraki Adım", en: "Next Step" },
              value: { tr: "Teras müsaitliğini teyit edip dönüş yap", en: "Confirm terrace availability and reply" },
            },
          ],
          note: {
            tr: "İki misafir için vejetaryen ana yemek tercihi not edildi.",
            en: "Noted vegetarian main course preference for two guests.",
          },
        },
      },
      {
        id: "crm-kerem",
        stageId: "yeni",
        title: { tr: "Kerem · Pazar Aile Kahvaltısı", en: "Kerem · Sunday Family Breakfast" },
        subtitle: { tr: "8 kişi · Pazar 10:30 · Bahçe", en: "8 guests · Sunday 10:30 · Garden" },
        channel: { tr: "Instagram DM", en: "Instagram DM" },
        lead: {
          title: { tr: "Kerem · Pazar Aile Kahvaltısı", en: "Kerem · Sunday Family Breakfast" },
          status: { tr: "Yeni", en: "New" },
          channel: {
            tr: "Instagram DM · kullanıcı adı gizli",
            en: "Instagram DM · handle hidden",
          },
          fields: [
            {
              label: { tr: "Talep Özeti", en: "Request Summary" },
              value: { tr: "Bahçe bölümünde serpme kahvaltı", en: "Garden section family breakfast" },
            },
            {
              label: { tr: "Kişi Sayısı", en: "Party Size" },
              value: { tr: "8 kişi (2 çocuk)", en: "8 guests (2 children)" },
            },
            {
              label: { tr: "Tarih & Saat", en: "Date & Time" },
              value: { tr: "Pazar · 10:30", en: "Sunday · 10:30" },
            },
            {
              label: { tr: "Sonraki Adım", en: "Next Step" },
              value: { tr: "Çocuk sandalyesi notuyla saat onayı al", en: "Confirm time with high-chair request" },
            },
          ],
          note: {
            tr: "Hafta sonu hikaye paylaşımından doğrudan DM ile ulaştı.",
            en: "Reached out via DM directly from the weekend story post.",
          },
        },
      },
      {
        id: "crm-defne",
        stageId: "gorusuluyor",
        title: { tr: "Defne · Ekip Akşam Yemeği", en: "Defne · Team Dinner" },
        subtitle: { tr: "18 kişi · Salı 19:30 · İç salon", en: "18 guests · Tuesday 19:30 · Main hall" },
        channel: { tr: "Web Formu", en: "Web Form" },
        lead: {
          title: { tr: "Defne · Ekip Akşam Yemeği", en: "Defne · Team Dinner" },
          status: { tr: "Görüşülüyor", en: "In Discussion" },
          channel: { tr: "Web Formu · 05xx xxx xx xx", en: "Web Form · 05xx xxx xx xx" },
          fields: [
            {
              label: { tr: "Talep Özeti", en: "Request Summary" },
              value: { tr: "Şirket ekibi için set menü planlaması", en: "Set menu planning for a company team" },
            },
            {
              label: { tr: "Kişi Sayısı", en: "Party Size" },
              value: { tr: "18 kişi", en: "18 guests" },
            },
            {
              label: { tr: "Tarih & Saat", en: "Date & Time" },
              value: { tr: "Salı · 19:30", en: "Tuesday · 19:30" },
            },
            {
              label: { tr: "Sonraki Adım", en: "Next Step" },
              value: { tr: "Alerjen listesini alıp menü taslağı paylaş", en: "Collect allergy list and share menu draft" },
            },
          ],
          note: {
            tr: "İlk telefon görüşmesi yapıldı; sessiz köşe masa düzeni isteniyor.",
            en: "Initial call completed; quiet corner table layout requested.",
          },
        },
      },
      {
        id: "crm-mert",
        stageId: "teklif",
        title: { tr: "Mert · Nişan Sonrası Yemek", en: "Mert · Post-Engagement Dinner" },
        subtitle: { tr: "24 kişi · Cumartesi 20:00 · Özel alan", en: "24 guests · Saturday 20:00 · Private area" },
        channel: { tr: "WhatsApp", en: "WhatsApp" },
        lead: {
          title: { tr: "Mert · Nişan Sonrası Yemek", en: "Mert · Post-Engagement Dinner" },
          status: { tr: "Teklif", en: "Proposal" },
          channel: { tr: "WhatsApp · 05xx xxx xx xx", en: "WhatsApp · 05xx xxx xx xx" },
          fields: [
            {
              label: { tr: "Talep Özeti", en: "Request Summary" },
              value: { tr: "Özel bölümde paylaşımlı başlangıç ve ana yemek", en: "Shared starters and mains in private area" },
            },
            {
              label: { tr: "Kişi Sayısı", en: "Party Size" },
              value: { tr: "24 kişi", en: "24 guests" },
            },
            {
              label: { tr: "Tarih & Saat", en: "Date & Time" },
              value: { tr: "Cumartesi · 20:00", en: "Saturday · 20:00" },
            },
            {
              label: { tr: "Sonraki Adım", en: "Next Step" },
              value: { tr: "Menü taslağına son onayı bekle (yarın takip)", en: "Await final sign-off on menu draft (follow up tomorrow)" },
            },
          ],
          note: {
            tr: "Masa yerleşim planı ve iki menü seçeneği WhatsApp üzerinden paylaşıldı.",
            en: "Seating chart and two menu options were sent over WhatsApp.",
          },
        },
      },
      {
        id: "crm-ece",
        stageId: "kazanildi",
        title: { tr: "Ece · Pazar Öğle Toplantısı", en: "Ece · Sunday Lunch Gathering" },
        subtitle: { tr: "14 kişi · Pazar 13:30 · Onaylandı", en: "14 guests · Sunday 13:30 · Confirmed" },
        channel: { tr: "Web Formu", en: "Web Form" },
        lead: {
          title: { tr: "Ece · Pazar Öğle Toplantısı", en: "Ece · Sunday Lunch Gathering" },
          status: { tr: "Kazanıldı", en: "Won" },
          channel: { tr: "Web Formu · 05xx xxx xx xx", en: "Web Form · 05xx xxx xx xx" },
          fields: [
            {
              label: { tr: "Talep Özeti", en: "Request Summary" },
              value: { tr: "Topluluk buluşması için öğle yemeği", en: "Lunch gathering for a local community group" },
            },
            {
              label: { tr: "Kişi Sayısı", en: "Party Size" },
              value: { tr: "14 kişi", en: "14 guests" },
            },
            {
              label: { tr: "Tarih & Saat", en: "Date & Time" },
              value: { tr: "Pazar · 13:30", en: "Sunday · 13:30" },
            },
            {
              label: { tr: "Sonraki Adım", en: "Next Step" },
              value: { tr: "Mutfak ve salon ekibine hazırlık notunu ilet", en: "Pass prep note to kitchen and floor team" },
            },
          ],
          note: {
            tr: "Masa düzeni ve karşılama saati kesinleşti; etkinlik öncesi sabah teyidi planlandı.",
            en: "Seating layout and arrival time confirmed; morning check-in scheduled.",
          },
        },
      },
      {
        id: "crm-kaan",
        stageId: "gorusuluyor",
        title: { tr: "Kaan · Yıldönümü Akşam Yemeği", en: "Kaan · Anniversary Dinner" },
        subtitle: { tr: "6 kişi · Çarşamba 20:30 · Birleşik kayıt", en: "6 guests · Wednesday 20:30 · Merged record" },
        channel: { tr: "Instagram DM + WhatsApp", en: "Instagram DM + WhatsApp" },
        lead: {
          title: { tr: "Kaan · Yıldönümü Akşam Yemeği", en: "Kaan · Anniversary Dinner" },
          status: { tr: "Görüşülüyor", en: "In Discussion" },
          channel: {
            tr: "Instagram DM + WhatsApp · 05xx xxx xx xx",
            en: "Instagram DM + WhatsApp · 05xx xxx xx xx",
          },
          fields: [
            {
              label: { tr: "Talep Özeti", en: "Request Summary" },
              value: { tr: "Pencere kenarı sessiz masa planı", en: "Quiet window-side table plan" },
            },
            {
              label: { tr: "Kişi Sayısı", en: "Party Size" },
              value: { tr: "6 kişi", en: "6 guests" },
            },
            {
              label: { tr: "Tarih & Saat", en: "Date & Time" },
              value: { tr: "Çarşamba · 20:30", en: "Wednesday · 20:30" },
            },
            {
              label: { tr: "Sonraki Adım", en: "Next Step" },
              value: { tr: "Masa düzenini onaylayıp hatırlatma kur", en: "Confirm table layout and schedule reminder" },
            },
          ],
          note: {
            tr: "Kaan önce Instagram DM'den menü sordu, ertesi gün WhatsApp'tan kişi sayısını paylaştı; iki konuşma tek müşteri kaydında otomatik birleştirildi.",
            en: "Kaan first asked about the menu on Instagram DM and shared his party size on WhatsApp the next day; both threads were automatically merged into one customer record.",
          },
        },
      },
    ],
  },
};
