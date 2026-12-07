import type { ServiceDemoScenario } from "./types";

export const whatsappTemsilciDemo: ServiceDemoScenario = {
  slug: "whatsapp-temsilci",
  serviceKey: "whatsapp",
  pattern: "chat",
  brandName: "Tane Kahve",
  brandSector: { tr: "Nitelikli kafe", en: "Specialty café" },
  title: {
    tr: "WhatsApp AI Müşteri Temsilcisi",
    en: "WhatsApp AI Customer Agent",
  },
  shortDescription: {
    tr: "Sık sorulan soruları yanıtlayan, rezervasyon ve etkinlik taleplerini sınıflandırıp kaydeden, fiyat veya özel organizasyonlarda ekibe devreden sohbet simülasyonu.",
    en: "A chat simulation that answers common questions, classifies and logs reservation or event inquiries, and hands pricing or private events over to your team.",
  },
  benefits: [
    {
      tr: "Saat, konum ve menü gibi sık sorulan soruları anında, sıcak ve tutarlı bir dille yanıtlar.",
      en: "Answers frequent questions on hours, location, and menu promptly in a warm, consistent tone.",
    },
    {
      tr: "Masa rezervasyonu ve atölye taleplerini ayrıştırıp yan panelde canlı müşteri kaydına dönüştürür.",
      en: "Extracts table reservation and workshop details into a structured live lead record.",
    },
    {
      tr: "Fiyat veya özel organizasyon gerektiren konularda rakam vermeden özetiyle ekibinize devreder.",
      en: "Hands pricing and private-event requests to your team with a clear summary, without quoting figures.",
    },
  ],
  initialLead: {
    title: { tr: "Yeni Sohbet · Beklemede", en: "New Chat · Waiting" },
    status: { tr: "Karşılama", en: "Greeting" },
    channel: { tr: "WhatsApp", en: "WhatsApp" },
    fields: [
      {
        label: { tr: "İşletme", en: "Business" },
        value: { tr: "Tane Kahve", en: "Tane Kahve" },
      },
      {
        label: { tr: "Durum", en: "State" },
        value: { tr: "Talep bekleniyor", en: "Awaiting request" },
      },
    ],
    note: {
      tr: "Müşteri bir rezervasyon veya etkinlik talebi paylaştığında kayıt burada canlı olarak güncellenir.",
      en: "When a guest shares a reservation or event request, the lead record updates live here.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Otomasyon durumu", en: "Automation status" },
    title: { tr: "Asistan devrede (simülasyon)", en: "Assistant on duty (simulation)" },
    body: {
      tr: "Standart sorular bilgi tabanından yanıtlanır; rezervasyonlar sınıflandırılır, fiyat ve özel etkinlikler ekibe devredilir.",
      en: "Standard questions are answered from the knowledge base; bookings are classified, and pricing or private events are handed to the team.",
    },
    tags: [
      { tr: "SSS hazır", en: "FAQ ready" },
      { tr: "Canlı kayıt", en: "Live lead" },
      { tr: "Ekip devri", en: "Team handoff" },
    ],
  },
  chat: {
    channelLabel: { tr: "WhatsApp Simülasyonu", en: "WhatsApp Simulation" },
    assistantName: { tr: "Tane Kahve Asistanı", en: "Tane Kahve Assistant" },
    inputPlaceholder: {
      tr: "Saat, rezervasyon veya etkinlik hakkında yazın…",
      en: "Ask about hours, reservations, or events…",
    },
    initialMessages: [
      {
        id: "wa-init-1",
        sender: "assistant",
        text: {
          tr: "Merhaba, Tane Kahve'ye hoş geldiniz. Çalışma saatlerimiz, menümüz ya da masa rezervasyonu hakkında nasıl yardımcı olabilirim?",
          en: "Hello, welcome to Tane Kahve. How can I help you with our opening hours, menu, or a table reservation?",
        },
        time: "09:10",
      },
    ],
    presets: [
      {
        id: "wa-faq-hours-menu",
        label: { tr: "Saatler, konum ve menü", en: "Hours, location & menu" },
        userText: {
          tr: "Hafta sonu kaça kadar açıksınız, kahvaltı menünüz ve konumunuz nasıl?",
          en: "How late are you open on weekends, and what are your location and breakfast options?",
        },
        replies: [
          {
            id: "wa-rep-faq",
            sender: "assistant",
            text: {
              tr: "Hafta içi 08:00–21:00, hafta sonu 09:00–22:00 arasında Moda Caddesi No: 42 adresindeyiz. Gün boyu taze demleme kahveler, bitkisel (yulaf ve badem) sütlü içecekler, vegan ve glutensiz fırın seçeneklerimiz bulunuyor.",
              en: "We are open 08:00–21:00 on weekdays and 09:00–22:00 on weekends at Moda Street No. 42. We serve freshly brewed coffee, plant-based (oat and almond) milk options, and daily vegan and gluten-free bakery items.",
            },
            time: "09:11",
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "Talep sınıflandırması", en: "Intent classification" },
          title: {
            tr: "Sık sorulan bilgi yanıtlandı",
            en: "FAQ answered automatically",
          },
          body: {
            tr: "Çalışma saatleri, adres ve menü sorusu doğrudan bilgi tabanından karşılandı; ekip müdahalesi gerekmedi.",
            en: "Opening hours, address, and menu inquiry resolved directly from the knowledge base with no team handoff needed.",
          },
          tags: [
            { tr: "SSS", en: "FAQ" },
            { tr: "Otomatik yanıt", en: "Auto-resolved" },
          ],
          nextAction: {
            tr: "Sonraki adım: Ziyaretçi rezervasyon isterse canlı kayıt açılacak.",
            en: "Next step: Open a live record if the guest asks to book.",
          },
        },
      },
      {
        id: "wa-reservation",
        label: {
          tr: "Cumartesi için masa rezervasyonu",
          en: "Saturday table reservation",
        },
        userText: {
          tr: "Cumartesi 11:00'de 4 kişi için bahçede masa ayırabilir miyiz? Adım Mert, numaram 05xx xxx xx xx.",
          en: "Could we book a garden table for 4 on Saturday at 11:00? I'm Mert, my number is 05xx xxx xx xx.",
        },
        replies: [
          {
            id: "wa-rep-res",
            sender: "assistant",
            text: {
              tr: "Harika Mert, Cumartesi 11:00 için 4 kişilik bahçe masası talebinizi kaydettim. Salon ekibimiz müsaitliği onaylayıp kısa süre içinde size dönüş yapacak.",
              en: "Great Mert, I have logged your request for a garden table for 4 on Saturday at 11:00. Our floor team will confirm availability and get back to you shortly.",
            },
            time: "09:12",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Mert · Masa Rezervasyonu",
            en: "Mert · Table Reservation",
          },
          status: {
            tr: "Sınıflandırıldı · Onay bekliyor",
            en: "Classified · Pending confirmation",
          },
          channel: { tr: "WhatsApp", en: "WhatsApp" },
          fields: [
            {
              label: { tr: "Misafir", en: "Guest" },
              value: { tr: "Mert", en: "Mert" },
            },
            {
              label: { tr: "İletişim", en: "Phone" },
              value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
            },
            {
              label: { tr: "Tarih & Saat", en: "Date & Time" },
              value: { tr: "Cumartesi · 11:00", en: "Saturday · 11:00" },
            },
            {
              label: { tr: "Kişi & Alan", en: "Party & Area" },
              value: { tr: "4 kişi · Bahçe", en: "4 guests · Garden" },
            },
          ],
          note: {
            tr: "Misafir bahçe oturumu tercih etti; salon onayı bekleniyor.",
            en: "Guest requested garden seating; awaiting floor confirmation.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Talep sınıflandırması", en: "Intent classification" },
          title: {
            tr: "Kategori: Masa rezervasyonu",
            en: "Category: Table reservation",
          },
          body: {
            tr: "Tarih, saat, kişi sayısı ve iletişim bilgisi sohbetten ayrıştırılarak rezervasyon kaydına işlendi.",
            en: "Date, time, party size, and contact details were extracted from chat into a structured reservation record.",
          },
          tags: [
            { tr: "Rezervasyon", en: "Reservation" },
            { tr: "Kayıt oluşturuldu", en: "Lead created" },
          ],
          nextAction: {
            tr: "Sonraki adım: Salon sorumlusu müsaitlik onayını gönderir.",
            en: "Next step: Floor lead sends availability confirmation.",
          },
        },
      },
      {
        id: "wa-workshop",
        label: {
          tr: "Kahve tadım atölyesi kaydı",
          en: "Coffee tasting workshop",
        },
        userText: {
          tr: "Pazar öğleden sonra 2 kişi kahve tadım atölyesine katılmak istiyoruz. Adım Elif.",
          en: "We'd like to join the coffee tasting workshop for 2 on Sunday afternoon. I'm Elif.",
        },
        replies: [
          {
            id: "wa-rep-workshop",
            sender: "assistant",
            text: {
              tr: "Memnuniyetle Elif, Pazar öğleden sonra 2 kişilik tadım atölyesi talebinizi aldım. Barista ekibimiz kontenjanı kontrol edip uygun seans saatlerini paylaşacak.",
              en: "Gladly Elif, I have noted your request for 2 spots at the Sunday afternoon tasting workshop. Our barista team will check capacity and share the open session times.",
            },
            time: "09:14",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Elif · Tadım Atölyesi Talebi",
            en: "Elif · Tasting Workshop Inquiry",
          },
          status: {
            tr: "Atölye listesine eklendi",
            en: "Added to workshop queue",
          },
          channel: { tr: "WhatsApp", en: "WhatsApp" },
          fields: [
            {
              label: { tr: "Misafir", en: "Guest" },
              value: { tr: "Elif", en: "Elif" },
            },
            {
              label: { tr: "Talep türü", en: "Request type" },
              value: {
                tr: "Kahve tadım atölyesi",
                en: "Coffee tasting workshop",
              },
            },
            {
              label: { tr: "Katılımcı", en: "Participants" },
              value: { tr: "2 kişi", en: "2 guests" },
            },
            {
              label: { tr: "Tercih", en: "Preference" },
              value: { tr: "Pazar öğleden sonra", en: "Sunday afternoon" },
            },
          ],
          note: {
            tr: "Kontenjan ve saat paylaşımı için barista ekibine yönlendirildi.",
            en: "Routed to the barista team for capacity and slot confirmation.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Talep sınıflandırması", en: "Intent classification" },
          title: {
            tr: "Kategori: Etkinlik / Atölye",
            en: "Category: Event / Workshop",
          },
          body: {
            tr: "Atölye ilgisi ve katılımcı sayısı kaydedildi; uygun seans bilgisini barista ekibi paylaşacak.",
            en: "Workshop interest and headcount captured; the barista team will share open sessions.",
          },
          tags: [
            { tr: "Atölye", en: "Workshop" },
            { tr: "Ön kayıt", en: "Pre-registration" },
          ],
          nextAction: {
            tr: "Sonraki adım: Barista ekibi Pazar seans saatlerini paylaşır.",
            en: "Next step: Barista team shares Sunday session times.",
          },
        },
      },
      {
        id: "wa-handoff-event",
        label: {
          tr: "Özel etkinlik ve fiyat bilgisi",
          en: "Private event & pricing",
        },
        userText: {
          tr: "25 kişilik ekip kahvaltısı ve özel ikram menüsü için fiyat öğrenebilir miyim?",
          en: "Could I get pricing for a 25-person team breakfast with a custom catering menu?",
        },
        replies: [
          {
            id: "wa-rep-handoff",
            sender: "assistant",
            text: {
              tr: "Özel organizasyon ve menü planlamasında güncel bilgiyi ekibimiz iletir. Talebinizi detaylarıyla etkinlik sorumlumuzun ekranına aktardım, en kısa sürede size dönüş yapacak.",
              en: "Our team shares up-to-date details for private events and custom menus. I have passed your request with all details to our events lead, who will get back to you shortly.",
            },
            time: "09:16",
            handoff: {
              title: {
                tr: "Özel etkinlik ve fiyat talebi devredildi",
                en: "Private event & pricing request handed over",
              },
              department: {
                tr: "Etkinlik & Operasyon",
                en: "Events & Operations",
              },
              reason: {
                tr: "Özel menü ve güncel ücretlendirme bilgisi ekip onayı gerektiriyor.",
                en: "Custom menu planning and current pricing require team review.",
              },
              summary: {
                tr: "25 kişilik ekip kahvaltısı ve özel ikram menüsü talebi; güncel bilgi ekibimiz tarafından paylaşılacak.",
                en: "25-person team breakfast with custom catering; current details will be shared by our team.",
              },
            },
          },
        ],
        leadUpdate: {
          title: {
            tr: "Kurumsal Grup · Özel Etkinlik",
            en: "Team Group · Private Event",
          },
          status: { tr: "Ekibe devredildi", en: "Handed over to team" },
          channel: { tr: "WhatsApp", en: "WhatsApp" },
          fields: [
            {
              label: { tr: "Talep türü", en: "Request type" },
              value: {
                tr: "Özel etkinlik & ikram",
                en: "Private event & catering",
              },
            },
            {
              label: { tr: "Grup büyüklüğü", en: "Group size" },
              value: { tr: "25 kişi", en: "25 guests" },
            },
            {
              label: { tr: "Öncelik", en: "Priority" },
              value: { tr: "Yüksek · Ekip yanıtı", en: "High · Team reply" },
            },
          ],
          note: {
            tr: "Asistan fiyat paylaşmadı; güncel bilgi ve menü planı etkinlik sorumlusuna aktarıldı.",
            en: "Assistant did not quote figures; current details and menu planning handed to events lead.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Ekip devri özeti", en: "Handoff summary" },
          title: {
            tr: "İnsan temsilciye aktarıldı",
            en: "Escalated to human team",
          },
          body: {
            tr: "Fiyat ve özel organizasyon içeriği nedeniyle otomasyon duraklatıldı ve sohbet özeti Etkinlik ekibine devredildi.",
            en: "Because the inquiry involves pricing and a custom event, automation paused and handed a summary to the Events team.",
          },
          tags: [
            { tr: "Ekibe devredildi", en: "Handed over" },
            { tr: "Fiyat sorusu", en: "Pricing inquiry" },
            { tr: "Özel etkinlik", en: "Private event" },
          ],
          nextAction: {
            tr: "Sonraki adım: Etkinlik sorumlusu güncel bilgiyi doğrudan iletir.",
            en: "Next step: Events lead sends current details directly.",
          },
        },
      },
    ],
    keywordRules: [
      {
        id: "kw-wa-pricing-event",
        keywords: [
          "fiyat",
          "ücret",
          "kaç para",
          "ne kadar",
          "özel etkinlik",
          "organizasyon",
          "kurumsal",
          "catering",
          "doğum günü",
          "kutlama",
          "grup",
          "toplu",
          "price",
          "pricing",
          "cost",
          "private event",
        ],
        replies: [
          {
            id: "kw-wa-rep-handoff",
            sender: "assistant",
            text: {
              tr: "Fiyat ve özel organizasyon konularında güncel bilgiyi ekibimiz iletir. Mesajınızı özetleyip etkinlik sorumlumuzun ekranına aktardım, kısa sürede size dönüş yapacak.",
              en: "Our team shares up-to-date details for pricing and private events. I have summarised your message and routed it to our events lead, who will reply shortly.",
            },
            time: "09:16",
            handoff: {
              title: {
                tr: "Fiyat / özel etkinlik talebi devredildi",
                en: "Pricing / private event inquiry handed over",
              },
              department: {
                tr: "Etkinlik & Operasyon",
                en: "Events & Operations",
              },
              reason: {
                tr: "Güncel ücretlendirme ve özel planlama ekip onayı gerektiriyor.",
                en: "Current pricing and custom planning require team confirmation.",
              },
              summary: {
                tr: "Müşteri fiyat veya özel etkinlik hakkında bilgi istedi; güncel bilgi ekibimiz tarafından iletilecek.",
                en: "Guest asked about pricing or a private event; our team will share current details.",
              },
            },
          },
        ],
        leadUpdate: {
          title: {
            tr: "Yeni Talep · Fiyat / Özel Etkinlik",
            en: "New Inquiry · Pricing / Private Event",
          },
          status: { tr: "Ekibe devredildi", en: "Handed over to team" },
          channel: { tr: "WhatsApp", en: "WhatsApp" },
          fields: [
            {
              label: { tr: "Talep türü", en: "Request type" },
              value: {
                tr: "Fiyat / özel organizasyon",
                en: "Pricing / private event",
              },
            },
            {
              label: { tr: "Öncelik", en: "Priority" },
              value: { tr: "Yüksek · Ekip yanıtı", en: "High · Team reply" },
            },
          ],
          note: {
            tr: "Asistan fiyat bilgisi vermedi; talep özetle birlikte ekibe aktarıldı.",
            en: "Assistant shared no figures; inquiry handed over to the team with a summary.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Ekip devri özeti", en: "Handoff summary" },
          title: {
            tr: "İnsan temsilciye aktarıldı",
            en: "Escalated to human team",
          },
          body: {
            tr: "Fiyat veya özel etkinlik talebi algılandı; güncel bilgiyi iletmek üzere konuşma ekibe devredildi.",
            en: "Pricing or private event inquiry detected; conversation handed to the team to share current details.",
          },
          tags: [
            { tr: "Ekibe devredildi", en: "Handed over" },
            { tr: "Fiyat sorusu", en: "Pricing inquiry" },
          ],
          nextAction: {
            tr: "Sonraki adım: Ekip sorumlusu güncel bilgiyi doğrudan paylaşır.",
            en: "Next step: Team lead shares current details directly.",
          },
        },
      },
      {
        id: "kw-wa-workshop",
        keywords: [
          "atölye",
          "tadım",
          "workshop",
          "tasting",
          "barista",
          "etkinlik",
        ],
        replies: [
          {
            id: "kw-wa-rep-workshop",
            sender: "assistant",
            text: {
              tr: "Kahve tadım atölyelerimiz hafta sonları küçük gruplarla yapılıyor. Katılımcı sayınızı ve tercih ettiğiniz günü yazarsanız barista ekibimiz kontenjan bilgisini paylaşsın.",
              en: "Our coffee tasting workshops run in small groups on weekends. Share your group size and preferred day and our barista team will confirm open spots.",
            },
            time: "09:14",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Yeni Talep · Tadım Atölyesi",
            en: "New Inquiry · Tasting Workshop",
          },
          status: {
            tr: "Atölye listesine eklendi",
            en: "Added to workshop queue",
          },
          channel: { tr: "WhatsApp", en: "WhatsApp" },
          fields: [
            {
              label: { tr: "Talep türü", en: "Request type" },
              value: {
                tr: "Kahve tadım atölyesi",
                en: "Coffee tasting workshop",
              },
            },
            {
              label: { tr: "Durum", en: "Status" },
              value: { tr: "Kontenjan kontrolü", en: "Checking capacity" },
            },
          ],
          note: {
            tr: "Atölye ilgisi kaydedildi; seans bilgisi barista ekibine iletildi.",
            en: "Workshop interest logged; routed to barista team for session times.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Talep sınıflandırması", en: "Intent classification" },
          title: {
            tr: "Kategori: Etkinlik / Atölye",
            en: "Category: Event / Workshop",
          },
          body: {
            tr: "Atölye talebi sınıflandırıldı ve ön kayıt listesine eklendi.",
            en: "Workshop inquiry classified and added to the pre-registration queue.",
          },
          tags: [
            { tr: "Atölye", en: "Workshop" },
            { tr: "Ön kayıt", en: "Pre-registration" },
          ],
          nextAction: {
            tr: "Sonraki adım: Barista ekibi uygun seans saatlerini iletir.",
            en: "Next step: Barista team shares available session slots.",
          },
        },
      },
      {
        id: "kw-wa-reservation",
        keywords: [
          "rezervasyon",
          "masa",
          "ayır",
          "bahçe",
          "yer ayır",
          "kişilik",
          "yer var mı",
          "reservation",
          "book",
          "table",
        ],
        replies: [
          {
            id: "kw-wa-rep-res",
            sender: "assistant",
            text: {
              tr: "Masa rezervasyonu talebinizi aldım. Gün, saat ve kişi sayınızı paylaştığınızda salon ekibimiz müsaitliği onaylayıp size dönüş yapacaktır.",
              en: "I have noted your table reservation request. Once you share the day, time, and party size, our floor team will confirm availability.",
            },
            time: "09:12",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Yeni Talep · Masa Rezervasyonu",
            en: "New Inquiry · Table Reservation",
          },
          status: {
            tr: "Sınıflandırıldı · Onay bekliyor",
            en: "Classified · Pending confirmation",
          },
          channel: { tr: "WhatsApp", en: "WhatsApp" },
          fields: [
            {
              label: { tr: "Talep türü", en: "Request type" },
              value: { tr: "Masa rezervasyonu", en: "Table reservation" },
            },
            {
              label: { tr: "Durum", en: "Status" },
              value: { tr: "Detay bekleniyor", en: "Collecting details" },
            },
          ],
          note: {
            tr: "Rezervasyon niyeti algılandı; salon ekibi onayı için kayıt açıldı.",
            en: "Reservation intent detected; lead opened for floor team confirmation.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Talep sınıflandırması", en: "Intent classification" },
          title: {
            tr: "Kategori: Masa rezervasyonu",
            en: "Category: Table reservation",
          },
          body: {
            tr: "Mesaj rezervasyon kategorisine ayrıldı ve yan panelde canlı kayıt oluşturuldu.",
            en: "Message classified under reservations with a live lead card created in the side panel.",
          },
          tags: [
            { tr: "Rezervasyon", en: "Reservation" },
            { tr: "Kayıt oluşturuldu", en: "Lead created" },
          ],
          nextAction: {
            tr: "Sonraki adım: Salon ekibi masa müsaitliğini onaylar.",
            en: "Next step: Floor team confirms table availability.",
          },
        },
      },
      {
        id: "kw-wa-hours-menu",
        keywords: [
          "saat",
          "açık",
          "adres",
          "konum",
          "nerede",
          "menü",
          "kahvaltı",
          "kruvasan",
          "vegan",
          "glutensiz",
          "sütsüz",
          "bitkisel",
          "open",
          "hours",
          "location",
          "address",
          "menu",
        ],
        replies: [
          {
            id: "kw-wa-rep-faq",
            sender: "assistant",
            text: {
              tr: "Hafta içi 08:00–21:00, hafta sonu 09:00–22:00 arasında Moda Caddesi No: 42 adresindeyiz. Gün boyu taze demleme kahveler, bitkisel (yulaf ve badem) sütlü içecekler, vegan ve glutensiz fırın seçeneklerimiz bulunuyor.",
              en: "We are open 08:00–21:00 on weekdays and 09:00–22:00 on weekends at Moda Street No. 42. We serve freshly brewed coffee, plant-based (oat and almond) milk options, and daily vegan and gluten-free bakery items.",
            },
            time: "09:11",
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "Talep sınıflandırması", en: "Intent classification" },
          title: {
            tr: "Sık sorulan bilgi yanıtlandı",
            en: "FAQ answered automatically",
          },
          body: {
            tr: "Saat, konum veya menü sorusu doğrudan yanıtlandı; ekip devri gerekmedi.",
            en: "Hours, location, or menu question answered directly with no handoff required.",
          },
          tags: [
            { tr: "SSS", en: "FAQ" },
            { tr: "Otomatik yanıt", en: "Auto-resolved" },
          ],
          nextAction: {
            tr: "Sonraki adım: Misafir yeni bir soru sorarsa sohbet devam eder.",
            en: "Next step: Continue assisting if the guest asks a follow-up.",
          },
        },
      },
    ],
    fallbackReply: {
      tr: "Bu demoda örnek sorulardan birini seçin.",
      en: "Please choose one of the sample questions in this demo.",
    },
  },
};
