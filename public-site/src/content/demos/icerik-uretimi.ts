// STUB: geliştirici ajan bu dosyayı özgün senaryo ile değiştirecek.
import type { ServiceDemoScenario } from "./types";

export const icerikUretimiDemo: ServiceDemoScenario = {
  slug: "icerik-uretimi",
  serviceKey: "content",
  pattern: "steps",
  brandName: "Çizgi & Taş",
  brandSector: { tr: "Mimarlık ofisi", en: "Architecture studio" },
  title: {
    tr: "İçerik Üretim Sistemi",
    en: "Content Production System",
  },
  shortDescription: {
    tr: "Web formundan gelen keşif talebini ayrıştırıp proje tablosuna işleyen, görevi mimara atayan ve ön bilgilendirme e-posta taslağı hazırlayan akış simülasyonu.",
    en: "A workflow simulation that parses a web discovery inquiry, logs it in the project sheet, assigns the architect task, and drafts the client intro e-mail.",
  },
  benefits: [
    {
      tr: "Formdan tabloya elle kopyalama ve veri kaybını ortadan kaldırır.",
      en: "Removes manual copy-pasting between web forms and project sheets.",
    },
    {
      tr: "Gelen talebi proje türüne göre doğru ekip üyesine anında görev olarak atar.",
      en: "Routes each inquiry to the right team member based on project scope.",
    },
    {
      tr: "Müşteriye gönderilecek ön bilgilendirme e-postasını eksiksiz taslak olarak hazırlar.",
      en: "Prepares a complete client intro e-mail draft ready for quick review.",
    },
  ],
  initialLead: {
    title: {
      tr: "Yeni keşif talebi",
      en: "New discovery inquiry",
    },
    status: {
      tr: "Form alındı",
      en: "Form received",
    },
    channel: {
      tr: "Web sitesi keşif formu · Çizgi & Taş",
      en: "Website inquiry form · Çizgi & Taş",
    },
    fields: [
      {
        label: { tr: "Başvuran", en: "Applicant" },
        value: { tr: "Mert", en: "Mert" },
      },
      {
        label: { tr: "Telefon", en: "Phone" },
        value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
      },
      {
        label: { tr: "Durum", en: "State" },
        value: { tr: "Ayrıştırılmayı bekliyor", en: "Waiting to be parsed" },
      },
    ],
    note: {
      tr: "Akışı çalıştırdığınızda formun tabloya, görev listesine ve e-posta taslağına aktarımı adım adım görünür.",
      en: "Run the workflow to watch the form move into the sheet, task board, and e-mail draft step by step.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Süreç durumu", en: "Workflow status" },
    title: {
      tr: "Keşif talebi işlenmeye hazır",
      en: "Discovery inquiry ready to process",
    },
    body: {
      tr: "Web formundan gelen ham mesaj ayrıştırılacak, proje tablosuna eklenecek, ilgili mimara atanacak ve ön bilgilendirme taslağı hazırlanacak.",
      en: "The raw web submission will be parsed, logged in the project sheet, assigned to an architect, and turned into an intro e-mail draft.",
    },
    tags: [
      { tr: "Web formu", en: "Web form" },
      { tr: "Proje tablosu", en: "Project sheet" },
      { tr: "Görev + E-posta", en: "Task + E-mail" },
    ],
  },
  steps: {
    runLabel: { tr: "Akışı çalıştır", en: "Run workflow" },
    resetLabel: { tr: "Başa sar", en: "Reset" },
    contextTitle: {
      tr: "Çizgi & Taş ofis akış kuralları",
      en: "Çizgi & Taş studio workflow rules",
    },
    contextItems: [
      {
        tr: "Her yeni web formu standart alanlara ayrıştırılır ve mükerrer kayıt kontrolünden geçer.",
        en: "Every web form is parsed into structured fields and checked for duplicates.",
      },
      {
        tr: "Konut yenileme talepleri doğrudan ilgili proje mimarının görev listesine atanır.",
        en: "Residential renovation inquiries are assigned directly to the residential lead architect.",
      },
      {
        tr: "Müşteriye gidecek ön bilgilendirme e-postası gönderim öncesi onay taslağı olarak hazırlanır.",
        en: "Client intro e-mails are prepared as reviewable drafts before sending.",
      },
    ],
    steps: [
      {
        id: "is-step-1",
        title: {
          tr: "Web formu ayrıştırıldı",
          en: "Web form parsed",
        },
        detail: {
          tr: "Mert'in serbest metin olarak yazdığı keşif talebinden proje türü, konum, kapsam ve hedef dönem çıkarılır.",
          en: "Extracts project type, location, scope, and target season from Mert's written inquiry.",
        },
        outputLabel: { tr: "Ayrıştırılan alanlar", en: "Parsed fields" },
        output: {
          tr: "Başvuran: Mert · Telefon: 05xx xxx xx xx\nProje türü: Konut yenileme · Konum: Kadıköy\nKapsam: Mutfak ve salon düzenlemesi, zemin yenileme\nHedef dönem: Sonbahar başlangıcı",
          en: "Applicant: Mert · Phone: 05xx xxx xx xx\nProject type: Residential renovation · Location: Kadıköy\nScope: Kitchen and living room layout, flooring renewal\nTarget period: Early autumn",
        },
        leadUpdate: {
          title: {
            tr: "Mert · Konut yenileme",
            en: "Mert · Residential renovation",
          },
          status: { tr: "Form ayrıştırıldı", en: "Form parsed" },
          channel: {
            tr: "Web sitesi keşif formu · Kadıköy",
            en: "Website inquiry form · Kadıköy",
          },
          fields: [
            {
              label: { tr: "Başvuran", en: "Applicant" },
              value: { tr: "Mert", en: "Mert" },
            },
            {
              label: { tr: "Telefon", en: "Phone" },
              value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
            },
            {
              label: { tr: "Kapsam", en: "Scope" },
              value: {
                tr: "Mutfak ve salon düzenlemesi",
                en: "Kitchen & living room renewal",
              },
            },
            {
              label: { tr: "Hedef dönem", en: "Target season" },
              value: { tr: "Sonbahar başlangıcı", en: "Early autumn" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 1 · Ayrıştırma", en: "Step 1 · Parsing" },
          title: {
            tr: "Ham form verisi yapılandırıldı",
            en: "Raw form text structured",
          },
          body: {
            tr: "Zorunlu alanların tamamı yakalandı; proje türü konut yenileme olarak etiketlendi.",
            en: "All required fields were captured and tagged as a residential renovation project.",
          },
          tags: [
            { tr: "Konut yenileme", en: "Residential" },
            { tr: "Kadıköy", en: "Kadıköy" },
          ],
        },
      },
      {
        id: "is-step-2",
        title: {
          tr: "Proje tablosuna satır yazıldı",
          en: "Row logged in project sheet",
        },
        detail: {
          tr: "Mevcut kayıtlarla çakışma kontrolü yapılır ve Çizgi & Taş proje takip tablosunda yeni satır açılır.",
          en: "Checks for duplicate entries and appends a new tracked row to the Çizgi & Taş project sheet.",
        },
        outputLabel: { tr: "Tablo kaydı", en: "Spreadsheet record" },
        output: {
          tr: "Kayıt kodu: CT-204 · Mükerrer kontrolü: Temiz\nSekme: 2026 Keşif Talepleri · Aşama: Ön inceleme\nÖzet sütunu: Mert | Kadıköy | Mutfak ve salon yenileme | Sonbahar",
          en: "Record ID: CT-204 · Duplicate check: Clear\nSheet: 2026 Discovery Inquiries · Stage: Initial review\nSummary row: Mert | Kadıköy | Kitchen & living room | Early autumn",
        },
        leadUpdate: {
          title: {
            tr: "Mert · Konut yenileme",
            en: "Mert · Residential renovation",
          },
          status: { tr: "Tabloya işlendi", en: "Logged in sheet" },
          channel: {
            tr: "Kayıt kodu: CT-204 · Kadıköy",
            en: "Record ID: CT-204 · Kadıköy",
          },
          fields: [
            {
              label: { tr: "Kayıt kodu", en: "Record ID" },
              value: { tr: "CT-204", en: "CT-204" },
            },
            {
              label: { tr: "Başvuran", en: "Applicant" },
              value: { tr: "Mert · 05xx xxx xx xx", en: "Mert · 05xx xxx xx xx" },
            },
            {
              label: { tr: "Kapsam", en: "Scope" },
              value: {
                tr: "Mutfak ve salon düzenlemesi",
                en: "Kitchen & living room renewal",
              },
            },
            {
              label: { tr: "Tablo aşaması", en: "Sheet stage" },
              value: { tr: "Ön inceleme", en: "Initial review" },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 2 · Tablo kaydı", en: "Step 2 · Sheet entry" },
          title: {
            tr: "CT-204 koduyla proje satırı açıldı",
            en: "Project row CT-204 created",
          },
          body: {
            tr: "Mevcut başvurularda eşleşen kayıt bulunmadı; tüm form bilgileri standart sütunlara yazıldı.",
            en: "No duplicate entry was found; all structured details were written into standard columns.",
          },
          tags: [
            { tr: "CT-204", en: "CT-204" },
            { tr: "Mükerrer yok", en: "No duplicate" },
          ],
        },
      },
      {
        id: "is-step-3",
        title: {
          tr: "Ekip görev listesine atandı",
          en: "Assigned to team task list",
        },
        detail: {
          tr: "Konut yenileme kuralına göre proje mimarı Ece'ye keşif ön hazırlık görevi oluşturulur.",
          en: "Creates a discovery prep task for residential project architect Ece based on studio routing rules.",
        },
        outputLabel: { tr: "Oluşturulan görev", en: "Created task" },
        output: {
          tr: "Sorumlu: Ece (Proje mimarı) · Pano: Konut Projeleri\nGörev: CT-204 Kadıköy keşif ön incelemesi ve randevu aralığı belirleme\nEklenenler: Ayrıştırılmış form özeti ve tablo satır bağlantısı",
          en: "Assignee: Ece (Project architect) · Board: Residential Projects\nTask: Review CT-204 Kadıköy discovery scope and propose visit slots\nAttached: Parsed form summary and project sheet row link",
        },
        leadUpdate: {
          title: {
            tr: "Mert · Konut yenileme",
            en: "Mert · Residential renovation",
          },
          status: { tr: "Görev atandı", en: "Task assigned" },
          channel: {
            tr: "Kayıt kodu: CT-204 · Sorumlu: Ece",
            en: "Record ID: CT-204 · Assignee: Ece",
          },
          fields: [
            {
              label: { tr: "Kayıt kodu", en: "Record ID" },
              value: { tr: "CT-204", en: "CT-204" },
            },
            {
              label: { tr: "Sorumlu mimar", en: "Assigned architect" },
              value: { tr: "Ece", en: "Ece" },
            },
            {
              label: { tr: "Başvuran", en: "Applicant" },
              value: { tr: "Mert · 05xx xxx xx xx", en: "Mert · 05xx xxx xx xx" },
            },
            {
              label: { tr: "Görev durumu", en: "Task status" },
              value: {
                tr: "Keşif ön incelemesi açık",
                en: "Discovery prep open",
              },
            },
          ],
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 3 · Görev atama", en: "Step 3 · Task routing" },
          title: {
            tr: "Ece için keşif hazırlık kartı açıldı",
            en: "Discovery prep card opened for Ece",
          },
          body: {
            tr: "Konut yenileme filtresiyle doğru mimar seçildi; görev kartına tablo kaydı ve kapsam özeti bağlandı.",
            en: "Matched to the residential lead automatically with the sheet link and scope summary attached.",
          },
          tags: [
            { tr: "Sorumlu: Ece", en: "Assignee: Ece" },
            { tr: "Konut Projeleri", en: "Residential board" },
          ],
        },
      },
      {
        id: "is-step-4",
        title: {
          tr: "Ön bilgilendirme e-posta taslağı hazırlandı",
          en: "Client intro e-mail draft prepared",
        },
        detail: {
          tr: "Mert'e talebin ulaştığını bildiren ve ilk görüşme öncesi yararlı belgeleri soran nazik bir e-posta taslağı yazılır.",
          en: "Drafts a polite confirmation e-mail to Mert asking for helpful prep materials ahead of the first visit.",
        },
        outputLabel: { tr: "E-posta taslağı", en: "E-mail draft" },
        output: {
          tr: "Konu: Çizgi & Taş — Kadıköy konut yenileme keşif talebiniz (CT-204)\nMetin: Merhaba Mert, mutfak ve salon yenileme talebiniz bize ulaştı. Proje mimarımız Ece dosyanızı inceliyor; varsa mevcut kat planını veya mekanın birkaç fotoğrafını bu e-postaya yanıt olarak iletebilirsiniz. Uygun keşif günü için kısa sürede dönüş yapacağız.",
          en: "Subject: Çizgi & Taş — Your Kadıköy renovation inquiry (CT-204)\nBody: Hi Mert, we have received your kitchen and living room renovation inquiry. Our project architect Ece is reviewing your notes; if you have an existing floor plan or a few photos of the space, you can reply with them here. We will follow up shortly with available visit dates.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 4 · E-posta taslağı", en: "Step 4 · E-mail draft" },
          title: {
            tr: "Müşteri e-posta taslağı onaya hazır",
            en: "Client e-mail draft ready for review",
          },
          body: {
            tr: "Kayıt kodu, proje kapsamı ve sorumlu mimar adı metne otomatik yerleştirildi; gönderim öncesi düzenlenebilir.",
            en: "Record ID, scope, and architect name were filled in automatically; ready to edit or approve.",
          },
          tags: [
            { tr: "Taslak hazır", en: "Draft ready" },
            { tr: "Gönderim onaylı", en: "Approval before send" },
          ],
        },
      },
      {
        id: "is-step-5",
        title: {
          tr: "Ofis özeti paylaşıldı ve akış tamamlandı",
          en: "Studio summary shared and workflow completed",
        },
        detail: {
          tr: "Koordinatör Kaan'a tablo kaydı, açık görev ve hazır e-posta taslağını içeren tek satırlık ofis bildirimi iletilir.",
          en: "Sends coordinator Kaan a concise studio digest with the sheet row, open task, and ready e-mail draft.",
        },
        outputLabel: { tr: "Ofis bildirimi", en: "Studio digest" },
        output: {
          tr: "Alıcı: Kaan (Ofis koordinatörü)\nÖzet: CT-204 oluşturuldu · Ece'ye görev atandı · Mert için ön bilgilendirme e-posta taslağı onay bekliyor.",
          en: "Recipient: Kaan (Studio coordinator)\nDigest: CT-204 logged · Task assigned to Ece · Intro e-mail draft for Mert awaiting approval.",
        },
        leadUpdate: {
          title: {
            tr: "Mert · Konut yenileme",
            en: "Mert · Residential renovation",
          },
          status: { tr: "Keşif sürecine hazır", en: "Ready for discovery" },
          channel: {
            tr: "Kayıt kodu: CT-204 · Sorumlu: Ece",
            en: "Record ID: CT-204 · Assignee: Ece",
          },
          fields: [
            {
              label: { tr: "Kayıt kodu", en: "Record ID" },
              value: { tr: "CT-204", en: "CT-204" },
            },
            {
              label: { tr: "Başvuran", en: "Applicant" },
              value: { tr: "Mert · 05xx xxx xx xx", en: "Mert · 05xx xxx xx xx" },
            },
            {
              label: { tr: "Sorumlu mimar", en: "Assigned architect" },
              value: { tr: "Ece (Konut Projeleri)", en: "Ece (Residential)" },
            },
            {
              label: { tr: "E-posta taslağı", en: "E-mail draft" },
              value: {
                tr: "Hazır · Kaan onayında",
                en: "Ready · Pending Kaan's approval",
              },
            },
          ],
          note: {
            tr: "Tüm aktarımlar tek akışta tamamlandı; e-posta yalnızca ekip onayından sonra gönderilir.",
            en: "All handoffs completed in one flow; the e-mail goes out only after team sign-off.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Akış tamamlandı", en: "Workflow complete" },
          title: {
            tr: "Formdan göreve ve e-postaya tüm adımlar hazır",
            en: "Form, sheet, task, and e-mail draft all linked",
          },
          body: {
            tr: "Mert'in keşif talebi CT-204 koduyla kaydedildi, Ece'nin görev listesine düştü ve ön bilgilendirme taslağı oluşturuldu.",
            en: "Mert's inquiry is logged as CT-204, assigned to Ece, and paired with a reviewable intro e-mail draft.",
          },
          tags: [
            { tr: "CT-204", en: "CT-204" },
            { tr: "Görev: Ece", en: "Task: Ece" },
            { tr: "E-posta taslağı", en: "E-mail draft" },
          ],
          nextAction: {
            tr: "Sonraki adım: Kaan e-posta taslağını onayladığında Mert'e iletilir ve Ece keşif randevusunu planlar.",
            en: "Next step: Once Kaan approves the draft, it is sent to Mert and Ece schedules the site visit.",
          },
        },
      },
    ],
  },
};
