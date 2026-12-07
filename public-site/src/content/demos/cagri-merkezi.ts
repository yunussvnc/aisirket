import type { ServiceDemoScenario } from "./types";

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
    tr: "Gelen klinik çağrılarını ses çalmadan metin dökümüyle simüle eden; randevu, bilgi ve acil yönlendirmeleri özet kartına dönüştüren karşılama akışı.",
    en: "A silent call-transcript simulation for incoming clinic calls that clarifies intent and produces a routing summary card for the front desk.",
  },
  benefits: [
    {
      tr: "Yoğun saatlerde gelen çağrıları bekletmeden karşılar, arayanın talebini nazikçe netleştirir.",
      en: "Greets incoming calls without hold times and clarifies the caller's request politely.",
    },
    {
      tr: "Tıbbi yorum ya da tedavi önerisi yapmaz; yalnızca randevu, klinik bilgisi ve doğru birime yönlendirme sağlar.",
      en: "Never gives medical opinions or treatment advice; handles only scheduling, clinic info, and routing.",
    },
    {
      tr: "Her görüşme sonunda sekreterlik ekranına hazır çağrı özeti ve sonraki adım kartı bırakır.",
      en: "Produces a concise call summary and next-step card for the front desk after every call.",
    },
    {
      tr: "Acil veya hassas durumları fark ettiğinde çağrıyı öncelikli notla klinik sekreterliğine devreder.",
      en: "Escalates urgent or sensitive calls to the clinic front desk with a priority handoff note.",
    },
  ],
  initialLead: {
    title: {
      tr: "Gelen Çağrı · Hat 01",
      en: "Incoming Call · Line 01",
    },
    status: { tr: "Karşılandı", en: "Answered" },
    channel: {
      tr: "Kuzey Diş Karşılama Hattı (Metin Dökümü)",
      en: "Kuzey Dental Reception Line (Transcript)",
    },
    fields: [
      {
        label: { tr: "Arayan", en: "Caller" },
        value: { tr: "Henüz belirtilmedi", en: "Not identified yet" },
      },
      {
        label: { tr: "Konu", en: "Topic" },
        value: { tr: "Talep bekleniyor", en: "Awaiting request" },
      },
      {
        label: { tr: "Yönlendirme", en: "Routing" },
        value: { tr: "Karşılama asistanı", en: "Reception assistant" },
      },
    ],
    note: {
      tr: "Aşağıdan örnek bir çağrı konusu seçin veya kendi cümlenizi yazın.",
      en: "Choose a sample call topic below or type your own message.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Çağrı Özeti & Yönlendirme", en: "Call Summary & Routing" },
    title: { tr: "Yeni Çağrı Bağlandı", en: "New Call Connected" },
    body: {
      tr: "Arayan kişinin talebi netleştiğinde çağrı özeti, etiketler ve sekreterlik yönlendirmesi burada otomatik güncellenir.",
      en: "Once the caller's intent is clear, the summary, tags, and desk routing update here automatically.",
    },
    tags: [
      { tr: "Sessiz döküm", en: "Silent transcript" },
      { tr: "Klinik kuralları", en: "Clinic rules" },
    ],
    nextAction: {
      tr: "Örnek bir çağrı senaryosu seçerek canlı dökümü izleyin.",
      en: "Select a sample call scenario to follow the live transcript.",
    },
  },
  chat: {
    channelLabel: {
      tr: "Çağrı Dökümü (Sessiz Simülasyon)",
      en: "Call Transcript (Silent Simulation)",
    },
    assistantName: {
      tr: "Kuzey Diş Karşılama",
      en: "Kuzey Dental Reception",
    },
    mode: "transcript",
    inputPlaceholder: {
      tr: "Örn: Randevumu yarına alabilir miyim?",
      en: "e.g., Can I move my appointment to tomorrow?",
    },
    initialMessages: [
      {
        id: "cm-sys-1",
        sender: "system",
        text: {
          tr: "Çağrı bağlandı · Ses kapalı, metin dökümü aktif",
          en: "Call connected · Audio muted, live transcript active",
        },
      },
      {
        id: "cm-init-1",
        sender: "assistant",
        text: {
          tr: "Merhaba, Kuzey Diş kliniğine hoş geldiniz. Randevu, çalışma saatleri veya sekreterliğe yönlendirme konusunda nasıl yardımcı olabilirim?",
          en: "Hello, welcome to Kuzey Dental Clinic. How can I help you with appointments, clinic hours, or reaching our front desk?",
        },
        time: "00:02",
      },
    ],
    presets: [
      {
        id: "cm-reschedule",
        label: { tr: "Randevu saat değişikliği", en: "Reschedule appointment" },
        userText: {
          tr: "Merhaba, ben Burak. Yarın 14.00'teki kontrol randevumu akşamüstü saatlerine alabilir miyiz?",
          en: "Hello, this is Burak. Could we move my 2:00 PM check-up tomorrow to late afternoon?",
        },
        replies: [
          {
            id: "cm-resch-1",
            sender: "assistant",
            text: {
              tr: "Merhaba Burak Bey, yarınki kontrol randevunuz için saat değişikliği talebinizi aldım. Akşamüstü 17.30 ve 18.15 için ön uygunluk görünüyor.",
              en: "Hello Burak, I have noted your request to move tomorrow's check-up. We show preliminary openings at 5:30 PM and 6:15 PM.",
            },
            time: "00:11",
          },
          {
            id: "cm-resch-2",
            sender: "assistant",
            text: {
              tr: "Tercihinizi kesinleştirmesi için notunuzu klinik sekreterliğine ilettim; kısa süre içinde sizi arayıp onaylayacaklar.",
              en: "I have sent your note to our clinic desk to confirm your preferred slot; they will call you back shortly.",
            },
            time: "00:19",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Burak · Randevu Değişikliği",
            en: "Burak · Reschedule Request",
          },
          status: { tr: "Sekreterlik onayında", en: "Pending desk confirmation" },
          channel: {
            tr: "Telefon çağrısı · 05xx xxx xx xx",
            en: "Phone call · 05xx xxx xx xx",
          },
          fields: [
            {
              label: { tr: "Arayan", en: "Caller" },
              value: { tr: "Burak", en: "Burak" },
            },
            {
              label: { tr: "Mevcut randevu", en: "Current slot" },
              value: { tr: "Yarın 14:00 · Kontrol", en: "Tomorrow 2:00 PM · Check-up" },
            },
            {
              label: { tr: "İstenen aralık", en: "Requested window" },
              value: { tr: "17:30 veya 18:15", en: "5:30 PM or 6:15 PM" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Klinik sekreterliği", en: "Clinic front desk" },
            },
          ],
          note: {
            tr: "Saat değişikliği talebi kaydedildi; kesin onay sekreterlik geri aramasıyla tamamlanacak.",
            en: "Reschedule request logged; final confirmation will be completed via front desk callback.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Çağrı Özeti & Yönlendirme", en: "Call Summary & Routing" },
          title: {
            tr: "Randevu Saati Değişiklik Talebi",
            en: "Appointment Reschedule Request",
          },
          body: {
            tr: "Burak, yarın 14:00'teki kontrol randevusunu akşamüstüne çekmek istiyor. 17:30 ve 18:15 ön seçenekleri paylaşıldı.",
            en: "Burak wants to move tomorrow's 2:00 PM check-up to late afternoon. Preliminary slots at 5:30 PM and 6:15 PM were shared.",
          },
          tags: [
            { tr: "Randevu değişikliği", en: "Reschedule" },
            { tr: "Kontrol", en: "Check-up" },
            { tr: "Geri arama", en: "Callback" },
          ],
          nextAction: {
            tr: "Klinik sekreterliği uygun saati kesinleştirip Burak'a dönüş yapacak.",
            en: "Clinic desk will confirm the final time and call Burak back.",
          },
        },
      },
      {
        id: "cm-first-visit",
        label: { tr: "İlk muayene yönlendirmesi", en: "First visit inquiry" },
        userText: {
          tr: "Merhaba, ben Selin (05xx xxx xx xx). Kliniğinize ilk kez geleceğim, genel kontrol için nasıl randevu alabilirim?",
          en: "Hello, I'm Selin (05xx xxx xx xx). I will be visiting your clinic for the first time—how can I book a general check-up?",
        },
        replies: [
          {
            id: "cm-first-1",
            sender: "assistant",
            text: {
              tr: "Hoş geldiniz Selin Hanım. İlk muayene için hafta içi sabah veya öğleden sonra uygun günleri planlayabiliriz; numaranızı not aldım.",
              en: "Welcome, Selin! For a first visit, we can arrange a weekday morning or afternoon slot; I have noted your callback number.",
            },
            time: "00:28",
          },
          {
            id: "cm-first-2",
            sender: "assistant",
            text: {
              tr: "İlk muayene talebinizi açtım; sekreterliğimiz uygun gün seçeneklerini paylaşmak üzere sizi arayacak.",
              en: "I have logged your first-visit request, and our front desk will call you with open days.",
            },
            time: "00:36",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Selin · İlk Muayene",
            en: "Selin · First Visit",
          },
          status: { tr: "Yeni kayıt", en: "New request" },
          channel: {
            tr: "Telefon çağrısı · 05xx xxx xx xx",
            en: "Phone call · 05xx xxx xx xx",
          },
          fields: [
            {
              label: { tr: "Arayan", en: "Caller" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Talep", en: "Request" },
              value: { tr: "İlk muayene · Genel kontrol", en: "First visit · General check-up" },
            },
            {
              label: { tr: "Tercih", en: "Preference" },
              value: { tr: "Hafta içi uygun saat", en: "Weekday opening" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Randevu planlama", en: "Scheduling desk" },
            },
          ],
          note: {
            tr: "Tıbbi değerlendirme hekim muayenesinde yapılır; sekreterlik yalnızca takvim planlaması için dönüş yapar.",
            en: "Clinical assessment takes place with the dentist; the front desk follows up for scheduling only.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Çağrı Özeti & Yönlendirme", en: "Call Summary & Routing" },
          title: {
            tr: "İlk Muayene Talebi Kaydedildi",
            en: "First-Visit Request Logged",
          },
          body: {
            tr: "Selin kliniğe ilk kez başvuruyor ve genel kontrol için hafta içi uygun günleri öğrenmek istiyor.",
            en: "Selin is a first-time caller asking for weekday openings for a general check-up.",
          },
          tags: [
            { tr: "İlk muayene", en: "First visit" },
            { tr: "Yeni hasta", en: "New patient" },
            { tr: "Takvim planlama", en: "Scheduling" },
          ],
          nextAction: {
            tr: "Sekreterlik hafta içi ilk muayene seçeneklerini paylaşmak için Selin'i arayacak.",
            en: "Front desk will call Selin to share available weekday first-visit slots.",
          },
        },
      },
      {
        id: "cm-hours-location",
        label: { tr: "Konum ve çalışma saatleri", en: "Location & clinic hours" },
        userText: {
          tr: "Cumartesi günleri açık mısınız? Bir de kliniğinizin tam konumu neredeydi?",
          en: "Are you open on Saturdays? Also, where exactly is your clinic located?",
        },
        replies: [
          {
            id: "cm-info-1",
            sender: "assistant",
            text: {
              tr: "Hafta içi 09.00 ile 19.00 arasında, cumartesi günleri 09.30 ile 15.00 arasında açığız. Pazar günleri kliniğimiz kapalıdır.",
              en: "We are open Monday to Friday from 9:00 AM to 7:00 PM, and Saturdays from 9:30 AM to 3:00 PM. We are closed on Sundays.",
            },
            time: "00:44",
          },
          {
            id: "cm-info-2",
            sender: "assistant",
            text: {
              tr: "Kliniğimiz Suadiye Bağdat Caddesi üzerinde, metro durağına yürüyerek beş dakika mesafede. Dilerseniz harita bağlantısını SMS ile gönderebilirim.",
              en: "We are on Bağdat Avenue in Suadiye, a five-minute walk from the metro station. I can send the map link via SMS if you like.",
            },
            time: "00:52",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Bilgi Çağrısı · Konum & Saat",
            en: "Info Call · Location & Hours",
          },
          status: { tr: "Yanıtlandı", en: "Resolved" },
          channel: { tr: "Telefon çağrısı", en: "Phone call" },
          fields: [
            {
              label: { tr: "Konu", en: "Topic" },
              value: { tr: "Çalışma saatleri ve adres", en: "Clinic hours & address" },
            },
            {
              label: { tr: "Saatler", en: "Hours" },
              value: {
                tr: "Hafta içi 09:00–19:00 · Cmt 09:30–15:00",
                en: "Mon–Fri 09:00–19:00 · Sat 09:30–15:00",
              },
            },
            {
              label: { tr: "Konum", en: "Location" },
              value: { tr: "Suadiye, Bağdat Caddesi", en: "Suadiye, Bağdat Avenue" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Ek işlem gerekmedi", en: "No follow-up needed" },
            },
          ],
          note: {
            tr: "Standart klinik bilgileri aktarıldı; sekreterlik meşgul edilmeden görüşme tamamlandı.",
            en: "Standard clinic info shared; call completed without occupying the front desk.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Çağrı Özeti & Yönlendirme", en: "Call Summary & Routing" },
          title: {
            tr: "Klinik Bilgisi Paylaşıldı",
            en: "Clinic Information Shared",
          },
          body: {
            tr: "Arayan kişiye cumartesi çalışma saatleri ve Suadiye şube ulaşım bilgisi aktarıldı.",
            en: "Caller received Saturday opening hours and directions to the Suadiye clinic.",
          },
          tags: [
            { tr: "Bilgi sorusu", en: "General inquiry" },
            { tr: "Çalışma saatleri", en: "Clinic hours" },
            { tr: "Otomatik tamamlandı", en: "Resolved automatically" },
          ],
          nextAction: {
            tr: "Çağrı bilgi aktarımıyla kapandı; ek geri arama gerekmiyor.",
            en: "Call closed after sharing info; no callback required.",
          },
        },
      },
      {
        id: "cm-urgent-handoff",
        label: { tr: "Acil durum — ekibe devir", en: "Urgent case — team handoff" },
        userText: {
          tr: "Şiddetli diş ağrım başladı ve yanağımda şişlik var, bugün hemen bir hekimle görüşebilir miyim?",
          en: "I have severe tooth pain and swelling in my cheek. Can I see a dentist today?",
        },
        replies: [
          {
            id: "cm-urg-1",
            sender: "assistant",
            text: {
              tr: "Çok geçmiş olsun. Tıbbi değerlendirme veya tedavi önerisi yapamıyorum; ancak durumunuzu öncelikli olarak hemen klinik sekreterliğimize aktarıyorum.",
              en: "I am sorry you are in discomfort. I cannot provide medical assessment or treatment advice, so I am transferring you immediately to our clinic desk as a priority.",
            },
            time: "01:00",
          },
          {
            id: "cm-urg-2",
            sender: "assistant",
            text: {
              tr: "Lütfen hatta kalın, sekreterlik ekibimiz kısa özetinizle birlikte çağrınızı şimdi devralıyor.",
              en: "Please stay on the line; our front desk team is picking up your call now with your brief summary.",
            },
            time: "01:08",
            handoff: {
              title: {
                tr: "Öncelikli Klinik Sekreterliği Devri",
                en: "Priority Transfer to Clinic Desk",
              },
              department: {
                tr: "Klinik Sekreterliği",
                en: "Clinic Front Desk",
              },
              reason: {
                tr: "Arayan kişi şiddetli ağrı ve şişlik bildirerek aynı gün hekim görüşmesi talep etti.",
                en: "Caller reported severe pain and swelling and asked for a same-day dentist visit.",
              },
              summary: {
                tr: "Teşhis veya ilaç önerisi verilmedi; aynı gün uygunluk kontrolü için canlı görüşmeye aktarıldı.",
                en: "No diagnosis or medication advice was given; transferred live for same-day slot check.",
              },
            },
          },
        ],
        leadUpdate: {
          title: {
            tr: "Öncelikli Çağrı · Aynı Gün Talep",
            en: "Priority Call · Same-Day Request",
          },
          status: { tr: "Sekreterliğe devredildi", en: "Handed over to desk" },
          channel: {
            tr: "Telefon çağrısı · Öncelikli hat",
            en: "Phone call · Priority line",
          },
          fields: [
            {
              label: { tr: "Talep", en: "Request" },
              value: { tr: "Aynı gün hekim görüşmesi", en: "Same-day dentist visit" },
            },
            {
              label: { tr: "Bildirim", en: "Caller note" },
              value: { tr: "Şiddetli ağrı ve şişlik", en: "Severe pain and swelling" },
            },
            {
              label: { tr: "Asistan sınırı", en: "Assistant boundary" },
              value: { tr: "Tıbbi yorum yapılmadı", en: "No medical advice given" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Klinik sekreterliği · Canlı devir", en: "Clinic desk · Live transfer" },
            },
          ],
          note: {
            tr: "Sağlık kuralı gereği asistan teşhis veya tedavi önerisi vermeden çağrıyı doğrudan klinik ekibine devretti.",
            en: "Per clinic policy, the assistant gave no diagnosis or treatment advice and transferred directly to staff.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Öncelikli Devir Özeti", en: "Priority Handoff Summary" },
          title: {
            tr: "Çağrı Klinik Sekreterliğine Devredildi",
            en: "Call Transferred to Clinic Front Desk",
          },
          body: {
            tr: "Arayan kişi şiddetli ağrı ve şişlik nedeniyle aynı gün hekim görüşmesi istiyor. Tıbbi öneri yapılmadan canlı sekreterlik devri başlatıldı.",
            en: "Caller requested a same-day visit due to severe pain and swelling. Live transfer to the clinic desk started without medical advice.",
          },
          tags: [
            { tr: "Öncelikli devir", en: "Priority handoff" },
            { tr: "Aynı gün talep", en: "Same-day request" },
            { tr: "Tıbbi yorum yok", en: "No medical advice" },
          ],
          nextAction: {
            tr: "Klinik sekreterliği aynı gün hekim takvimini kontrol ederek arayan kişiyi bilgilendirecek.",
            en: "Clinic desk will check same-day dentist availability and assist the caller directly.",
          },
        },
      },
      {
        id: "cm-insurance",
        label: { tr: "Sigorta ve anlaşmalı kurum", en: "Insurance & partner networks" },
        userText: {
          tr: "Özel sağlık sigortam var, kliniğinizde anlaşmalı kurum geçiyor mu?",
          en: "I have private health insurance—do you work with contracted insurance providers?",
        },
        replies: [
          {
            id: "cm-ins-1",
            sender: "assistant",
            text: {
              tr: "Anlaşmalı kurum ve sigorta kapsamına dair güncel bilgileri hasta kabul birimimiz paylaşıyor; bu konuda buradan teyit vermiyorum.",
              en: "Our patient admissions desk shares current information on insurance and partner networks, so I cannot confirm coverage details here.",
            },
            time: "01:16",
          },
          {
            id: "cm-ins-2",
            sender: "assistant",
            text: {
              tr: "Sizi şimdi hasta kabul birimimize yönlendiriyorum; kurum adınızı paylaştığınızda güncel kapsam bilgisini doğrudan aktaracaklar.",
              en: "I am routing you to our patient admissions desk now so they can confirm current partner details directly.",
            },
            time: "01:24",
            handoff: {
              title: {
                tr: "Hasta Kabul Birimine Yönlendirildi",
                en: "Routed to Patient Admissions",
              },
              department: {
                tr: "Hasta Kabul",
                en: "Patient Admissions",
              },
              reason: {
                tr: "Sigorta ve anlaşmalı kurum bilgisi güncel teyit gerektiriyor.",
                en: "Insurance and contracted provider details require live desk confirmation.",
              },
              summary: {
                tr: "Anlaşma veya kapsam teyidi verilmeden görüşme hasta kabul birimine aktarıldı.",
                en: "Transferred to patient admissions without stating coverage terms.",
              },
            },
          },
        ],
        leadUpdate: {
          title: {
            tr: "Anlaşmalı Kurum Sorusu",
            en: "Insurance Partner Inquiry",
          },
          status: { tr: "Hasta kabule yönlendirildi", en: "Routed to admissions" },
          channel: { tr: "Telefon çağrısı", en: "Phone call" },
          fields: [
            {
              label: { tr: "Konu", en: "Topic" },
              value: { tr: "Anlaşmalı kurum sorusu", en: "Partner network inquiry" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Hasta kabul birimi", en: "Patient admissions desk" },
            },
          ],
          note: {
            tr: "Asistan anlaşma veya kapsam bilgisi vermeden çağrıyı hasta kabul birimine yönlendirdi.",
            en: "Assistant shared no agreement details and routed the call to patient admissions.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Anlaşmalı kurum sorusu", en: "Partner network inquiry" },
          title: {
            tr: "Anlaşmalı kurum sorusu — Hasta Kabule Yönlendirildi",
            en: "Partner Network Inquiry — Routed to Admissions",
          },
          body: {
            tr: "Arayan kişi özel sağlık sigortası ve anlaşmalı kurum bilgisini sordu. Asistan teyit vermeden hasta kabul birimine yönlendirdi.",
            en: "Caller asked about private insurance and partner networks. Routed to patient admissions without confirming terms.",
          },
          tags: [
            { tr: "Anlaşmalı kurum sorusu", en: "Partner network inquiry" },
            { tr: "Hasta kabul", en: "Patient admissions" },
          ],
          nextAction: {
            tr: "Hasta kabul birimi güncel anlaşmalı kurum bilgisini doğrudan paylaşacak.",
            en: "Patient admissions will share current partner network details directly.",
          },
        },
      },
    ],
    keywordRules: [
      {
        id: "cm-kw-urgent",
        keywords: ["acil", "ağrı", "şişlik", "kanama", "urgent", "pain", "swelling"],
        replies: [
          {
            id: "cm-kw-urg-1",
            sender: "assistant",
            text: {
              tr: "Çok geçmiş olsun. Tıbbi değerlendirme veya tedavi önerisi yapamıyorum; ancak aynı gün uygunluk kontrolü için çağrınızı hemen klinik sekreterliğimize aktarıyorum.",
              en: "I am sorry you are in discomfort. I cannot offer medical advice, so I am transferring your call immediately to our clinic desk to check same-day availability.",
            },
            time: "00:10",
            handoff: {
              title: {
                tr: "Öncelikli Klinik Sekreterliği Devri",
                en: "Priority Transfer to Clinic Desk",
              },
              department: {
                tr: "Klinik Sekreterliği",
                en: "Clinic Front Desk",
              },
              reason: {
                tr: "Arayan kişi acil veya ağrılı bir durum bildirdi.",
                en: "Caller reported an urgent or painful issue.",
              },
              summary: {
                tr: "Tıbbi yorum yapılmadı; canlı sekreterlik görüşmesine aktarıldı.",
                en: "No medical advice given; transferred live to the clinic desk.",
              },
            },
          },
        ],
        leadUpdate: {
          title: {
            tr: "Öncelikli Çağrı · Acil Yönlendirme",
            en: "Priority Call · Urgent Routing",
          },
          status: { tr: "Sekreterliğe devredildi", en: "Handed over to desk" },
          channel: {
            tr: "Telefon çağrısı · Öncelikli hat",
            en: "Phone call · Priority line",
          },
          fields: [
            {
              label: { tr: "Konu", en: "Topic" },
              value: { tr: "Acil / hassas durum bildirimi", en: "Urgent / sensitive report" },
            },
            {
              label: { tr: "Asistan sınırı", en: "Assistant boundary" },
              value: { tr: "Tıbbi yorum yapılmadı", en: "No medical advice given" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Klinik sekreterliği · Canlı devir", en: "Clinic desk · Live transfer" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Öncelikli Devir Özeti", en: "Priority Handoff Summary" },
          title: {
            tr: "Çağrı Klinik Sekreterliğine Devredildi",
            en: "Call Transferred to Clinic Desk",
          },
          body: {
            tr: "Arayan kişi acil bir durum bildirdi; asistan tıbbi yorum yapmadan görüşmeyi klinik sekreterliğine aktardı.",
            en: "Caller reported an urgent issue; the assistant transferred the call to the front desk without medical advice.",
          },
          tags: [
            { tr: "Öncelikli devir", en: "Priority handoff" },
            { tr: "Tıbbi yorum yok", en: "No medical advice" },
          ],
          nextAction: {
            tr: "Klinik sekreterliği aynı gün uygunluk bilgisini arayan kişiyle paylaşacak.",
            en: "Front desk will share same-day availability with the caller.",
          },
        },
      },
      {
        id: "cm-kw-insurance",
        keywords: ["sigorta", "anlaşmalı", "kurum", "insurance"],
        replies: [
          {
            id: "cm-kw-ins-1",
            sender: "assistant",
            text: {
              tr: "Sigorta ve anlaşmalı kurumlar hakkında güncel bilgiyi hasta kabul birimimiz veriyor; buradan anlaşma teyidi paylaşmıyorum. Talebinizi hemen hasta kabul ekibine yönlendiriyorum.",
              en: "Our patient admissions desk provides current insurance and partner network details; I cannot confirm agreements here. I am routing your request to admissions now.",
            },
            time: "01:18",
            handoff: {
              title: {
                tr: "Hasta Kabul Birimine Yönlendirildi",
                en: "Routed to Patient Admissions",
              },
              department: {
                tr: "Hasta Kabul",
                en: "Patient Admissions",
              },
              reason: {
                tr: "Anlaşmalı kurum sorusu güncel hasta kabul onayı gerektiriyor.",
                en: "Insurance inquiry requires live confirmation from patient admissions.",
              },
              summary: {
                tr: "Arayan kişi sigorta/anlaşmalı kurum sordu; bilgi verilmeden hasta kabule aktarıldı.",
                en: "Caller asked about insurance/partner networks; routed to admissions without confirming details.",
              },
            },
          },
        ],
        leadUpdate: {
          title: {
            tr: "Anlaşmalı Kurum Sorusu",
            en: "Insurance Partner Inquiry",
          },
          status: { tr: "Hasta kabule yönlendirildi", en: "Routed to admissions" },
          channel: { tr: "Telefon çağrısı", en: "Phone call" },
          fields: [
            {
              label: { tr: "Konu", en: "Topic" },
              value: { tr: "Anlaşmalı kurum sorusu", en: "Partner network inquiry" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Hasta kabul birimi", en: "Patient admissions desk" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Anlaşmalı kurum sorusu", en: "Partner network inquiry" },
          title: {
            tr: "Anlaşmalı kurum sorusu — Hasta Kabule Yönlendirildi",
            en: "Partner Network Inquiry — Routed to Admissions",
          },
          body: {
            tr: "Arayan kişi sigorta veya anlaşmalı kurum kapsamını sordu; asistan teyit vermeden hasta kabul birimine yönlendirdi.",
            en: "Caller asked about insurance or partner coverage; routed to patient admissions without confirming terms.",
          },
          tags: [
            { tr: "Anlaşmalı kurum sorusu", en: "Partner network inquiry" },
            { tr: "Hasta kabul", en: "Patient admissions" },
          ],
          nextAction: {
            tr: "Hasta kabul birimi güncel anlaşmalı kurum bilgisini paylaşacak.",
            en: "Patient admissions will share current partner network details.",
          },
        },
      },
      {
        id: "cm-kw-reschedule",
        keywords: ["değiştir", "ertele", "saat değiş", "saatini", "akşamüstü", "reschedule", "move"],
        replies: [
          {
            id: "cm-kw-resch-1",
            sender: "assistant",
            text: {
              tr: "Randevu saati değişikliği talebinizi aldım. Uygun saatleri kesinleştirmesi için notunuzu klinik sekreterliğine iletiyorum; kısa süre içinde dönüş yapılacak.",
              en: "I have noted your appointment reschedule request and forwarded it to our clinic desk to confirm a new time shortly.",
            },
            time: "00:12",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Randevu Değişikliği Talebi",
            en: "Appointment Reschedule Request",
          },
          status: { tr: "Sekreterlik onayında", en: "Pending desk confirmation" },
          channel: { tr: "Telefon çağrısı", en: "Phone call" },
          fields: [
            {
              label: { tr: "Konu", en: "Topic" },
              value: { tr: "Mevcut randevu saat değişikliği", en: "Reschedule existing visit" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Klinik sekreterliği", en: "Clinic front desk" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Çağrı Özeti & Yönlendirme", en: "Call Summary & Routing" },
          title: {
            tr: "Randevu Değişikliği Sekreterliğe İletildi",
            en: "Reschedule Routed to Clinic Desk",
          },
          body: {
            tr: "Arayan kişi mevcut randevusunun saatini değiştirmek istiyor; geri arama kaydı açıldı.",
            en: "Caller requested a time change for an existing appointment; callback logged.",
          },
          tags: [
            { tr: "Randevu değişikliği", en: "Reschedule" },
            { tr: "Geri arama", en: "Callback" },
          ],
          nextAction: {
            tr: "Klinik sekreterliği yeni saat seçenekleri için dönüş yapacak.",
            en: "Clinic desk will call back with updated time slots.",
          },
        },
      },
      {
        id: "cm-kw-first-visit",
        keywords: ["ilk", "muayene", "kontrol", "randevu", "first", "booking"],
        replies: [
          {
            id: "cm-kw-first-1",
            sender: "assistant",
            text: {
              tr: "İlk muayene randevusu için talebinizi kaydettim. Sekreterliğimiz hafta içi uygun gün ve saatleri paylaşmak üzere size dönüş yapacak.",
              en: "I have logged your first-visit appointment request. Our front desk will call you back with available weekday slots.",
            },
            time: "00:12",
          },
        ],
        leadUpdate: {
          title: {
            tr: "İlk Muayene Talebi",
            en: "First Visit Request",
          },
          status: { tr: "Yeni kayıt", en: "New request" },
          channel: { tr: "Telefon çağrısı", en: "Phone call" },
          fields: [
            {
              label: { tr: "Konu", en: "Topic" },
              value: { tr: "İlk muayene · Genel kontrol", en: "First visit · General check-up" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Randevu planlama", en: "Scheduling desk" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Çağrı Özeti & Yönlendirme", en: "Call Summary & Routing" },
          title: {
            tr: "İlk Muayene Talebi Açıldı",
            en: "First-Visit Request Opened",
          },
          body: {
            tr: "Arayan kişi ilk muayene randevusu oluşturmak istiyor; sekreterlik planlama listesine eklendi.",
            en: "Caller wants to schedule a first visit; added to the front desk scheduling queue.",
          },
          tags: [
            { tr: "İlk muayene", en: "First visit" },
            { tr: "Takvim planlama", en: "Scheduling" },
          ],
          nextAction: {
            tr: "Sekreterlik uygun ilk muayene saatleri için geri arama yapacak.",
            en: "Front desk will call back with first-visit openings.",
          },
        },
      },
      {
        id: "cm-kw-hours-location",
        keywords: ["adres", "konum", "açık", "cumartesi", "çalışma saat", "hours", "location", "open", "saturday", "located", "address"],
        replies: [
          {
            id: "cm-kw-info-1",
            sender: "assistant",
            text: {
              tr: "Hafta içi 09.00–19.00, cumartesi 09.30–15.00 saatleri arasında açığız. Kliniğimiz Suadiye Bağdat Caddesi üzerinde, metroya beş dakika yürüme mesafesindedir.",
              en: "We are open Mon–Fri 9:00 AM–7:00 PM and Saturdays 9:30 AM–3:00 PM on Bağdat Avenue in Suadiye, five minutes from the metro.",
            },
            time: "00:11",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Bilgi Çağrısı · Konum & Saat",
            en: "Info Call · Location & Hours",
          },
          status: { tr: "Yanıtlandı", en: "Resolved" },
          channel: { tr: "Telefon çağrısı", en: "Phone call" },
          fields: [
            {
              label: { tr: "Konu", en: "Topic" },
              value: { tr: "Çalışma saatleri ve konum", en: "Clinic hours & location" },
            },
            {
              label: { tr: "Yönlendirme", en: "Routing" },
              value: { tr: "Ek işlem gerekmedi", en: "No follow-up needed" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Çağrı Özeti & Yönlendirme", en: "Call Summary & Routing" },
          title: {
            tr: "Klinik Bilgisi Paylaşıldı",
            en: "Clinic Information Shared",
          },
          body: {
            tr: "Çalışma saatleri ve Suadiye şube konumu paylaşıldı; ek sekreterlik işlemi gerekmedi.",
            en: "Clinic hours and Suadiye directions were shared; no further desk action needed.",
          },
          tags: [
            { tr: "Bilgi sorusu", en: "General inquiry" },
            { tr: "Otomatik tamamlandı", en: "Resolved automatically" },
          ],
          nextAction: {
            tr: "Çağrı bilgi aktarımıyla tamamlandı.",
            en: "Call completed with information shared.",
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
