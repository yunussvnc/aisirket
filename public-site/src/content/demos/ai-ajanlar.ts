import type { ServiceDemoScenario } from "./types";

export const aiAjanlarDemo: ServiceDemoScenario = {
  slug: "ai-ajanlar",
  serviceKey: "agents",
  pattern: "steps",
  brandName: "Çizgi & Taş",
  brandSector: { tr: "Mimarlık ofisi", en: "Architecture studio" },
  title: {
    tr: "İşletmeye Özel AI Ajanları",
    en: "Custom Business AI Agents",
  },
  shortDescription: {
    tr: "Ofisinizin yazılı kurallarına bağlı kalarak yeni proje talebini okuyan, kapsam taslağı kuran ve mimar onayına hazır teklif dosyası çıkaran tek görevli ajan simülasyonu.",
    en: "A single-purpose agent simulation that reads a new project brief, structures the scope draft, and prepares a proposal ready for architect sign-off under your studio rules.",
  },
  benefits: [
    {
      tr: "Ofis kurallarınız dışında bütçe veya teslim taahhüdü yazmaz; her adımda sınırlarını korur.",
      en: "Never writes fee figures or delivery promises outside your studio rules.",
    },
    {
      tr: "Keşif notlarından standart kapsam, teslim aşamaları ve eksik soru listesini dakikalar içinde derler.",
      en: "Compiles standard scope, delivery phases, and open discovery questions in minutes.",
    },
    {
      tr: "Taslağı müşteriye doğrudan göndermez; sorumlu mimarın onayına hazır paket olarak bırakır.",
      en: "Never sends drafts directly to clients; queues them for the lead architect's review.",
    },
    {
      tr: "Farklı ekip üyelerinde teklif dili ve kapsam başlıkları tutarlı kalır.",
      en: "Keeps proposal tone and scope sections consistent across the studio team.",
    },
  ],
  initialLead: {
    title: {
      tr: "Yeni Proje Talebi · Ece",
      en: "New Project Brief · Ece",
    },
    status: { tr: "Ajan bekliyor", en: "Awaiting agent" },
    channel: { tr: "Web formu · Çizgi & Taş", en: "Web inquiry · Çizgi & Taş" },
    fields: [
      {
        label: { tr: "Müşteri", en: "Client" },
        value: { tr: "Ece", en: "Ece" },
      },
      {
        label: { tr: "İletişim", en: "Contact" },
        value: { tr: "05xx xxx xx xx", en: "05xx xxx xx xx" },
      },
      {
        label: { tr: "Proje türü", en: "Project type" },
        value: { tr: "Konut iç mekân yenileme", en: "Residential interior renovation" },
      },
      {
        label: { tr: "Alan ve konum", en: "Area & location" },
        value: { tr: "145 m², Kadıköy", en: "145 sqm, Kadıköy" },
      },
    ],
    note: {
      tr: "Keşif öncesi kısa talep notu alındı; teklif taslağı henüz oluşturulmadı.",
      en: "Initial brief received before site visit; proposal draft has not been generated yet.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Ajan Durumu", en: "Agent Status" },
    title: {
      tr: "Teklif Hazırlama Ajanı Hazır",
      en: "Proposal Drafting Agent Ready",
    },
    body: {
      tr: "Ajanı çalıştırdığınızda ofis kurallarını uygular, kapsam taslağını kurar ve mimar onayına hazır özeti burada günceller.",
      en: "Run the agent to apply studio rules, build the scope draft, and update the architect-ready summary here.",
    },
    tags: [
      { tr: "Tek görev", en: "Single purpose" },
      { tr: "Kural denetimli", en: "Rule-checked" },
      { tr: "Onay kapılı", en: "Approval-gated" },
    ],
    nextAction: {
      tr: "Başlatmak için 'Teklif ajanını çalıştır' düğmesine tıklayın.",
      en: "Click 'Run proposal agent' to start.",
    },
  },
  steps: {
    runLabel: { tr: "Teklif ajanını çalıştır", en: "Run proposal agent" },
    resetLabel: { tr: "Akışı sıfırla", en: "Reset run" },
    contextTitle: {
      tr: "Ofis Kuralları · Teklif Hazırlama Ajanı",
      en: "Studio Rules · Proposal Drafting Agent",
    },
    contextItems: [
      {
        tr: "Taslakta hiçbir ücret tutarı veya bütçe tahmini yazılmaz; bedel kalemleri yalnızca mimar görüşmesinde eklenir.",
        en: "No fee figures or budget estimates are written in drafts; fee items are added only during architect review.",
      },
      {
        tr: "Her taslak keşif kapsamı, tasarım aşamaları ve teslim çıktıları başlıklarıyla kurulur.",
        en: "Every draft includes site discovery scope, design phases, and deliverable milestones.",
      },
      {
        tr: "Eksik teknik bilgiler varsayımla doldurulmaz; keşifte sorulacak net maddeler halinde ayrılır.",
        en: "Missing technical details are never assumed; they are listed as clear discovery questions.",
      },
      {
        tr: "Onay kapısı zorunludur: taslak müşteriye gönderilmez, sorumlu mimarın inceleme kuyruğuna düşer.",
        en: "Approval gate is mandatory: drafts are never sent directly and always route to the lead architect.",
      },
    ],
    steps: [
      {
        id: "aj-step-1",
        title: {
          tr: "Proje talebini ve kısıtları oku",
          en: "Parse project brief and constraints",
        },
        detail: {
          tr: "Ece'nin gönderdiği kısa yenileme notundan alan, mekân listesi ve beklenen keşif zamanını ayrıştırır.",
          en: "Extracts floor area, room list, and preferred discovery timing from Ece's renovation inquiry.",
        },
        outputLabel: { tr: "Ayrıştırılan talep", en: "Parsed brief" },
        output: {
          tr: "Konut tipi: 3+1 daire (145 m², Kadıköy)\nKapsam talebi: Mutfak, salon ve iki banyo yenilemesi\nHedef başlangıç: Önümüzdeki ay içi yerinde keşif",
          en: "Property: 3-bedroom apartment (145 sqm, Kadıköy)\nRequested scope: Kitchen, living area, and two bathrooms\nTarget start: On-site discovery next month",
        },
        leadUpdate: {
          title: {
            tr: "Proje Talebi · Ece",
            en: "Project Brief · Ece",
          },
          status: { tr: "Kapsam çıkarılıyor", en: "Extracting scope" },
          channel: { tr: "Web formu · Çizgi & Taş", en: "Web inquiry · Çizgi & Taş" },
          fields: [
            {
              label: { tr: "Müşteri", en: "Client" },
              value: { tr: "Ece", en: "Ece" },
            },
            {
              label: { tr: "Alan", en: "Area" },
              value: { tr: "145 m², Kadıköy", en: "145 sqm, Kadıköy" },
            },
            {
              label: { tr: "Mekânlar", en: "Spaces" },
              value: { tr: "Mutfak, salon, 2 banyo", en: "Kitchen, living room, 2 baths" },
            },
            {
              label: { tr: "Hedef keşif", en: "Target discovery" },
              value: { tr: "Gelecek ay", en: "Next month" },
            },
          ],
          note: {
            tr: "Talep metni yapılandırıldı; ofis şablonuna göre aşamalar kuruluyor.",
            en: "Inquiry structured; building phases from the studio template.",
          },
        },
      },
      {
        id: "aj-step-2",
        title: {
          tr: "Keşif kapsamı ve teslim aşamalarını kur",
          en: "Draft discovery scope and delivery phases",
        },
        detail: {
          tr: "Çizgi & Taş standart çalışma sırasına göre dört aşamalı kapsam ve teslim iskeletini oluşturur.",
          en: "Structures the four-phase scope and deliverable outline using Çizgi & Taş studio standards.",
        },
        outputLabel: { tr: "Taslak kapsam iskeleti", en: "Draft scope outline" },
        output: {
          tr: "1) Yerinde rölöve, ölçüm ve ihtiyaç analizi\n2) Konsept yerleşim planı ve malzeme panosu\n3) Uygulama çizimleri ve tesisat koordinasyonu\n4) Uygulama süresince haftalık saha kontrolü",
          en: "1) On-site survey, measurements, and brief alignment\n2) Concept layout plan and material board\n3) Technical drawings and MEP coordination\n4) Weekly site supervision visits during execution",
        },
        summaryUpdate: {
          eyebrow: { tr: "Taslak İlerliyor", en: "Draft In Progress" },
          title: {
            tr: "4 Aşamalı Kapsam İskeleti Kuruldu",
            en: "4-Phase Scope Outline Built",
          },
          body: {
            tr: "Keşif, konsept, uygulama projesi ve saha kontrolü başlıkları ofis şablonuna uygun biçimde eklendi.",
            en: "Discovery, concept, technical drawings, and site supervision phases were assembled to studio format.",
          },
          tags: [
            { tr: "Keşif", en: "Discovery" },
            { tr: "Konsept", en: "Concept" },
            { tr: "Uygulama", en: "Execution" },
          ],
        },
      },
      {
        id: "aj-step-3",
        title: {
          tr: "Eksik teknik soruları listele",
          en: "List open technical questions",
        },
        detail: {
          tr: "Talep formunda yer almayan detayları tahmin etmek yerine keşif görüşmesi soru listesine ekler.",
          en: "Avoids assumptions by flagging missing details as clear questions for the discovery call.",
        },
        outputLabel: { tr: "Keşifte sorulacaklar", en: "Discovery checklist" },
        output: {
          tr: "• Islak hacim ve elektrik altyapısı tamamen yenilenecek mi?\n• Bina yönetiminde tadilat saatleri veya taşıma kısıtı var mı?\n• Mevcut zemin kaplamaları korunacak mı, sökülecek mi?",
          en: "• Will wet-area plumbing and electrical wiring be fully replaced?\n• Does building management enforce renovation hours or lift restrictions?\n• Should existing flooring be preserved or removed?",
        },
        leadUpdate: {
          title: {
            tr: "Proje Talebi · Ece",
            en: "Project Brief · Ece",
          },
          status: { tr: "Eksik sorular eklendi", en: "Questions listed" },
          channel: { tr: "Web formu · Çizgi & Taş", en: "Web inquiry · Çizgi & Taş" },
          fields: [
            {
              label: { tr: "Müşteri", en: "Client" },
              value: { tr: "Ece", en: "Ece" },
            },
            {
              label: { tr: "Mekânlar", en: "Spaces" },
              value: { tr: "Mutfak, salon, 2 banyo", en: "Kitchen, living room, 2 baths" },
            },
            {
              label: { tr: "Açık soru", en: "Open questions" },
              value: { tr: "3 teknik madde", en: "3 technical items" },
            },
            {
              label: { tr: "Ücret alanı", en: "Fee section" },
              value: { tr: "Mimar için boş bırakıldı", en: "Left blank for architect" },
            },
          ],
          note: {
            tr: "Varsayım yapılmadı; keşifte netleştirilecek 3 soru taslağa eklendi.",
            en: "No assumptions made; 3 discovery questions attached to the draft.",
          },
        },
      },
      {
        id: "aj-step-4",
        title: {
          tr: "Ofis kural denetimi yap",
          en: "Run studio rule check",
        },
        detail: {
          tr: "Üretilen taslağı ücret yasağı, teslim taahhüdü ve onay kapısı kurallarına göre kontrol eder.",
          en: "Audits the draft against fee restrictions, delivery commitments, and the mandatory approval gate.",
        },
        outputLabel: { tr: "Kural denetim raporu", en: "Rule check report" },
        output: {
          tr: "Ücret veya bütçe rakamı: Bulunmadı (uygun)\nZorunlu kapsam ve aşama başlıkları: Tamamı mevcut\nMüşteriye gönderim: Kilitli — mimar onayı bekliyor",
          en: "Fee or budget figures: None found (compliant)\nRequired scope and phase sections: All present\nClient delivery: Locked — awaiting architect sign-off",
        },
      },
      {
        id: "aj-step-5",
        title: {
          tr: "Taslağı mimar onay kuyruğuna bırak",
          en: "Queue draft for architect sign-off",
        },
        detail: {
          tr: "Kapsam taslağını ve keşif soru listesini tek pakette sorumlu mimar Kerem'in incelemesine iletir.",
          en: "Packages the scope draft and discovery checklist for lead architect Kerem to review and approve.",
        },
        outputLabel: { tr: "Onay paketi hazır", en: "Approval package ready" },
        output: {
          tr: "Taslak #CT-248 oluşturuldu ve sorumlu mimar Kerem'in onay kuyruğuna atandı. İnceleme tamamlandığında Ece ile keşif görüşmesi planlanacak.",
          en: "Draft #CT-248 created and assigned to lead architect Kerem's review queue. Once approved, the discovery call with Ece will be scheduled.",
        },
        leadUpdate: {
          title: {
            tr: "Teklif Taslağı #CT-248 · Ece",
            en: "Proposal Draft #CT-248 · Ece",
          },
          status: { tr: "Mimar onayında", en: "Pending architect sign-off" },
          channel: { tr: "Teklif Ajanı · Onay Kapısı", en: "Proposal Agent · Approval Gate" },
          fields: [
            {
              label: { tr: "Müşteri", en: "Client" },
              value: { tr: "Ece (05xx xxx xx xx)", en: "Ece (05xx xxx xx xx)" },
            },
            {
              label: { tr: "Kapsam", en: "Scope" },
              value: { tr: "145 m² konut yenileme · 4 aşama", en: "145 sqm renovation · 4 phases" },
            },
            {
              label: { tr: "Keşif soruları", en: "Discovery questions" },
              value: { tr: "3 madde eklendi", en: "3 items attached" },
            },
            {
              label: { tr: "Sorumlu mimar", en: "Lead architect" },
              value: { tr: "Kerem", en: "Kerem" },
            },
          ],
          note: {
            tr: "Taslakta ücret rakamı yer almıyor; mimar Kerem onayladıktan sonra Ece'ye keşif takvimi iletilecek.",
            en: "No fee figures included; once Kerem signs off, discovery slots will be shared with Ece.",
          },
        },
        summaryUpdate: {
          eyebrow: { tr: "Onaya Hazır Taslak", en: "Ready For Sign-Off" },
          title: {
            tr: "Teklif Taslağı #CT-248 — Mimar Onayı Bekliyor",
            en: "Proposal Draft #CT-248 — Awaiting Architect Sign-Off",
          },
          body: {
            tr: "Ece'nin Kadıköy konut yenileme talebi için 4 aşamalı kapsam taslağı ve 3 keşif sorusu hazırlandı. Tüm ofis kuralları doğrulandı; ücret bölümü mimar incelemesi için boş bırakıldı.",
            en: "A 4-phase scope draft and 3 discovery questions are ready for Ece's Kadıköy renovation brief. All studio rules passed, with fee fields intentionally left for the architect.",
          },
          tags: [
            { tr: "Kural denetimi geçti", en: "Rule check passed" },
            { tr: "Ücret rakamı yok", en: "No fee figures" },
            { tr: "Onay kapısı aktif", en: "Approval gate active" },
          ],
          nextAction: {
            tr: "Sorumlu mimar Kerem taslağı onayladığında Ece'ye keşif randevusu önerilecek.",
            en: "Once lead architect Kerem approves, discovery slots will be proposed to Ece.",
          },
        },
      },
    ],
  },
};
