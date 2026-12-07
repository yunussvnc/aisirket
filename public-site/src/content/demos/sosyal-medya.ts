import type { ServiceDemoScenario } from "./types";

export const sosyalMedyaDemo: ServiceDemoScenario = {
  slug: "sosyal-medya",
  serviceKey: "social",
  pattern: "steps",
  brandName: "Kıyı Evleri",
  brandSector: { tr: "Butik otel", en: "Boutique hotel" },
  title: {
    tr: "Sosyal Medya Otomasyonu",
    en: "Social Media Automation",
  },
  shortDescription: {
    tr: "Haftalık içerik takvimi, gönderi taslağı, görsel yönü ve yorum yanıtlarını tek akışta hazırlayıp onayınıza sunan simülasyon.",
    en: "A simulation that prepares a weekly content calendar, post draft, visual direction, and comment replies in one flow for your approval.",
  },
  benefits: [
    {
      tr: "Haftalık yayın planını marka tonunuza uygun taslaklara dönüştürür.",
      en: "Turns your weekly publishing plan into on-brand drafts.",
    },
    {
      tr: "Gelen yorumları önceliğe göre ayırıp sıcak yanıt taslakları hazırlar.",
      en: "Sorts incoming comments by priority and drafts warm replies.",
    },
    {
      tr: "Onayınız olmadan hiçbir gönderiyi veya yanıtı yayına almaz.",
      en: "Never publishes a post or reply without your team's approval.",
    },
  ],
  initialLead: {
    title: {
      tr: "Haftalık yayın paketi",
      en: "Weekly publishing pack",
    },
    status: {
      tr: "Hazırlanmayı bekliyor",
      en: "Ready to run",
    },
    channel: {
      tr: "Instagram · Kıyı Evleri",
      en: "Instagram · Kıyı Evleri",
    },
    fields: [
      {
        label: { tr: "Planlanan dönem", en: "Target week" },
        value: { tr: "Önümüzdeki hafta", en: "Upcoming week" },
      },
      {
        label: { tr: "Yayın kuralı", en: "Publishing rule" },
        value: { tr: "Onay sonrası paylaşım", en: "Publish after approval" },
      },
    ],
    note: {
      tr: "Akışı çalıştırdığınızda takvim, taslak ve yorum yanıtları burada canlı olarak güncellenir.",
      en: "Run the flow to watch the calendar, drafts, and comment replies populate live here.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Yayın özeti", en: "Publishing summary" },
    title: {
      tr: "Onay paketi henüz oluşturulmadı",
      en: "Approval pack not generated yet",
    },
    body: {
      tr: "Kıyı Evleri marka kurallarına göre haftalık plan, gönderi metni, görsel yönü ve yorum yanıtları sırayla hazırlanacak.",
      en: "The weekly plan, post copy, visual direction, and comment replies will be drafted step by step using Kıyı Evleri's brand rules.",
    },
    tags: [
      { tr: "İçerik takvimi", en: "Content calendar" },
      { tr: "Görsel yönü", en: "Visual direction" },
      { tr: "Yorum takibi", en: "Comment triage" },
    ],
  },
  steps: {
    runLabel: { tr: "Haftalık akışı çalıştır", en: "Run weekly flow" },
    resetLabel: { tr: "Başa sar", en: "Reset" },
    contextTitle: {
      tr: "Kıyı Evleri marka tonu ve kuralları",
      en: "Kıyı Evleri brand tone & rules",
    },
    contextItems: [
      {
        tr: "Sakin, samimi ve sade bir dil kullanılır; abartılı sıfatlardan kaçınılır.",
        en: "Use a calm, warm, understated voice; avoid exaggerated claims.",
      },
      {
        tr: "Avlu, sabah ışığı ve yerel tatlar gibi gerçek mekan ayrıntıları öne çıkarılır.",
        en: "Highlight real property details such as the courtyard, morning light, and local flavors.",
      },
      {
        tr: "Özel konaklama talepleri resepsiyon ekibine aktarılır; hiçbir içerik onay olmadan yayınlanmaz.",
        en: "Flag special stay requests for reception; nothing goes live without explicit approval.",
      },
    ],
    steps: [
      {
        id: "sm-step-1",
        title: {
          tr: "Haftalık içerik takvimi planlandı",
          en: "Weekly content calendar planned",
        },
        detail: {
          tr: "Mevsim dokusu ve son misafir soruları taranarak haftanın üç paylaşım günü ve teması belirlenir.",
          en: "Reviews seasonal notes and recent guest questions to pick three publishing slots and themes.",
        },
        outputLabel: { tr: "Haftalık takvim", en: "Weekly calendar" },
        output: {
          tr: "Salı 09.30 — Avluda sabah kahvaltısı (Fotoğraf serisi)\nPerşembe 18.00 — Taş odalarda akşamüstü ışığı (Kısa video)\nCumartesi 11.00 — Çevredeki sakin yürüyüş rotaları (Rehber kartı)",
          en: "Tue 09:30 — Morning breakfast in the courtyard (Photo carousel)\nThu 18:00 — Late-afternoon light in the stone rooms (Short video)\nSat 11:00 — Quiet coastal walking routes nearby (Guide card)",
        },
        leadUpdate: {
          title: {
            tr: "Haftalık yayın paketi",
            en: "Weekly publishing pack",
          },
          status: { tr: "Takvim hazır", en: "Calendar ready" },
          channel: {
            tr: "Instagram · Kıyı Evleri",
            en: "Instagram · Kıyı Evleri",
          },
          fields: [
            {
              label: { tr: "Planlanan gönderi", en: "Planned posts" },
              value: {
                tr: "3 içerik (Salı, Perşembe, Cumartesi)",
                en: "3 posts (Tue, Thu, Sat)",
              },
            },
            {
              label: { tr: "Ana tema", en: "Core theme" },
              value: {
                tr: "Sabah ışığı ve sakin kıyı ritmi",
                en: "Morning light and calm coastal rhythm",
              },
            },
            {
              label: { tr: "Onay durumu", en: "Approval status" },
              value: { tr: "Taslak hazırlanıyor", en: "Drafting in progress" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Takvim çıktısı", en: "Calendar output" },
          title: {
            tr: "3 günlük yayın akışı oluşturuldu",
            en: "Three-day publishing rhythm set",
          },
          body: {
            tr: "Hafta içi ve hafta sonu dengesi kurularak fotoğraf, kısa video ve rehber formatları dağıtıldı.",
            en: "Balanced weekday and weekend slots across photo, short video, and local guide formats.",
          },
          tags: [
            { tr: "Salı · Kahvaltı", en: "Tue · Breakfast" },
            { tr: "Perşembe · Işık", en: "Thu · Light" },
            { tr: "Cumartesi · Rota", en: "Sat · Routes" },
          ],
        },
      },
      {
        id: "sm-step-2",
        title: {
          tr: "Gönderi taslağı ve görsel yönü üretildi",
          en: "Post draft and visual direction generated",
        },
        detail: {
          tr: "Salı paylaşımı için marka diline uygun kısa metin, sade etiketler ve çekim notu hazırlanır.",
          en: "Drafts concise on-brand copy, clean hashtags, and a short shooting brief for Tuesday's post.",
        },
        outputLabel: {
          tr: "Salı gönderi taslağı + görsel yönü",
          en: "Tuesday draft + visual direction",
        },
        output: {
          tr: "Metin: Panjurlar aralanırken avluda taze demlenmiş çay ve sıcak ekmek kokusu. Kıyı Evleri'nde güne telaşsız başlamak isteyenler için masalar hazır.\nGörsel yönü: Doğal sabah ışığında taş masa detayı, el yapımı seramik fincan ve zeytin dalı gölgesi; sıcak, abartısız renk tonu.",
          en: "Copy: Freshly brewed tea and warm bread in the courtyard as the shutters open. Our tables are ready for an unhurried start to the day at Kıyı Evleri.\nVisual direction: Natural morning light over the stone table, handmade ceramic cup, and olive-branch shadow in warm, muted tones.",
        },
        leadUpdate: {
          title: {
            tr: "Haftalık yayın paketi",
            en: "Weekly publishing pack",
          },
          status: { tr: "Taslaklar üretiliyor", en: "Drafts generated" },
          channel: {
            tr: "Instagram · Kıyı Evleri",
            en: "Instagram · Kıyı Evleri",
          },
          fields: [
            {
              label: { tr: "Planlanan gönderi", en: "Planned posts" },
              value: {
                tr: "3 içerik (Salı taslağı tamam)",
                en: "3 posts (Tuesday draft ready)",
              },
            },
            {
              label: { tr: "Görsel yönü", en: "Visual direction" },
              value: {
                tr: "Avlu sabah ışığı · 3 kare çekim notu",
                en: "Courtyard morning light · 3-frame brief",
              },
            },
            {
              label: { tr: "Onay durumu", en: "Approval status" },
              value: { tr: "Yorum taraması sürüyor", en: "Scanning comments" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "İçerik taslağı", en: "Content draft" },
          title: {
            tr: "Salı metni ve çekim notu hazır",
            en: "Tuesday copy and photo brief ready",
          },
          body: {
            tr: "Metin iki cümlede tutuldu; çekim notu ekip telefonundan hızlıca uygulanabilecek doğal ışık açısına göre yazıldı.",
            en: "Copy stays within two calm sentences, paired with a natural-light brief the team can shoot on site.",
          },
          tags: [
            { tr: "Marka tonu uyumlu", en: "On-brand tone" },
            { tr: "Çekim notu eklendi", en: "Shot brief added" },
          ],
        },
      },
      {
        id: "sm-step-3",
        title: {
          tr: "Gelen yorumlar sınıflandırıldı",
          en: "Incoming comments classified",
        },
        detail: {
          tr: "Son paylaşıma gelen yorumlar konaklama sorusu, teşekkür ve özel istek başlıklarına ayrılır.",
          en: "Sorts comments on the latest post into stay inquiry, appreciation, and special request.",
        },
        outputLabel: { tr: "Yorum sınıflandırması", en: "Comment triage" },
        output: {
          tr: "Deniz · Konaklama sorusu (Öncelikli): \"Avlu tarafındaki odalar çocuklu aileler için uygun mu?\"\nKaan · Teşekkür: \"Geçen ay kaldık, bahçe kahvaltısını hala unutamadık.\"\nEce · Özel istek (Resepsiyon notu): \"Ekim ortasında küçük bir aile buluşması için üç oda yan yana ayarlanabilir mi?\"",
          en: "Deniz · Stay inquiry (Priority): \"Are the courtyard rooms comfortable for a family with a child?\"\nKaan · Appreciation: \"We stayed last month and still think about the garden breakfast.\"\nEce · Special request (Reception note): \"Could we arrange three adjacent rooms for a small family gathering in mid-October?\"",
        },
        leadUpdate: {
          title: {
            tr: "Haftalık yayın paketi",
            en: "Weekly publishing pack",
          },
          status: { tr: "Yorumlar ayrıştırıldı", en: "Comments sorted" },
          channel: {
            tr: "Instagram · Kıyı Evleri",
            en: "Instagram · Kıyı Evleri",
          },
          fields: [
            {
              label: { tr: "Planlanan gönderi", en: "Planned posts" },
              value: { tr: "3 içerik + çekim notu", en: "3 posts + shot brief" },
            },
            {
              label: { tr: "Yorum kuyruğu", en: "Comment queue" },
              value: {
                tr: "3 yorum (1 soru, 1 teşekkür, 1 özel istek)",
                en: "3 comments (1 inquiry, 1 note, 1 special request)",
              },
            },
            {
              label: { tr: "Resepsiyon aktarımı", en: "Reception flag" },
              value: {
                tr: "Ece · Ekim ortası 3 oda talebi",
                en: "Ece · Mid-October 3-room request",
              },
            },
          ],
        },
      },
      {
        id: "sm-step-4",
        title: {
          tr: "Yorum yanıt taslakları hazırlandı",
          en: "Comment reply drafts prepared",
        },
        detail: {
          tr: "Her yorum için Kıyı Evleri üslubunda kısa ve sıcak yanıt taslağı yazılır; özel istek resepsiyona not düşülür.",
          en: "Writes short, warm replies in Kıyı Evleri's tone and attaches a reception note for the group request.",
        },
        outputLabel: { tr: "Yanıt taslakları", en: "Reply drafts" },
        output: {
          tr: "Deniz'e: \"Merhaba Deniz, avlu katındaki geniş odalarımız çocuklu misafirlerimiz için oldukça rahat. Tarihlerinizi mesajla paylaşırsanız uygun oda seçeneklerini hemen aktaralım.\"\nKaan'a: \"Güzel sözleriniz için çok teşekkürler Kaan, yeni sezonda yeniden avluda ağırlamaktan mutluluk duyarız.\"\nEce'ye: \"Merhaba Ece, üç yan yana oda talebinizi resepsiyon ekibimize ilettik. Ekim ortası tarihleriniz için size doğrudan mesajdan dönüş yapacağız.\"",
          en: "To Deniz: \"Hi Deniz, our larger courtyard rooms work well for families with children. Send us your dates by DM and we will share the best room options right away.\"\nTo Kaan: \"Thank you so much for the kind note, Kaan—we would love to welcome you back to the courtyard next season.\"\nTo Ece: \"Hi Ece, we have shared your three-room request with our reception team and will follow up directly by message for your mid-October dates.\"",
        },
        summaryUpdate: {
          eyebrow: { tr: "Yorum yanıtları", en: "Comment replies" },
          title: {
            tr: "3 yanıt taslağı onaya hazır",
            en: "3 reply drafts ready for review",
          },
          body: {
            tr: "Deniz ve Kaan için sıcak yanıtlar hazırlandı; Ece'nin üç oda talebi resepsiyon ekibinin takip listesine eklendi.",
            en: "Warm replies are drafted for Deniz and Kaan, while Ece's three-room inquiry is logged for reception.",
          },
          tags: [
            { tr: "3 yanıt taslağı", en: "3 reply drafts" },
            { tr: "Resepsiyon notu açıldı", en: "Reception note logged" },
          ],
        },
      },
      {
        id: "sm-step-5",
        title: {
          tr: "Yayın öncesi onay paketi derlendi",
          en: "Pre-publishing approval pack assembled",
        },
        detail: {
          tr: "Takvim, gönderi metni, görsel yönü ve yorum yanıtları tek özet kartında toplanarak ekip onayına sunulur.",
          en: "Bundles the calendar, post copy, visual brief, and comment replies into one review pack for the team.",
        },
        outputLabel: { tr: "Ekip onay paketi", en: "Team approval pack" },
        output: {
          tr: "Onay sorumlusu: Selin (İşletme sahibi)\nPaket: 3 günlük takvim · Salı metni + çekim notu · 3 yorum yanıtı · 1 resepsiyon aktarımı\nDurum: Onay bekleniyor. Onay verildikten sonra gönderiler planlanan saatlere zamanlanır.",
          en: "Approver: Selin (Owner)\nPack: 3-day calendar · Tuesday copy + shot brief · 3 comment replies · 1 reception handoff\nStatus: Awaiting approval. Posts are scheduled only after sign-off.",
        },
        leadUpdate: {
          title: {
            tr: "Haftalık yayın paketi",
            en: "Weekly publishing pack",
          },
          status: { tr: "Onay bekliyor", en: "Awaiting approval" },
          channel: {
            tr: "Instagram · Kıyı Evleri",
            en: "Instagram · Kıyı Evleri",
          },
          fields: [
            {
              label: { tr: "Onay sorumlusu", en: "Approver" },
              value: { tr: "Selin (İşletme sahibi)", en: "Selin (Owner)" },
            },
            {
              label: { tr: "Paket içeriği", en: "Pack contents" },
              value: {
                tr: "3 plan, 1 taslak + görsel yönü, 3 yanıt",
                en: "3 slots, 1 draft + visual brief, 3 replies",
              },
            },
            {
              label: { tr: "Resepsiyon notu", en: "Reception note" },
              value: {
                tr: "Ece · 3 oda aile buluşması",
                en: "Ece · 3-room family gathering",
              },
            },
            {
              label: { tr: "Yayın durumu", en: "Publishing state" },
              value: {
                tr: "Onay sonrası otomatik zamanlama",
                en: "Scheduled after sign-off",
              },
            },
          ],
          note: {
            tr: "Hiçbir gönderi veya yorum yanıtı Selin onaylamadan yayına alınmaz.",
            en: "No post or comment reply goes live until Selin approves the pack.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Onay paketi hazır", en: "Approval pack ready" },
          title: {
            tr: "Haftalık sosyal medya paketi incelemeye hazır",
            en: "Weekly social pack ready for review",
          },
          body: {
            tr: "Takvim, Salı gönderi taslağı, çekim notu ve üç yorum yanıtı tek ekranda toplandı. Ekip dilediği satırı düzenleyip tek onayla zamanlayabilir.",
            en: "The calendar, Tuesday draft, shot brief, and three comment replies are bundled in one place so the team can tweak any line and approve.",
          },
          tags: [
            { tr: "İnsan onaylı", en: "Human-approved" },
            { tr: "Takvim + Taslak", en: "Calendar + Draft" },
            { tr: "Yorum kuyruğu", en: "Comment queue" },
          ],
          nextAction: {
            tr: "Sonraki adım: Selin paketi onayladığında Salı, Perşembe ve Cumartesi gönderileri zamanlanır.",
            en: "Next step: Once Selin approves, Tuesday, Thursday, and Saturday posts are scheduled.",
          },
        },
      },
    ],
  },
};
