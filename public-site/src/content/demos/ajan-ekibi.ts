import type { ServiceDemoScenario } from "./types";

export const ajanEkibiDemo: ServiceDemoScenario = {
  slug: "ajan-ekibi",
  serviceKey: "team",
  pattern: "steps",
  brandName: "Çınar Seramik",
  brandSector: { tr: "El yapımı seramik stüdyosu", en: "Handmade ceramics studio" },
  title: {
    tr: "AI Ajan Takımı",
    en: "AI Agent Crew",
  },
  shortDescription: {
    tr: "Bir koordinatör ajanın patronun hedefini alıp satış, içerik ve araştırma ajanlarına dağıttığı, dış dünyaya çıkan her adımda patron onayı beklediği çok ajanlı bir ekip simülasyonu. Marka kurgusaldır.",
    en: "A multi-agent team simulation where a coordinator agent takes the owner's goal, distributes it to sales, content and research agents, and waits for owner approval on every step that reaches the outside world. The brand is fictional.",
  },
  benefits: [
    {
      tr: "Tek bir hedefi roller arasında bölüştürür; her ajanın ne yaptığı ve hangi sırayla çalıştığı görünür kalır.",
      en: "Splits one goal across roles, keeping visible what each agent does and in which order.",
    },
    {
      tr: "Ajanlar birbirinin çıktısını kullanır ama dışarıya çıkan hiçbir mesaj onay olmadan gönderilmez.",
      en: "Agents build on each other's output, yet no message reaching the outside is sent without approval.",
    },
    {
      tr: "Patron, koordinatörün özetinden tek bakışta neyin hazır, neyin onay beklediğini görür.",
      en: "The owner sees at a glance from the coordinator's summary what is ready and what awaits approval.",
    },
  ],
  initialLead: {
    title: {
      tr: "Hedef · Yeni Koleksiyon Lansmanı",
      en: "Goal · New Collection Launch",
    },
    status: { tr: "Koordinatör bekliyor", en: "Coordinator waiting" },
    channel: { tr: "Patron hedefi (kurgusal)", en: "Owner goal (fictional)" },
    fields: [
      {
        label: { tr: "Patron hedefi", en: "Owner goal" },
        value: {
          tr: "Yeni çay seti koleksiyonunu mevcut müşterilere duyurmak",
          en: "Announce the new tea set collection to existing customers",
        },
      },
      {
        label: { tr: "Ekip", en: "Team" },
        value: { tr: "Koordinatör, satış, içerik, araştırma ajanı", en: "Coordinator, sales, content, research agent" },
      },
      {
        label: { tr: "Kural", en: "Rule" },
        value: { tr: "Dışarıya çıkan her şey patron onaylı", en: "Everything going outside needs owner approval" },
      },
    ],
    note: {
      tr: "Bu bir simülasyondur: marka, hedef ve çıktılar kurgusaldır; ajanlar gerçek bir mesaj göndermez.",
      en: "This is a simulation: the brand, goal and outputs are fictional; the agents send no real message.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Ekip durumu", en: "Team status" },
    title: {
      tr: "Ajan ekibi hazır (simülasyon)",
      en: "Agent team ready (simulation)",
    },
    body: {
      tr: "Ekibi çalıştırdığınızda koordinatör hedefi parçalara böler, uzman ajanlara dağıtır ve onay gerektiren adımları patron kapısında durdurur.",
      en: "When you run the team, the coordinator breaks the goal into parts, hands them to specialist agents and stops approval-needing steps at the owner's gate.",
    },
    tags: [
      { tr: "Çok ajanlı", en: "Multi-agent" },
      { tr: "Patron onaylı", en: "Owner-approved" },
      { tr: "Simülasyon", en: "Simulation" },
    ],
    nextAction: {
      tr: "Başlatmak için 'Ekibi çalıştır' düğmesine tıklayın.",
      en: "Click 'Run the team' to begin.",
    },
  },
  steps: {
    runLabel: { tr: "Ekibi çalıştır", en: "Run the team" },
    resetLabel: { tr: "Akışı sıfırla", en: "Reset run" },
    contextTitle: {
      tr: "Ekip Kuralları · Çınar Seramik Ajanları",
      en: "Team Rules · Çınar Seramik Agents",
    },
    contextItems: [
      {
        tr: "Koordinatör hedefi alır ve görevleri böler; iş yapan ajan her zaman uzman rolüdür.",
        en: "The coordinator receives the goal and splits tasks; the agent doing the work is always a specialist role.",
      },
      {
        tr: "Satış ajanı yalnızca mevcut müşteri listesinden çalışır; yeni kişilere ulaşmaz.",
        en: "The sales agent works only from the existing customer list and does not contact new people.",
      },
      {
        tr: "İçerik ve satış metinleri taslaktır; müşteriye ya da sosyal hesaba çıkmadan önce patronun onayından geçer.",
        en: "Content and sales copy are drafts; they pass the owner's approval before reaching customers or social accounts.",
      },
      {
        tr: "Ajanlar fiyat, kampanya veya teslim sözü yazmaz; bu konular patronun kararıdır.",
        en: "Agents write no price, promotion or delivery promise; those stay the owner's decision.",
      },
    ],
    steps: [
      {
        id: "ekip-step-1",
        title: {
          tr: "Koordinatör hedefi alır ve planlar",
          en: "Coordinator takes the goal and plans",
        },
        detail: {
          tr: "Patronun tek cümlelik hedefini okur, hangi uzman ajanların gerektiğini belirler ve sıralı bir plan kurar.",
          en: "Reads the owner's one-sentence goal, decides which specialist agents are needed and builds an ordered plan.",
        },
        outputLabel: { tr: "Koordinatör planı", en: "Coordinator plan" },
        output: {
          tr: "Hedef üç göreve bölündü: (1) Araştırma ajanı: koleksiyonun öne çıkan özelliklerini stüdyonun kendi notlarından derler. (2) İçerik ajanı: duyuru metni ve görsel fikri taslağı. (3) Satış ajanı: mevcut müşteriler için kısa mesaj taslağı. Sıra: araştırma, içerik, satış. Dışarıya çıkan her çıktı patron kapısından geçer.",
          en: "The goal was split into three tasks: (1) Research agent: compiles the collection's highlights from the studio's own notes. (2) Content agent: announcement copy and visual idea draft. (3) Sales agent: short message draft for existing customers. Order: research, content, sales. Every outward output passes the owner's gate.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 1 · Plan", en: "Step 1 · Plan" },
          title: {
            tr: "Üç göreve bölündü",
            en: "Split into three tasks",
          },
          body: {
            tr: "Koordinatör araştırma, içerik ve satış ajanlarını sıraya koydu. Henüz hiçbir çıktı dışarıya gitmedi.",
            en: "The coordinator lined up the research, content and sales agents. Nothing has gone outside yet.",
          },
          tags: [
            { tr: "Koordinatör", en: "Coordinator" },
            { tr: "3 görev", en: "3 tasks" },
          ],
        },
        leadUpdate: {
          title: {
            tr: "Hedef · Yeni Koleksiyon Lansmanı",
            en: "Goal · New Collection Launch",
          },
          status: { tr: "Plan hazır", en: "Plan ready" },
          channel: { tr: "Patron hedefi (kurgusal)", en: "Owner goal (fictional)" },
          fields: [
            {
              label: { tr: "Araştırma ajanı", en: "Research agent" },
              value: { tr: "Sırada · 1. görev", en: "Queued · task 1" },
            },
            {
              label: { tr: "İçerik ajanı", en: "Content agent" },
              value: { tr: "Sırada · 2. görev", en: "Queued · task 2" },
            },
            {
              label: { tr: "Satış ajanı", en: "Sales agent" },
              value: { tr: "Sırada · 3. görev", en: "Queued · task 3" },
            },
          ],
          note: {
            tr: "Görev sırası koordinatör tarafından kuruldu; patron planı değiştirebilir.",
            en: "Task order was set by the coordinator; the owner can change the plan.",
          },
        },
      },
      {
        id: "ekip-step-2",
        title: {
          tr: "Araştırma ajanı özellikleri derler",
          en: "Research agent compiles highlights",
        },
        detail: {
          tr: "Stüdyonun kendi ürün notlarından koleksiyonun malzeme, el işi ve kullanım özelliklerini kaynak etiketiyle derler.",
          en: "Compiles the collection's material, craft and use details from the studio's own product notes with source labels.",
        },
        outputLabel: { tr: "Araştırma notu", en: "Research note" },
        output: {
          tr: "Öne çıkanlar: elde şekillendirme, el boyası bezeme, çay seti içinde demlik ve altı fincan. Kaynak: stüdyonun ürün notları. Notlarda olmayan bir bilgi (örneğin kullanıcı yorumu ya da ödül) eklenmedi.",
          en: "Highlights: hand-shaped, hand-painted decoration, a teapot and six cups in the set. Source: the studio's product notes. Nothing absent from the notes (such as customer reviews or awards) was added.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 2 · Araştırma", en: "Step 2 · Research" },
          title: {
            tr: "Kaynaklı özellik listesi hazır",
            en: "Sourced highlight list ready",
          },
          body: {
            tr: "İçerik ve satış ajanları bu nottan çalışır. Notta olmayan hiçbir iddia kullanılmaz.",
            en: "The content and sales agents work from this note. No claim absent from the note is used.",
          },
          tags: [
            { tr: "Kaynak: ürün notları", en: "Source: product notes" },
            { tr: "Araştırma ajanı", en: "Research agent" },
          ],
        },
      },
      {
        id: "ekip-step-3",
        title: {
          tr: "İçerik ajanı duyuru taslağı yazar",
          en: "Content agent drafts the announcement",
        },
        detail: {
          tr: "Araştırma notundan duyuru metnini ve bir görsel çekim fikrini taslak olarak yazar; stüdyonun sıcak, sade dilini kullanır.",
          en: "Writes the announcement copy and one visual shoot idea as drafts from the research note, in the studio's warm, plain voice.",
        },
        outputLabel: { tr: "İçerik taslağı", en: "Content draft" },
        output: {
          tr: "Taslak metin: 'Yeni çay seti koleksiyonumuz atölyede elde şekillendirildi. Demlik ve altı fincan, el boyası desenlerle bir arada.' Görsel fikri: sade bir masada, doğal ışıkta tüm set. Durum: taslak, patron onayı bekliyor.",
          en: "Draft copy: 'Our new tea set collection was shaped by hand in the studio. The teapot and six cups come together with hand-painted patterns.' Visual idea: the full set on a plain table in natural light. State: draft, awaiting owner approval.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 3 · İçerik", en: "Step 3 · Content" },
          title: {
            tr: "Duyuru taslağı onay bekliyor",
            en: "Announcement draft awaiting approval",
          },
          body: {
            tr: "Metin yalnızca araştırma notundaki bilgileri içerir. Hiçbir sosyal hesaba paylaşılmadı.",
            en: "The copy contains only information from the research note. Nothing was posted to any social account.",
          },
          tags: [
            { tr: "İçerik ajanı", en: "Content agent" },
            { tr: "Taslak", en: "Draft" },
          ],
        },
      },
      {
        id: "ekip-step-4",
        title: {
          tr: "Satış ajanı müşteri mesajını hazırlar",
          en: "Sales agent prepares the customer message",
        },
        detail: {
          tr: "Mevcut müşteri listesinden segment seçer, her segment için kısa ve kişiselleştirilmiş bir mesaj taslağı hazırlar. Gönderim yapmaz.",
          en: "Picks a segment from the existing customer list and prepares a short personalised message draft per segment. It sends nothing.",
        },
        outputLabel: { tr: "Satış taslağı", en: "Sales draft" },
        output: {
          tr: "Segment: daha önce çay seti ya da fincan alan müşteriler. Taslak: 'Merhaba, geçen sefer aldığınız fincanlarla uyumlu yeni bir koleksiyonumuz var; görmek ister misiniz?' Fiyat, kampanya veya teslim sözü yazılmadı. Durum: gönderilmedi, patron onayı bekliyor.",
          en: "Segment: customers who previously bought a tea set or cups. Draft: 'Hello, we have a new collection that pairs with the cups you bought last time; would you like to see it?' No price, promotion or delivery promise was written. State: not sent, awaiting owner approval.",
        },
        leadUpdate: {
          title: {
            tr: "Hedef · Yeni Koleksiyon Lansmanı",
            en: "Goal · New Collection Launch",
          },
          status: { tr: "Taslaklar hazır · onay bekliyor", en: "Drafts ready · awaiting approval" },
          channel: { tr: "Patron hedefi (kurgusal)", en: "Owner goal (fictional)" },
          fields: [
            {
              label: { tr: "Araştırma notu", en: "Research note" },
              value: { tr: "Tamamlandı", en: "Done" },
            },
            {
              label: { tr: "İçerik taslağı", en: "Content draft" },
              value: { tr: "Onay bekliyor", en: "Awaiting approval" },
            },
            {
              label: { tr: "Satış taslağı", en: "Sales draft" },
              value: { tr: "Onay bekliyor · gönderilmedi", en: "Awaiting approval · not sent" },
            },
          ],
          note: {
            tr: "İki taslak da patron kapısında; dışarıya hiçbir şey gönderilmedi.",
            en: "Both drafts sit at the owner's gate; nothing has been sent outside.",
          },
        },
      },
      {
        id: "ekip-step-5",
        title: {
          tr: "Patron onay kapısı",
          en: "Owner approval gate",
        },
        detail: {
          tr: "Koordinatör iki taslağı kısa bir özetle patrona sunar ve patron karar verene kadar akışı durdurur.",
          en: "The coordinator presents both drafts to the owner with a short summary and holds the flow until the owner decides.",
        },
        outputLabel: { tr: "Onay isteği", en: "Approval request" },
        output: {
          tr: "Patrona sunuldu: (a) duyuru metni, (b) müşteri mesajı. Seçenekler: onayla, düzelt, reddet. Patron onaylamadıkça ajanlar bu iki taslağı hiçbir kanaldan göndermez ve ek müşteriye ulaşmaz.",
          en: "Presented to the owner: (a) announcement copy, (b) customer message. Options: approve, edit, reject. Unless the owner approves, the agents send neither draft through any channel and contact no additional customers.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Sonuç", en: "Result" },
          title: {
            tr: "Patron onayı bekleniyor",
            en: "Waiting for owner approval",
          },
          body: {
            tr: "Üç ajan işini bitirdi; iki taslak onay kapısında durdu. Simülasyon sona erdi, gerçek hiçbir mesaj gönderilmedi.",
            en: "Three agents finished their work; two drafts stopped at the approval gate. The simulation has ended and no real message was sent.",
          },
          tags: [
            { tr: "Onay kapısı", en: "Approval gate" },
            { tr: "Gönderim yok", en: "Nothing sent" },
            { tr: "Kurgusal marka", en: "Fictional brand" },
          ],
          nextAction: {
            tr: "Sonraki adım: Patron taslakları onaylar ya da düzeltme ister.",
            en: "Next step: The owner approves the drafts or asks for edits.",
          },
        },
      },
    ],
  },
};
