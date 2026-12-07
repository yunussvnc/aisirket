import type { ServiceDemoScenario } from "./types";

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
    tr: "DM kutusuna gelen ders ve program sorularını yanıtlayan, tanışma seansı taleplerinde canlı müşteri kaydı oluşturup güncelleyen ve özel soruları ekibe devreden simülasyon.",
    en: "A simulation that answers class and schedule DMs, creates and updates a live lead card for intro sessions, and hands specialist questions over to your team.",
  },
  benefits: [
    {
      tr: "Reformer, mat, seviye ve akşam programı sorularını DM kutusunda beklemeden yanıtlar.",
      en: "Answers reformer, mat, level, and evening schedule questions right inside the DM inbox.",
    },
    {
      tr: "Tanışma seansı isteyen ziyaretçiler için yan panelde canlı müşteri kaydı açar ve günceller.",
      en: "Creates and enriches a live lead card in the side panel for intro session inquiries.",
    },
    {
      tr: "Sağlık hassasiyeti, özel ders veya ücret sorularını özetleyip eğitmen ekibinize devreder.",
      en: "Summarises health considerations, private class, or pricing inquiries and hands them to your instructors.",
    },
  ],
  initialSummary: {
    eyebrow: { tr: "DM otomasyon durumu", en: "DM automation status" },
    title: { tr: "Gelen kutusu aktif", en: "Inbox active" },
    body: {
      tr: "Ders programı ve seviye soruları anında yanıtlanır; tanışma seansı talepleri canlı müşteri kaydına dönüşür.",
      en: "Schedule and level questions are answered immediately; intro session inquiries become live lead records.",
    },
    tags: [
      { tr: "Instagram DM", en: "Instagram DM" },
      { tr: "Canlı kayıt", en: "Live lead" },
      { tr: "Ekip devri", en: "Team handoff" },
    ],
  },
  chat: {
    channelLabel: { tr: "Instagram DM Simülasyonu", en: "Instagram DM Simulation" },
    assistantName: { tr: "Denge Stüdyo", en: "Denge Studio" },
    inputPlaceholder: {
      tr: "Ders saatleri, tanışma seansı veya özel ders yazın…",
      en: "Ask about classes, intro sessions, or private lessons…",
    },
    initialMessages: [
      {
        id: "ig-init-1",
        sender: "assistant",
        text: {
          tr: "Merhaba, Denge Stüdyo'ya hoş geldiniz. Reformer ve mat derslerimiz, seviye gruplarımız ya da tanışma seansı hakkında sorunuz varsa buradayım.",
          en: "Hello, welcome to Denge Studio. I'm here if you have questions about our reformer and mat classes, level groups, or an intro session.",
        },
        time: "10:05",
      },
    ],
    presets: [
      {
        id: "ig-faq-classes",
        label: {
          tr: "Akşam reformer ve mat dersleri",
          en: "Evening reformer & mat classes",
        },
        userText: {
          tr: "Yeni başlıyorum, hafta içi akşam saatlerinde reformer veya mat dersleriniz var mı?",
          en: "I'm a beginner—do you have weekday evening reformer or mat classes?",
        },
        replies: [
          {
            id: "ig-rep-faq",
            sender: "assistant",
            text: {
              tr: "Başlangıç seviyesine uygun küçük gruplarımız var. Hafta içi 18:30 ve 19:45'te reformer, 19:00'da ise mat pilates seanslarımız düzenleniyor.",
              en: "We run small groups tailored for beginners. On weekdays we have reformer classes at 18:30 and 19:45, and mat Pilates at 19:00.",
            },
            time: "10:06",
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "Talep sınıflandırması", en: "Intent classification" },
          title: {
            tr: "Ders ve seviye sorusu yanıtlandı",
            en: "Class & level FAQ answered",
          },
          body: {
            tr: "Başlangıç seviyesi ve akşam programı sorusu stüdyo bilgisinden karşılandı; ziyaretçi tanışma seansına yönlendirilebilir.",
            en: "Beginner level and evening schedule question answered from studio info; visitor is ready for an intro session prompt.",
          },
          tags: [
            { tr: "Program SSS", en: "Schedule FAQ" },
            { tr: "Başlangıç", en: "Beginner" },
          ],
          nextAction: {
            tr: "Sonraki adım: Tanışma seansı talep edilirse canlı kayıt açılır.",
            en: "Next step: Create a live lead card if an intro session is requested.",
          },
        },
      },
      {
        id: "ig-intro-lead",
        label: {
          tr: "Tanışma seansı talebi oluştur",
          en: "Request an intro session",
        },
        userText: {
          tr: "Harika, Salı 18:30'daki başlangıç reformer için tanışma seansı kaydı açabilir miyiz? Adım Selin.",
          en: "Great, can we open an intro session request for Tuesday 18:30 beginner reformer? I'm Selin.",
        },
        replies: [
          {
            id: "ig-rep-intro",
            sender: "assistant",
            text: {
              tr: "Tabii Selin, Salı 18:30 başlangıç reformer tanışma seansı için ön kaydınızı oluşturdum. İletişim numaranızı da paylaşırsanız stüdyo ekibimiz seans onayını hızla iletsin.",
              en: "Of course Selin, I've created your intro session request for Tuesday 18:30 beginner reformer. If you share your phone number, our studio team can send your confirmation right away.",
            },
            time: "10:08",
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · Tanışma Seansı", en: "Selin · Intro Session" },
          status: { tr: "Yeni DM kaydı", en: "New DM lead" },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            {
              label: { tr: "Aday", en: "Lead" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Ders türü", en: "Class type" },
              value: { tr: "Reformer · Başlangıç", en: "Reformer · Beginner" },
            },
            {
              label: { tr: "Tercih", en: "Preferred slot" },
              value: { tr: "Salı · 18:30", en: "Tuesday · 18:30" },
            },
            {
              label: { tr: "İletişim", en: "Contact" },
              value: { tr: "Bekleniyor", en: "Pending" },
            },
          ],
          note: {
            tr: "DM üzerinden tanışma seansı talebi alındı; telefon bilgisi bekleniyor.",
            en: "Intro session requested via DM; awaiting phone number.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Canlı kayıt oluşturuldu", en: "Live lead created" },
          title: {
            tr: "Kategori: Tanışma seansı talebi",
            en: "Category: Intro session inquiry",
          },
          body: {
            tr: "Ders türü, seviye ve tercih edilen saat ayrıştırılarak yan panelde yeni müşteri kaydı açıldı.",
            en: "Class type, level, and preferred time were extracted into a new lead record in the side panel.",
          },
          tags: [
            { tr: "Tanışma seansı", en: "Intro session" },
            { tr: "Yeni kayıt", en: "New lead" },
          ],
          nextAction: {
            tr: "Sonraki adım: Telefon bilgisi gelince kayıt güncellenir.",
            en: "Next step: Update the record once the phone number arrives.",
          },
        },
      },
      {
        id: "ig-update-lead",
        label: {
          tr: "İletişim bilgisini paylaş ve güncelle",
          en: "Share phone & update lead",
        },
        userText: {
          tr: "Numaram 05xx xxx xx xx, ayrıca hafta sonu sabah gruplarına da açık olabilirim.",
          en: "My number is 05xx xxx xx xx, and I'm also open to weekend morning groups.",
        },
        replies: [
          {
            id: "ig-rep-update",
            sender: "assistant",
            text: {
              tr: "Teşekkürler Selin, telefonunuzu ve hafta sonu sabah alternatifinizi kaydınıza ekledim. Stüdyo koordinatörümüz en uygun tanışma seansını onaylamak için sizinle iletişime geçecek.",
              en: "Thank you Selin, I've added your number and weekend morning flexibility to your record. Our studio coordinator will reach out to confirm the best intro slot.",
            },
            time: "10:09",
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · Tanışma Seansı", en: "Selin · Intro Session" },
          status: {
            tr: "Doğrulandı · Onay sırasında",
            en: "Qualified · Ready to confirm",
          },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            {
              label: { tr: "Aday", en: "Lead" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "İletişim", en: "Phone" },
              value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
            },
            {
              label: { tr: "Ders türü", en: "Class type" },
              value: { tr: "Reformer · Başlangıç", en: "Reformer · Beginner" },
            },
            {
              label: { tr: "Uygunluk", en: "Availability" },
              value: {
                tr: "Salı 18:30 / Hafta sonu sabah",
                en: "Tue 18:30 / Weekend mornings",
              },
            },
          ],
          note: {
            tr: "İletişim bilgisi tamamlandı; koordinatör onayı için hazır.",
            en: "Contact details completed; ready for coordinator confirmation.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Kayıt güncellendi", en: "Record updated" },
          title: {
            tr: "Kategori: Nitelikli aday",
            en: "Category: Qualified lead",
          },
          body: {
            tr: "Telefon numarası ve alternatif zaman tercihi mevcut kayda işlendi; stüdyo ekibi doğrudan onay verebilir.",
            en: "Phone number and backup availability were merged into the existing lead so the studio team can confirm directly.",
          },
          tags: [
            { tr: "Kayıt güncel", en: "Lead updated" },
            { tr: "İletişim tamam", en: "Contact ready" },
          ],
          nextAction: {
            tr: "Sonraki adım: Koordinatör tanışma seansı saatini onaylar.",
            en: "Next step: Coordinator confirms the intro session slot.",
          },
        },
      },
      {
        id: "ig-handoff-private",
        label: {
          tr: "Bel hassasiyeti, özel ders ve ücret",
          en: "Back sensitivity, private class & pricing",
        },
        userText: {
          tr: "Bel fıtığı geçmişim var, birebir özel ders programı ve güncel paket ücretleri hakkında bilgi alabilir miyim?",
          en: "I have a history of lower back sensitivity—could I learn about one-on-one private sessions and current package pricing?",
        },
        replies: [
          {
            id: "ig-rep-handoff",
            sender: "assistant",
            text: {
              tr: "Sağlık geçmişinize uygun program planlaması ve güncel bilgiyi ekibimiz iletir. Notunuzu baş eğitmenimize ve stüdyo koordinatörümüze aktardım, size doğrudan dönüş yapacaklar.",
              en: "Our team handles tailored plans for health considerations as well as current pricing details. I've forwarded your note to our lead instructor and coordinator, who will reach out directly.",
            },
            time: "10:11",
            handoff: {
              title: {
                tr: "Özel ders değerlendirmesi ekibe devredildi",
                en: "Private session assessment handed over",
              },
              department: {
                tr: "Baş Eğitmen & Koordinasyon",
                en: "Lead Instructor & Coordination",
              },
              reason: {
                tr: "Bel hassasiyeti geçmişi ve birebir program/ücret bilgisi uzman değerlendirmesi gerektiriyor.",
                en: "Back sensitivity history and private program/pricing details require specialist review.",
              },
              summary: {
                tr: "Bel fıtığı geçmişi olan aday birebir özel ders ve güncel paket bilgisi talep etti; eğitmen değerlendirmesi bekleniyor.",
                en: "Visitor with lower back history requested one-on-one private sessions and current package info; awaiting instructor review.",
              },
            },
          },
        ],
        leadUpdate: {
          title: {
            tr: "Özel Ders Adayı · Değerlendirme",
            en: "Private Session Lead · Review",
          },
          status: { tr: "Ekibe devredildi", en: "Handed over to team" },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            {
              label: { tr: "Talep türü", en: "Request type" },
              value: { tr: "Birebir özel ders", en: "One-on-one private class" },
            },
            {
              label: { tr: "Özel not", en: "Special note" },
              value: {
                tr: "Bel hassasiyeti geçmişi",
                en: "Lower back sensitivity",
              },
            },
            {
              label: { tr: "Yönlendirme", en: "Assigned to" },
              value: { tr: "Baş eğitmen", en: "Lead instructor" },
            },
          ],
          note: {
            tr: "Ücret ve sağlık değerlendirmesi için otomasyon duraklatıldı; uzman ekip dönüş yapacak.",
            en: "Automation paused for pricing and health review; specialist team will follow up.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Ekip devri özeti", en: "Handoff summary" },
          title: {
            tr: "Uzman eğitmene aktarıldı",
            en: "Escalated to lead instructor",
          },
          body: {
            tr: "Sağlık hassasiyeti ve güncel ücret sorusu tespit edildi; asistan rakam veya tıbbi yönlendirme vermeden konuşmayı özetleyip ekibe devretti.",
            en: "Health sensitivity and pricing inquiry detected; the assistant shared no figures or medical advice and handed a summary to the team.",
          },
          tags: [
            { tr: "Ekibe devredildi", en: "Handed over" },
            { tr: "Özel ders", en: "Private class" },
            { tr: "Uzman onayı", en: "Specialist review" },
          ],
          nextAction: {
            tr: "Sonraki adım: Baş eğitmen ön değerlendirme ve güncel bilgiyi paylaşır.",
            en: "Next step: Lead instructor shares assessment and current details.",
          },
        },
      },
      {
        id: "ig-level-guide",
        label: { tr: "Seviyeme uygun ders önerisi", en: "Find the right class level" },
        userText: {
          tr: "Pilatese yeni başlayanım, daha önce hiç yapmadım. Hangi dersle başlamalıyım?",
          en: "I'm a complete beginner and have never tried Pilates before. Which class should I start with?",
        },
        replies: [
          {
            id: "ig-rep-level",
            sender: "assistant",
            text: {
              tr: "Hoş geldiniz! Daha önce deneyiminiz yoksa başlangıç seviyesi küçük grup reformer ya da temel mat dersiyle başlamanızı öneriyoruz. Hedefinizi ve daha önce spor yapıp yapmadığınızı paylaşırsanız en uygun seansı netleştirelim.",
              en: "Welcome! If you're new to Pilates, we recommend starting with our beginner small-group reformer or foundational mat class. Share your goal and movement background so we can match the best session.",
            },
            time: "10:13",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Yeni DM Kaydı · Seviye Eşleştirme",
            en: "New DM Lead · Level Match",
          },
          status: { tr: "Seviye kaydedildi", en: "Level recorded" },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            {
              label: { tr: "Seviye", en: "Level" },
              value: { tr: "Başlangıç (ilk deneyim)", en: "Beginner (first time)" },
            },
            {
              label: { tr: "Önerilen ders", en: "Recommended class" },
              value: {
                tr: "Başlangıç Reformer / Temel Mat",
                en: "Beginner Reformer / Foundational Mat",
              },
            },
          ],
          note: {
            tr: "Ziyaretçi yeni başlayan olarak işaretlendi; tanışma seansı için temel grup önerildi.",
            en: "Visitor tagged as beginner; foundational group suggested for an intro session.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Seviye sınıflandırması", en: "Level classification" },
          title: {
            tr: "Kategori: Başlangıç seviyesi yönlendirme",
            en: "Category: Beginner level guidance",
          },
          body: {
            tr: "Ziyaretçinin deneyim seviyesi kayda işlendi ve uygun başlangıç dersi önerildi.",
            en: "Visitor experience level was saved to the record with a matching beginner class suggestion.",
          },
          tags: [
            { tr: "Başlangıç seviyesi", en: "Beginner level" },
            { tr: "Kayıt güncellendi", en: "Lead updated" },
          ],
          nextAction: {
            tr: "Sonraki adım: Uygun gün seçilince tanışma seansı açılır.",
            en: "Next step: Open an intro session once a preferred day is chosen.",
          },
        },
      },
    ],
    keywordRules: [
      {
        id: "kw-ig-handoff-private",
        keywords: [
          "fiyat",
          "ücret",
          "paket",
          "kaç para",
          "ne kadar",
          "bel ağrı",
          "belim",
          "bel fıtığı",
          "fıtık",
          "sakatlık",
          "hamile",
          "birebir",
          "özel ders",
          "price",
          "pricing",
          "private",
          "back",
          "injury",
        ],
        replies: [
          {
            id: "kw-ig-rep-handoff",
            sender: "assistant",
            text: {
              tr: "Özel program planlaması ve güncel ücret bilgisini ekibimiz iletir. Mesajınızı özetleyip baş eğitmenimize ve koordinatörümüze aktardım, kısa sürede size dönüş yapacaklar.",
              en: "Our team shares tailored program plans and current pricing details. I've summarised your message and forwarded it to our lead instructor and coordinator, who will follow up shortly.",
            },
            time: "10:11",
            handoff: {
              title: {
                tr: "Özel soru ekibe devredildi",
                en: "Specialist inquiry handed over",
              },
              department: {
                tr: "Baş Eğitmen & Koordinasyon",
                en: "Lead Instructor & Coordination",
              },
              reason: {
                tr: "Özel ders, sağlık hassasiyeti veya güncel paket bilgisi ekip değerlendirmesi gerektiriyor.",
                en: "Private lessons, health considerations, or current package info require team review.",
              },
              summary: {
                tr: "Ziyaretçi özel ders, sağlık durumu veya güncel ücret hakkında bilgi istedi; uzman ekip dönüş yapacak.",
                en: "Visitor asked about private lessons, health considerations, or current pricing; specialist team will reply.",
              },
            },
          },
        ],
        leadUpdate: {
          title: {
            tr: "Özel Talep · Değerlendirme",
            en: "Specialist Inquiry · Review",
          },
          status: { tr: "Ekibe devredildi", en: "Handed over to team" },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            {
              label: { tr: "Talep türü", en: "Request type" },
              value: {
                tr: "Özel ders / güncel bilgi",
                en: "Private class / current info",
              },
            },
            {
              label: { tr: "Yönlendirme", en: "Assigned to" },
              value: {
                tr: "Baş eğitmen & koordinasyon",
                en: "Lead instructor & coordination",
              },
            },
          ],
          note: {
            tr: "Asistan fiyat veya tıbbi yönlendirme vermedi; talep ekibe aktarıldı.",
            en: "Assistant gave no figures or medical advice; request handed over to the team.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Ekip devri özeti", en: "Handoff summary" },
          title: {
            tr: "Uzman eğitmene aktarıldı",
            en: "Escalated to lead instructor",
          },
          body: {
            tr: "Özel ders, sağlık veya ücret sorusu tespit edilerek konuşma özetle birlikte ekibe devredildi.",
            en: "Private class, health, or pricing inquiry detected and handed over to the team with a summary.",
          },
          tags: [
            { tr: "Ekibe devredildi", en: "Handed over" },
            { tr: "Uzman onayı", en: "Specialist review" },
          ],
          nextAction: {
            tr: "Sonraki adım: Ekip güncel bilgi ve değerlendirmeyi paylaşır.",
            en: "Next step: Team shares assessment and current details.",
          },
        },
      },
      {
        id: "kw-ig-contact-update",
        keywords: [
          "numaram",
          "telefonum",
          "iletişim",
          "numara",
          "telefon",
          "hafta sonu",
          "phone",
          "number",
          "weekend",
        ],
        replies: [
          {
            id: "kw-ig-rep-update",
            sender: "assistant",
            text: {
              tr: "İletişim ve zaman tercihinizi kaydınıza ekledim. Stüdyo koordinatörümüz en uygun tanışma seansını onaylamak için sizinle iletişime geçecek.",
              en: "I've added your contact and timing preference to your record. Our studio coordinator will reach out to confirm the best intro slot.",
            },
            time: "10:09",
          },
        ],
        leadUpdate: {
          title: {
            tr: "DM Adayı · Tanışma Seansı",
            en: "DM Lead · Intro Session",
          },
          status: {
            tr: "Doğrulandı · Onay sırasında",
            en: "Qualified · Ready to confirm",
          },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            {
              label: { tr: "İletişim", en: "Phone" },
              value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
            },
            {
              label: { tr: "Uygunluk", en: "Availability" },
              value: {
                tr: "Akşam / Hafta sonu sabah",
                en: "Evening / Weekend mornings",
              },
            },
          ],
          note: {
            tr: "İletişim ve uygunluk bilgisi güncellendi; koordinatör onayı bekleniyor.",
            en: "Contact and availability updated; awaiting coordinator confirmation.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Kayıt güncellendi", en: "Record updated" },
          title: {
            tr: "Kategori: Nitelikli aday",
            en: "Category: Qualified lead",
          },
          body: {
            tr: "İletişim bilgisi ve zaman tercihi mevcut kayda eklendi.",
            en: "Contact details and timing preference added to the lead record.",
          },
          tags: [
            { tr: "Kayıt güncel", en: "Lead updated" },
            { tr: "İletişim tamam", en: "Contact ready" },
          ],
          nextAction: {
            tr: "Sonraki adım: Koordinatör tanışma seansı saatini onaylar.",
            en: "Next step: Coordinator confirms the intro session slot.",
          },
        },
      },
      {
        id: "kw-ig-intro",
        keywords: [
          "tanışma",
          "deneme",
          "kayıt",
          "seans",
          "katılmak",
          "intro",
          "register",
          "session",
          "sign up",
        ],
        replies: [
          {
            id: "kw-ig-rep-intro",
            sender: "assistant",
            text: {
              tr: "Tanışma seansı talebinizi memnuniyetle açtım. Tercih ettiğiniz gün, saat ve telefon numaranızı paylaşırsanız stüdyo ekibimiz onay için dönüş yapsın.",
              en: "I've happily opened your intro session request. Share your preferred day, time, and phone number so our studio team can confirm your spot.",
            },
            time: "10:08",
          },
        ],
        leadUpdate: {
          title: {
            tr: "Yeni DM Kaydı · Tanışma Seansı",
            en: "New DM Lead · Intro Session",
          },
          status: { tr: "Yeni DM kaydı", en: "New DM lead" },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            {
              label: { tr: "Talep türü", en: "Request type" },
              value: { tr: "Tanışma seansı", en: "Intro session" },
            },
            {
              label: { tr: "İletişim", en: "Contact" },
              value: { tr: "Bekleniyor", en: "Pending" },
            },
          ],
          note: {
            tr: "Tanışma seansı ilgisi kaydedildi; gün ve telefon bilgisi bekleniyor.",
            en: "Intro session interest logged; awaiting preferred day and phone.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Canlı kayıt oluşturuldu", en: "Live lead created" },
          title: {
            tr: "Kategori: Tanışma seansı talebi",
            en: "Category: Intro session inquiry",
          },
          body: {
            tr: "Tanışma seansı isteği yakalandı ve yan panelde yeni kayıt oluşturuldu.",
            en: "Intro session intent detected and a new lead card created in the side panel.",
          },
          tags: [
            { tr: "Tanışma seansı", en: "Intro session" },
            { tr: "Yeni kayıt", en: "New lead" },
          ],
          nextAction: {
            tr: "Sonraki adım: İletişim bilgisi alınınca kayıt güncellenir.",
            en: "Next step: Update the record once contact details are shared.",
          },
        },
      },
      {
        id: "kw-ig-level",
        keywords: [
          "yeni başlayanım",
          "başlangıç",
          "hiç yapmadım",
          "ileri seviye",
          "beginner",
        ],
        replies: [
          {
            id: "kw-ig-rep-level",
            sender: "assistant",
            text: {
              tr: "Seviyenize göre küçük gruplarımız var: yeni başlayanlar için temel reformer ve başlangıç mat dersleriyle başlıyoruz, deneyimli katılımcılar için orta ve ileri seviye gruplarımız bulunuyor. Daha önce pilates deneyiminiz oldu mu?",
              en: "We place guests by experience: beginners start with foundational reformer or mat classes, while experienced members join intermediate and advanced groups. Have you tried Pilates before?",
            },
            time: "10:13",
          },
        ],
        leadUpdate: {
          title: {
            tr: "DM Adayı · Seviye Bilgisi",
            en: "DM Lead · Experience Level",
          },
          status: { tr: "Seviye kaydedildi", en: "Level recorded" },
          channel: { tr: "Instagram DM", en: "Instagram DM" },
          fields: [
            {
              label: { tr: "Seviye", en: "Level" },
              value: { tr: "Başlangıç / Değerlendirme", en: "Beginner / Assessment" },
            },
            {
              label: { tr: "Önerilen ders", en: "Recommended class" },
              value: {
                tr: "Başlangıç Reformer veya Temel Mat",
                en: "Beginner Reformer or Foundational Mat",
              },
            },
          ],
          note: {
            tr: "Seviye bilgisi yan panel kaydına işlendi; uygun grup önerildi.",
            en: "Experience level saved to side-panel record with a suitable group match.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Seviye sınıflandırması", en: "Level classification" },
          title: {
            tr: "Kategori: Seviye ve ders eşleştirme",
            en: "Category: Level & class matching",
          },
          body: {
            tr: "Deneyim sorusu yakalandı, uygun ders önerildi ve seviye bilgisi müşteri kartına eklendi.",
            en: "Level inquiry matched, suitable class suggested, and level field added to the lead card.",
          },
          tags: [
            { tr: "Seviye eşleştirme", en: "Level match" },
            { tr: "Kayıt güncel", en: "Lead updated" },
          ],
          nextAction: {
            tr: "Sonraki adım: Uygun gün seçilince tanışma seansı planlanır.",
            en: "Next step: Schedule an intro session once a preferred day is chosen.",
          },
        },
      },
      {
        id: "kw-ig-schedule",
        keywords: [
          "reformer",
          "mat ders",
          "mat dersi",
          "ders",
          "program",
          "akşam",
          "saat",
          "seviye",
          "class",
          "schedule",
          "evening",
          "level",
        ],
        replies: [
          {
            id: "kw-ig-rep-faq",
            sender: "assistant",
            text: {
              tr: "Başlangıç ve orta seviyeye uygun küçük gruplarımız var. Hafta içi 18:30 ve 19:45'te reformer, 19:00'da ise mat pilates seanslarımız düzenleniyor.",
              en: "We run small groups for beginner and intermediate levels. On weekdays we have reformer classes at 18:30 and 19:45, and mat Pilates at 19:00.",
            },
            time: "10:06",
          },
        ],
        summaryUpdate: {
          eyebrow: { tr: "Talep sınıflandırması", en: "Intent classification" },
          title: {
            tr: "Ders ve seviye sorusu yanıtlandı",
            en: "Class & level FAQ answered",
          },
          body: {
            tr: "Ders türü, seviye veya saat sorusu doğrudan bilgi tabanından yanıtlandı.",
            en: "Class type, level, or schedule question answered directly from studio info.",
          },
          tags: [
            { tr: "Program SSS", en: "Schedule FAQ" },
            { tr: "Otomatik yanıt", en: "Auto-resolved" },
          ],
          nextAction: {
            tr: "Sonraki adım: Ziyaretçi tanışma seansı isterse kayıt açılır.",
            en: "Next step: Open a lead record if the visitor asks for an intro session.",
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
