import type { ServiceDemoScenario } from "./types";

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
    tr: "Mesajdan uygun saat seçimi, otomatik hatırlatma, değişiklik/iptal ve klinik ekibine devir akışını canlı deneyin.",
    en: "Try live messaging-based slot selection, automated reminders, rescheduling/cancellation, and clinic team handoff.",
  },
  benefits: [
    {
      tr: "Uygun muayene saatlerini sohbet içinde netleştirip ön kayıt açar.",
      en: "Confirms available appointment slots right inside chat and opens a booking record.",
    },
    {
      tr: "Randevu öncesi teyit ve hatırlatma mesajlarını düzenli yürütür.",
      en: "Handles pre-visit confirmations and reminders consistently.",
    },
    {
      tr: "Saat değişikliği ve iptallerde takvimi anında günceller, boşalan saati yeniden açar.",
      en: "Updates the schedule on changes or cancellations and reopens freed slots.",
    },
    {
      tr: "Hekim değerlendirmesi gerektiren sorularda yorum yapmadan klinik ekibine devreder.",
      en: "Routes clinical questions straight to the clinic team without offering medical advice.",
    },
  ],
  initialLead: {
    title: { tr: "Selin · Randevu Taslağı", en: "Selin · Appointment Draft" },
    status: { tr: "Beklemede", en: "Pending" },
    channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
    fields: [
      {
        label: { tr: "Danışan", en: "Patient" },
        value: { tr: "Selin", en: "Selin" },
      },
      {
        label: { tr: "Telefon", en: "Phone" },
        value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
      },
      {
        label: { tr: "İşlem", en: "Visit Type" },
        value: { tr: "Henüz seçilmedi", en: "Not selected yet" },
      },
      {
        label: { tr: "Seçilen Saat", en: "Selected Slot" },
        value: { tr: "Bekleniyor", en: "Waiting" },
      },
    ],
    note: {
      tr: "Sohbetten bir adım seçtiğinizde randevu kaydı burada canlı güncellenir.",
      en: "Pick a prompt in the chat to watch the appointment record update live.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Takvim & Hatırlatma", en: "Calendar & Reminders" },
    title: { tr: "Klinik takvimi senkronize", en: "Clinic calendar synced" },
    body: {
      tr: "Asistan yalnız randevu planlama, hatırlatma, değişiklik ve iptal adımlarını yürütür. Tıbbi değerlendirme gerektiren mesajları doğrudan klinik koordinasyonuna aktarır.",
      en: "The assistant handles scheduling, reminders, changes, and cancellations only. Messages needing clinical judgment are handed directly to clinic coordination.",
    },
    tags: [
      { tr: "Saat seçimi", en: "Slot selection" },
      { tr: "Otomatik hatırlatma", en: "Auto reminders" },
      { tr: "Klinik devir", en: "Clinic handoff" },
    ],
    nextAction: {
      tr: "Aşağıdaki örnek adımlardan birini seçin veya mesaj yazın.",
      en: "Choose a sample prompt below or type a message.",
    },
  },
  chat: {
    channelLabel: { tr: "WhatsApp · Randevu Asistanı", en: "WhatsApp · Booking Assistant" },
    assistantName: { tr: "Kuzey Diş Randevu", en: "Kuzey Dental Booking" },
    inputPlaceholder: {
      tr: "Örn: Yarın saat var mı veya randevumu değiştir…",
      en: "e.g. Any slots tomorrow or reschedule my visit…",
    },
    initialMessages: [
      {
        id: "rnd-init-1",
        sender: "assistant",
        text: {
          tr: "Merhaba Selin, Kuzey Diş randevu hattına hoş geldiniz. Yeni randevu, saat değişikliği, iptal ya da hatırlatma için buradayım.",
          en: "Hello Selin, welcome to Kuzey Dental booking desk. I can help with a new appointment, rescheduling, cancellation, or reminders.",
        },
        time: "10:15",
      },
    ],
    presets: [
      {
        id: "rnd-book",
        label: { tr: "Uygun saatleri sor", en: "Check available slots" },
        userText: {
          tr: "Yarın öğleden sonra ilk muayene için uygun saat var mı?",
          en: "Are there any available slots for an initial checkup tomorrow afternoon?",
        },
        replies: [
          {
            id: "rnd-book-rep-1",
            sender: "assistant",
            text: {
              tr: "Yarın öğleden sonra ilk muayene için 14:30 ve 16:00 saatlerimiz uygun. Hangisini ayıralım?",
              en: "We have 14:30 and 16:00 open tomorrow afternoon for an initial checkup. Which one would you prefer?",
            },
            time: "10:16",
          },
          {
            id: "rnd-book-rep-2",
            sender: "system",
            text: {
              tr: "14:30 için örnek ön kayıt oluşturuldu · Teyit bekleniyor",
              en: "Sample draft created for 14:30 · Awaiting confirmation",
            },
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · İlk Muayene", en: "Selin · Initial Checkup" },
          status: { tr: "Saat Seçildi", en: "Slot Selected" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Telefon", en: "Phone" },
              value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
            },
            {
              label: { tr: "İşlem", en: "Visit Type" },
              value: { tr: "İlk muayene", en: "Initial checkup" },
            },
            {
              label: { tr: "Seçilen Saat", en: "Selected Slot" },
              value: { tr: "Yarın · 14:30", en: "Tomorrow · 14:30" },
            },
          ],
          note: {
            tr: "14:30 saati takvimde ayrıldı; danışan onayı bekleniyor.",
            en: "14:30 is held on the calendar; waiting for patient confirmation.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Takvim Durumu", en: "Calendar Status" },
          title: { tr: "Ön kayıt açıldı: Yarın 14:30", en: "Draft held: Tomorrow 14:30" },
          body: {
            tr: "Seçilen saat diğer kanallardan çakışma olmaması için geçici olarak ayrıldı. Onay sonrası otomatik hatırlatma devreye girer.",
            en: "The selected slot is temporarily held to prevent double booking. Automated reminders activate once confirmed.",
          },
          tags: [
            { tr: "İlk muayene", en: "Initial checkup" },
            { tr: "Yarın 14:30", en: "Tomorrow 14:30" },
          ],
          nextAction: {
            tr: "Sonraki adım: Randevu teyidi ve hatırlatma planı.",
            en: "Next step: Confirm the visit and schedule reminders.",
          },
        },
      },
      {
        id: "rnd-confirm",
        label: { tr: "Randevuyu onayla & hatırlatma al", en: "Confirm & enable reminder" },
        userText: {
          tr: "Yarın 14:30 uygun, onaylıyorum. Randevudan önce hatırlatma da alabilir miyim?",
          en: "Tomorrow at 14:30 works, please confirm. Can I also get a reminder beforehand?",
        },
        replies: [
          {
            id: "rnd-confirm-rep-1",
            sender: "assistant",
            text: {
              tr: "Randevunuz yarın 14:30 için kesinleşti. Ziyaretinizden bir gün önce ve iki saat önce size kısa bir hatırlatma mesajı ileteceğiz.",
              en: "Your visit is confirmed for tomorrow at 14:30. We will send you a short reminder one day before and two hours before your appointment.",
            },
            time: "10:17",
          },
          {
            id: "rnd-confirm-rep-2",
            sender: "system",
            text: {
              tr: "Hatırlatma planlandı · Ziyaretten 2 saat önce teyit mesajı",
              en: "Reminder scheduled · Confirmation message 2 hours prior",
            },
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · İlk Muayene", en: "Selin · Initial Checkup" },
          status: { tr: "Onaylandı", en: "Confirmed" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Telefon", en: "Phone" },
              value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
            },
            {
              label: { tr: "Randevu", en: "Appointment" },
              value: { tr: "Yarın · 14:30", en: "Tomorrow · 14:30" },
            },
            {
              label: { tr: "Hatırlatma", en: "Reminder" },
              value: { tr: "Aktif (24 sa & 2 sa önce)", en: "Active (24h & 2h prior)" },
            },
          ],
          note: {
            tr: "Klinik adres tarifi ve hazırlık notu hatırlatma mesajına eklendi.",
            en: "Clinic directions and arrival note attached to the reminder message.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Teyit & Hatırlatma", en: "Confirmation & Reminder" },
          title: { tr: "Randevu kesinleşti ve hatırlatma kuruldu", en: "Visit confirmed and reminder set" },
          body: {
            tr: "Hatırlatma mesajında tek dokunuşla saat değiştirme veya iptal seçeneği sunulur; böylece son dakika boşlukları azalır.",
            en: "The reminder includes quick reschedule or cancel options, reducing last-minute no-shows.",
          },
          tags: [
            { tr: "Onaylandı", en: "Confirmed" },
            { tr: "Hatırlatma aktif", en: "Reminder active" },
          ],
          nextAction: {
            tr: "Gerekirse saati değiştirmeyi veya iptal etmeyi deneyin.",
            en: "Try rescheduling or cancelling if plans change.",
          },
        },
      },
      {
        id: "rnd-reschedule",
        label: { tr: "Saati değiştir", en: "Reschedule time" },
        userText: {
          tr: "Yarınki 14:30 randevumu Perşembe 16:00'ya alabilir miyiz?",
          en: "Could we move my tomorrow 14:30 appointment to Thursday at 16:00?",
        },
        replies: [
          {
            id: "rnd-reschedule-rep-1",
            sender: "assistant",
            text: {
              tr: "Tabii, randevunuzu Perşembe 16:00 olarak güncelledim. Yarınki 14:30 saati takvimde yeniden açıldı; hatırlatmanız yeni saate göre düzenlendi.",
              en: "Of course, I have moved your visit to Thursday at 16:00. Tomorrow's 14:30 slot is reopened on the calendar and your reminder is updated.",
            },
            time: "10:18",
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · İlk Muayene", en: "Selin · Initial Checkup" },
          status: { tr: "Saat Güncellendi", en: "Rescheduled" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Yeni Tarih", en: "New Date" },
              value: { tr: "Perşembe · 16:00", en: "Thursday · 16:00" },
            },
            {
              label: { tr: "Eski Saat", en: "Previous Slot" },
              value: { tr: "Yarın 14:30 (boşa çıktı)", en: "Tomorrow 14:30 (reopened)" },
            },
            {
              label: { tr: "Hatırlatma", en: "Reminder" },
              value: { tr: "Perşembe 14:00'e taşındı", en: "Moved to Thursday 14:00" },
            },
          ],
          note: {
            tr: "Kayıt tek kimlik altında güncellendi; yeni onay beklemiyor.",
            en: "Record updated under the same booking; no duplicate entry created.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Takvim Güncellemesi", en: "Schedule Update" },
          title: { tr: "Eski saat anında boşa çıkarıldı", en: "Previous slot freed immediately" },
          body: {
            tr: "Değişiklik tek mesajla tamamlandı. Yarın 14:30 dilimi başka bir danışanın seçebilmesi için otomatik olarak takvime geri döndü.",
            en: "The change finished in a single message. Tomorrow's 14:30 slot automatically returned to the calendar for other patients.",
          },
          tags: [
            { tr: "Perşembe 16:00", en: "Thursday 16:00" },
            { tr: "Boşalan saat açıldı", en: "Slot reopened" },
          ],
          nextAction: {
            tr: "İsterseniz iptal veya klinik ekibe devir senaryosunu deneyin.",
            en: "Try the cancellation or clinic team handoff step next.",
          },
        },
      },
      {
        id: "rnd-cancel",
        label: { tr: "Randevuyu iptal et", en: "Cancel appointment" },
        userText: {
          tr: "Programım değişti, randevumu iptal edebilir miyiz?",
          en: "My schedule changed, could we cancel my appointment?",
        },
        replies: [
          {
            id: "rnd-cancel-rep-1",
            sender: "assistant",
            text: {
              tr: "Anladım, randevunuzu iptal ettim ve hatırlatmaları durdurdum. Yeni bir gün belirlemek istediğinizde buradan yazmanız yeterli.",
              en: "Understood, I have cancelled your appointment and paused the reminders. Just message us here whenever you are ready to pick a new day.",
            },
            time: "10:19",
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · İlk Muayene", en: "Selin · Initial Checkup" },
          status: { tr: "İptal Edildi", en: "Cancelled" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Durum", en: "Status" },
              value: { tr: "İptal · Saat tekrar açık", en: "Cancelled · Slot reopened" },
            },
            {
              label: { tr: "Hatırlatma", en: "Reminder" },
              value: { tr: "Durduruldu", en: "Stopped" },
            },
            {
              label: { tr: "Sonraki Adım", en: "Next Step" },
              value: { tr: "Yeni gün talebi bekleniyor", en: "Ready for new date request" },
            },
          ],
          note: {
            tr: "İptal kaydı takvime işlendi; gereksiz hatırlatma gönderilmeyecek.",
            en: "Cancellation synced with the calendar; no further reminders will be sent.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "İptal Yönetimi", en: "Cancellation Handling" },
          title: { tr: "Takvim temizlendi, saat yeniden müsait", en: "Calendar cleared, slot available again" },
          body: {
            tr: "İptal talepleri telefon trafiği oluşturmadan kaydedilir ve açılan saatler diğer danışanlara anında sunulabilir.",
            en: "Cancellations are logged without tying up the phone line, making the freed time available right away.",
          },
          tags: [
            { tr: "İptal kaydedildi", en: "Cancellation logged" },
            { tr: "Hatırlatma durdu", en: "Reminders paused" },
          ],
          nextAction: {
            tr: "Klinik değerlendirme gerektiren devir adımını da görebilirsiniz.",
            en: "You can also test the clinical handoff step.",
          },
        },
      },
      {
        id: "rnd-clinical",
        label: { tr: "Hekime sorulacak klinik konu", en: "Ask a clinical question" },
        userText: {
          tr: "Dişimde hassasiyet ve ağrı başladı, gelmeden önce ne yapmalıyım?",
          en: "I started having tooth sensitivity and pain, what should I do before coming in?",
        },
        replies: [
          {
            id: "rnd-clinical-rep-1",
            sender: "assistant",
            text: {
              tr: "Ağrı ve hassasiyetle ilgili tıbbi yönlendirmeyi yalnızca klinik ekibimiz paylaşabilir. Notunuzu şimdi hasta koordinasyon ekibimize aktardım; en kısa sürede sizinle iletişime geçecekler.",
              en: "Only our clinical team can provide guidance on pain or sensitivity. I have passed your note to our patient coordination team right now and they will reach out shortly.",
            },
            time: "10:20",
            handoff: {
              title: {
                tr: "Klinik değerlendirme yönlendirmesi",
                en: "Clinical review routing",
              },
              department: {
                tr: "Klinik Hasta Koordinasyonu",
                en: "Clinic Patient Coordination",
              },
              reason: {
                tr: "Hekim değerlendirmesi gerektiren şikayet bildirimi (teşhis veya öneri verilmedi).",
                en: "Symptom report requiring clinician review (no diagnosis or advice given).",
              },
              summary: {
                tr: "Danışan: Selin (05xx xxx xx xx) · Ağrı/hassasiyet notu iletildi, öncelikli geri dönüş bekleniyor.",
                en: "Patient: Selin (05xx xxx xx xx) · Pain/sensitivity note logged, priority callback requested.",
              },
            },
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · Klinik Devir", en: "Selin · Clinic Handoff" },
          status: { tr: "Ekibe Devredildi", en: "Handed Over" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Telefon", en: "Phone" },
              value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
            },
            {
              label: { tr: "Yönlendirilen Birim", en: "Assigned Team" },
              value: { tr: "Klinik Hasta Koordinasyonu", en: "Clinic Patient Coordination" },
            },
            {
              label: { tr: "Kapsam", en: "Scope" },
              value: { tr: "Hekim ön değerlendirme talebi", en: "Clinician review request" },
            },
          ],
          note: {
            tr: "Asistan tıbbi yorum yapmadı; sohbet özetiyle birlikte klinik ekibine öncelikli görev açıldı.",
            en: "Assistant gave no medical advice; priority task opened for the clinic team with chat summary.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Güvenli Devir Kuralı", en: "Safe Handoff Rule" },
          title: { tr: "Tıbbi sorularda otomatik klinik devri", en: "Automatic clinic handoff for medical queries" },
          body: {
            tr: "Kuzey Diş asistanı teşhis koymaz ve tedavi önermez. Klinik değerlendirme gerektiren ifadeleri algıladığında konuşmayı özetleyip yetkili ekibe aktarır.",
            en: "The Kuzey Dental assistant never diagnoses or recommends treatment. When clinical symptoms appear, it summarizes and routes the thread to the clinic team.",
          },
          tags: [
            { tr: "Teşhis yok", en: "No diagnosis" },
            { tr: "Öncelikli geri dönüş", en: "Priority callback" },
          ],
          nextAction: {
            tr: "Klinik ekibi danışanı arayıp uygun muayene saatini netleştirir.",
            en: "The clinic team calls the patient to arrange an appropriate visit.",
          },
        },
      },
    ],
    keywordRules: [
      {
        id: "kw-clinical",
        keywords: ["ağrı", "sızı", "hassasiyet", "şişlik", "hekim", "doktor", "tedavi", "pain", "dentist", "toothache"],
        replies: [
          {
            id: "rnd-kw-clinical-1",
            sender: "assistant",
            text: {
              tr: "Klinik değerlendirme gerektiren konularda bilgi ve yönlendirmeyi yalnızca hekim ve klinik ekibimiz paylaşabilir. Mesajınızı şimdi hasta koordinasyon ekibimize devrettim.",
              en: "Only our clinicians and clinic team can guide you on clinical questions. I have just handed your message over to our patient coordination team.",
            },
            time: "10:21",
            handoff: {
              title: {
                tr: "Klinik değerlendirme yönlendirmesi",
                en: "Clinical review routing",
              },
              department: {
                tr: "Klinik Hasta Koordinasyonu",
                en: "Clinic Patient Coordination",
              },
              reason: {
                tr: "Tıbbi değerlendirme gerektiren mesaj tespit edildi; asistan yorum yapmadı.",
                en: "Message requiring clinical evaluation detected; assistant provided no medical advice.",
              },
              summary: {
                tr: "Danışan: Selin (05xx xxx xx xx) · Klinik ekip geri dönüşü planlandı.",
                en: "Patient: Selin (05xx xxx xx xx) · Clinic team callback queued.",
              },
            },
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · Klinik Devir", en: "Selin · Clinic Handoff" },
          status: { tr: "Ekibe Devredildi", en: "Handed Over" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Yönlendirilen Birim", en: "Assigned Team" },
              value: { tr: "Klinik Hasta Koordinasyonu", en: "Clinic Patient Coordination" },
            },
          ],
          note: {
            tr: "Tıbbi değerlendirme gerektiren konu doğrudan ekibe aktarıldı.",
            en: "Clinical inquiry routed directly to the clinic team.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Güvenli Devir Kuralı", en: "Safe Handoff Rule" },
          title: { tr: "Klinik ekibe aktarıldı", en: "Routed to clinic team" },
          body: {
            tr: "Teşhis ya da tedavi önerisi verilmeden talep yetkili koordinasyon ekibine iletildi.",
            en: "The request was passed to the coordination team without diagnosis or treatment advice.",
          },
          tags: [
            { tr: "Teşhis yok", en: "No diagnosis" },
            { tr: "Ekip devri", en: "Team handoff" },
          ],
        },
      },
      {
        id: "kw-cancel",
        keywords: ["iptal", "gelemiyorum", "vazgeç", "cancel"],
        replies: [
          {
            id: "rnd-kw-cancel-1",
            sender: "assistant",
            text: {
              tr: "Randevunuzu iptal ettim ve hatırlatma mesajlarını kapattım. Uygun olduğunuzda yeni bir gün için tekrar yazabilirsiniz.",
              en: "I have cancelled your appointment and turned off reminders. Message us again whenever you would like to pick a new date.",
            },
            time: "10:21",
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · İlk Muayene", en: "Selin · Initial Checkup" },
          status: { tr: "İptal Edildi", en: "Cancelled" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Durum", en: "Status" },
              value: { tr: "İptal · Saat tekrar açık", en: "Cancelled · Slot reopened" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "İptal Yönetimi", en: "Cancellation Handling" },
          title: { tr: "Randevu iptal edildi", en: "Appointment cancelled" },
          body: {
            tr: "Boşalan saat takvimde yeniden açıldı ve otomatik hatırlatmalar durduruldu.",
            en: "The freed slot is reopened on the calendar and automated reminders are stopped.",
          },
        },
      },
      {
        id: "kw-reschedule",
        keywords: ["değiştir", "ertele", "perşembe", "başka gün", "reschedule", "change", "move", "thursday"],
        replies: [
          {
            id: "rnd-kw-reschedule-1",
            sender: "assistant",
            text: {
              tr: "Randevunuzu Perşembe 16:00'ya taşıdım. Eski saatiniz takvimde tekrar açıldı ve hatırlatmanız güncellendi.",
              en: "I have moved your appointment to Thursday at 16:00. Your previous slot is reopened and your reminder is updated.",
            },
            time: "10:21",
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · İlk Muayene", en: "Selin · Initial Checkup" },
          status: { tr: "Saat Güncellendi", en: "Rescheduled" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Yeni Tarih", en: "New Date" },
              value: { tr: "Perşembe · 16:00", en: "Thursday · 16:00" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Takvim Güncellemesi", en: "Schedule Update" },
          title: { tr: "Yeni saat kaydedildi: Perşembe 16:00", en: "New slot saved: Thursday 16:00" },
          body: {
            tr: "Eski randevu saati boşa çıkarıldı, hatırlatma yeni güne taşındı.",
            en: "The previous slot was released and the reminder moved to the new date.",
          },
        },
      },
      {
        id: "kw-confirm",
        keywords: ["onay", "teyit", "hatırlatma", "geliyorum", "confirm", "reminder"],
        replies: [
          {
            id: "rnd-kw-confirm-1",
            sender: "assistant",
            text: {
              tr: "Yarın 14:30 randevunuzu onayladım. Ziyaretinizden bir gün önce ve iki saat önce hatırlatma mesajı ileteceğiz.",
              en: "Your tomorrow 14:30 visit is confirmed. We will send you reminders one day and two hours before your appointment.",
            },
            time: "10:21",
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · İlk Muayene", en: "Selin · Initial Checkup" },
          status: { tr: "Onaylandı", en: "Confirmed" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Randevu", en: "Appointment" },
              value: { tr: "Yarın · 14:30", en: "Tomorrow · 14:30" },
            },
            {
              label: { tr: "Hatırlatma", en: "Reminder" },
              value: { tr: "Aktif", en: "Active" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Teyit & Hatırlatma", en: "Confirmation & Reminder" },
          title: { tr: "Randevu onaylandı", en: "Appointment confirmed" },
          body: {
            tr: "Hatırlatma takvimi otomatik olarak devreye alındı.",
            en: "The reminder schedule is now active.",
          },
        },
      },
      {
        id: "kw-book",
        keywords: ["randevu", "müsait", "saat", "muayene", "yarın", "book", "slot", "appointment", "available", "checkup"],
        replies: [
          {
            id: "rnd-kw-book-1",
            sender: "assistant",
            text: {
              tr: "Yarın öğleden sonra ilk muayene için 14:30 ve 16:00 saatlerimiz uygun. Hangisini ayıralım?",
              en: "We have 14:30 and 16:00 open tomorrow afternoon for an initial checkup. Which slot would you like?",
            },
            time: "10:21",
          },
        ],
        leadUpdate: {
          title: { tr: "Selin · İlk Muayene", en: "Selin · Initial Checkup" },
          status: { tr: "Saat Seçildi", en: "Slot Selected" },
          channel: { tr: "WhatsApp · Kuzey Diş", en: "WhatsApp · Kuzey Dental" },
          fields: [
            {
              label: { tr: "Danışan", en: "Patient" },
              value: { tr: "Selin", en: "Selin" },
            },
            {
              label: { tr: "Uygun Saatler", en: "Available Slots" },
              value: { tr: "Yarın 14:30 / 16:00", en: "Tomorrow 14:30 / 16:00" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Takvim Durumu", en: "Calendar Status" },
          title: { tr: "Uygun saatler paylaşıldı", en: "Available slots shared" },
          body: {
            tr: "Danışan saat seçtiğinde ön kayıt otomatik oluşur ve teyit akışı başlar.",
            en: "Once the patient picks a time, a draft booking is created and confirmation starts.",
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
