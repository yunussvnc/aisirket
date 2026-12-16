import type { ServiceDemoScenario } from "./types";

export const markaDanismaniDemo: ServiceDemoScenario = {
  slug: "marka-danismani",
  serviceKey: "brand",
  pattern: "steps",
  brandName: "Kıvrım Çikolata",
  brandSector: { tr: "Butik çikolata atölyesi", en: "Boutique chocolate workshop" },
  title: {
    tr: "Marka Danışmanı Ajanı",
    en: "Brand Advisor Agent",
  },
  shortDescription: {
    tr: "Bir işletmenin konumlandırma notunu okuyan, kendi verdiğiniz rakip notlarıyla karşılaştıran ve kaynağı belli bir marka dili önerisi çıkaran adım adım simülasyon. Kurgusal bir marka ile gösterilir.",
    en: "A step-by-step simulation that reads a business positioning brief, compares it with competitor notes you supply, and drafts a brand voice proposal where every claim names its source. Shown with a fictional brand.",
  },
  benefits: [
    {
      tr: "Dağınık marka notlarını tek bir konumlandırma özetinde toplar; ne söylediğinizi ve ne söylemediğinizi görünür kılar.",
      en: "Gathers scattered brand notes into a single positioning summary that shows what you say and what you leave unsaid.",
    },
    {
      tr: "Rakip karşılaştırmasını yalnızca sizin verdiğiniz notlara dayandırır; her çıkarımın yanında kaynağı yazar.",
      en: "Bases the competitor comparison only on notes you provide and writes the source next to every inference.",
    },
    {
      tr: "Ton, kelime listesi ve kaçınılacak ifadelerden oluşan marka dili önerisini sahibinin onayına hazır bırakır.",
      en: "Leaves a brand voice proposal of tone, word list and phrases to avoid, ready for the owner's approval.",
    },
  ],
  initialLead: {
    title: {
      tr: "Marka Çalışması · Kıvrım Çikolata",
      en: "Brand Study · Kıvrım Çikolata",
    },
    status: { tr: "Ajan bekliyor", en: "Awaiting agent" },
    channel: { tr: "Marka brifi (kurgusal)", en: "Brand brief (fictional)" },
    fields: [
      {
        label: { tr: "İşletme", en: "Business" },
        value: { tr: "Kıvrım Çikolata · tek atölye, tek mağaza", en: "Kıvrım Çikolata · one workshop, one shop" },
      },
      {
        label: { tr: "Hedef kitle notu", en: "Audience note" },
        value: { tr: "Hediye alanlar ve yerel tatlı meraklıları", en: "Gift buyers and local dessert fans" },
      },
      {
        label: { tr: "Sahibin ana isteği", en: "Owner's main ask" },
        value: { tr: "Daha tutarlı ve sıcak bir marka dili", en: "A more consistent, warmer brand voice" },
      },
      {
        label: { tr: "Girdi kaynağı", en: "Input source" },
        value: { tr: "Marka brifi ve sahibin rakip notları", en: "Brand brief and owner's competitor notes" },
      },
    ],
    note: {
      tr: "Bu bir simülasyondur: marka, notlar ve çıktılar kurgusaldır, gerçek bir işletmeyi temsil etmez.",
      en: "This is a simulation: the brand, notes and outputs are fictional and do not represent a real business.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Ajan durumu", en: "Agent status" },
    title: {
      tr: "Marka danışmanı hazır (simülasyon)",
      en: "Brand advisor ready (simulation)",
    },
    body: {
      tr: "Çalıştırdığınızda ajan önce konumlandırmayı özetler, ardından rakip notlarıyla karşılaştırır ve marka dili önerisini burada günceller.",
      en: "When you run it, the agent first summarizes positioning, then compares it with competitor notes and updates the brand voice proposal here.",
    },
    tags: [
      { tr: "Kaynaklı çıkarım", en: "Sourced inference" },
      { tr: "Simülasyon", en: "Simulation" },
      { tr: "Sahip onaylı", en: "Owner-approved" },
    ],
    nextAction: {
      tr: "Başlatmak için 'Marka çalışmasını başlat' düğmesine tıklayın.",
      en: "Click 'Start brand study' to begin.",
    },
  },
  steps: {
    runLabel: { tr: "Marka çalışmasını başlat", en: "Start brand study" },
    resetLabel: { tr: "Akışı sıfırla", en: "Reset run" },
    contextTitle: {
      tr: "Çalışma Kuralları · Marka Danışmanı",
      en: "Working Rules · Brand Advisor",
    },
    contextItems: [
      {
        tr: "Her çıkarımın yanında kaynağı yazılır: marka brifi, sahibin rakip notu ya da ajanın yorumu olarak ayrılır.",
        en: "Every inference carries its source: brand brief, owner's competitor note, or the agent's own interpretation.",
      },
      {
        tr: "Pazar payı, müşteri sayısı veya büyüme gibi doğrulanamayan rakamlar yazılmaz.",
        en: "Unverifiable figures such as market share, customer counts or growth are never written.",
      },
      {
        tr: "Rakipler adıyla anılmaz; sahibin tarif ettiği tipler üzerinden kıyaslanır.",
        en: "Competitors are not named; the comparison uses the types the owner described.",
      },
      {
        tr: "Öneri yalnızca taslaktır; marka sahibinin onayı olmadan yayına alınmaz.",
        en: "The proposal is only a draft and is not published without the brand owner's approval.",
      },
    ],
    steps: [
      {
        id: "marka-step-1",
        title: {
          tr: "Konumlandırma notunu oku",
          en: "Read the positioning brief",
        },
        detail: {
          tr: "Brifteki hikaye, ürün çizgisi, mağaza deneyimi ve sahibin anlattığı kimliği ayrı başlıklara böler.",
          en: "Splits the brief's story, product line, shop experience and the owner's described identity into separate headings.",
        },
        outputLabel: { tr: "Konumlandırma özeti", en: "Positioning summary" },
        output: {
          tr: "Söylenenler: küçük partide, elde işlenen çikolata; hediye odaklı kutular; mahalle atölyesi sıcaklığı. Eksik kalanlar: üretimin hangi adımının elde yapıldığı ve kutuların hangi alıcıya hitap ettiği net yazılmamış. Kaynak: marka brifi.",
          en: "Stated: small-batch, hand-finished chocolate; gift-focused boxes; neighbourhood workshop warmth. Missing: which production step is handmade and which buyer the boxes target are not clearly written. Source: brand brief.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 1 · Konumlandırma", en: "Step 1 · Positioning" },
          title: {
            tr: "Kimlik özeti çıkarıldı",
            en: "Identity summary extracted",
          },
          body: {
            tr: "Üç güçlü tema ve iki açık nokta belirlendi. Eksikler tahminle doldurulmadı, sahibe sorulacak sorulara ayrıldı.",
            en: "Three strong themes and two open points were identified. Gaps were not guessed; they were set aside as questions for the owner.",
          },
          tags: [
            { tr: "Kaynak: brif", en: "Source: brief" },
            { tr: "2 açık soru", en: "2 open questions" },
          ],
        },
      },
      {
        id: "marka-step-2",
        title: {
          tr: "Mevcut dili tara",
          en: "Audit the current voice",
        },
        detail: {
          tr: "Sahibin yapıştırdığı paket metni, hesap tanıtımı ve mağaza tabelası örneklerini ton ve kelime açısından karşılaştırır.",
          en: "Compares the pack copy, profile bio and shop sign samples the owner pasted for tone and vocabulary.",
        },
        outputLabel: { tr: "Dil tutarlılığı notu", en: "Voice consistency note" },
        output: {
          tr: "Paket metni resmi ve ölçülü, hesap tanıtımı şakacı, tabela yalnızca ürün adı. Üç yüzeyde üç farklı ses var. Kaynak: sahibin yapıştırdığı üç örnek.",
          en: "Pack copy is formal and measured, the profile bio is playful, the sign is just a product name. Three surfaces carry three different voices. Source: the three samples the owner pasted.",
        },
        leadUpdate: {
          title: {
            tr: "Marka Çalışması · Kıvrım Çikolata",
            en: "Brand Study · Kıvrım Çikolata",
          },
          status: { tr: "Dil taraması tamamlandı", en: "Voice audit done" },
          channel: { tr: "Marka brifi (kurgusal)", en: "Brand brief (fictional)" },
          fields: [
            {
              label: { tr: "İncelenen yüzey", en: "Surfaces reviewed" },
              value: { tr: "Paket, hesap tanıtımı, tabela", en: "Pack, profile bio, shop sign" },
            },
            {
              label: { tr: "Bulgu", en: "Finding" },
              value: { tr: "Üç yüzeyde üç ayrı ton", en: "Three tones across three surfaces" },
            },
            {
              label: { tr: "Güven notu", en: "Confidence note" },
              value: { tr: "Yalnızca üç örneğe dayanıyor", en: "Based on three samples only" },
            },
          ],
          note: {
            tr: "Örnek sayısı az olduğu için bulgu kesin hüküm değil, sahibin teyidine açık bir gözlemdir.",
            en: "With so few samples the finding is an observation open to the owner's confirmation, not a verdict.",
          },
        },
      },
      {
        id: "marka-step-3",
        title: {
          tr: "Rakip tipleriyle karşılaştır",
          en: "Compare with competitor types",
        },
        detail: {
          tr: "Sahibin tarif ettiği üç rakip tipini (süpermarket rafı, büyük zincir mağaza, bölgesel butik) ses ve vaat açısından yan yana koyar.",
          en: "Places the three competitor types the owner described (supermarket shelf, large chain store, regional boutique) side by side on voice and promise.",
        },
        outputLabel: { tr: "Karşılaştırma tablosu (örnek çıktı)", en: "Comparison table (sample output)" },
        output: {
          tr: "Raf ürünü: fiyat ve erişim vurgusu. Zincir mağaza: tutarlı, kurumsal ton. Bölgesel butik: hikaye ve el emeği. Boşluk: el emeğini anlatırken sıcak ama sade kalan bir dil bu notlarda görünmüyor. Kaynak: sahibin rakip notları; ajan yorumu ayrıca işaretlendi.",
          en: "Shelf product: stresses price and access. Chain store: consistent, corporate tone. Regional boutique: story and craft. Gap: a warm yet plain way to talk about craft does not appear in these notes. Source: owner's competitor notes; the agent's interpretation is flagged separately.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 3 · Rakip karşılaştırması", en: "Step 3 · Competitor comparison" },
          title: {
            tr: "Konumlandırma boşluğu işaretlendi",
            en: "Positioning gap flagged",
          },
          body: {
            tr: "Karşılaştırma yalnızca verdiğiniz notlara dayanır. Boşluk bir olasılık olarak sunuldu; pazar araştırması yerine geçmez.",
            en: "The comparison rests only on notes you supplied. The gap is offered as a possibility and does not replace market research.",
          },
          tags: [
            { tr: "Rakip adı yok", en: "No competitor names" },
            { tr: "Ajan yorumu işaretli", en: "Agent view flagged" },
          ],
        },
      },
      {
        id: "marka-step-4",
        title: {
          tr: "Marka dili önerisini yaz",
          en: "Draft the brand voice proposal",
        },
        detail: {
          tr: "Ton sıfatlarını, kullanılacak ve kaçınılacak kelimeleri, üç yüzey için kısa örnek cümleleri taslak olarak hazırlar.",
          en: "Prepares tone adjectives, words to use and avoid, and short sample lines for the three surfaces as a draft.",
        },
        outputLabel: { tr: "Marka dili taslağı", en: "Brand voice draft" },
        output: {
          tr: "Ton: sıcak, sade, el emeğine saygılı. Kullan: atölye, küçük parti, elde. Kaçın: en iyi, eşsiz, mucize gibi kanıtlanamayan üstünlük sözleri. Örnek paket cümlesi: 'Atölyemizde küçük partiler halinde hazırlanır.' Bu bir öneridir, sahibin düzeltmesine açıktır.",
          en: "Tone: warm, plain, respectful of craft. Use: workshop, small batch, by hand. Avoid: best, unique, miracle and other unprovable superlatives. Sample pack line: 'Made in small batches in our workshop.' This is a proposal, open to the owner's edits.",
        },
        leadUpdate: {
          title: {
            tr: "Marka Çalışması · Kıvrım Çikolata",
            en: "Brand Study · Kıvrım Çikolata",
          },
          status: { tr: "Öneri taslağı hazır", en: "Proposal draft ready" },
          channel: { tr: "Marka brifi (kurgusal)", en: "Brand brief (fictional)" },
          fields: [
            {
              label: { tr: "Ton", en: "Tone" },
              value: { tr: "Sıcak, sade, el emeğine saygılı", en: "Warm, plain, respectful of craft" },
            },
            {
              label: { tr: "Kaçınılacak", en: "Avoid" },
              value: { tr: "Kanıtlanamayan üstünlük sözleri", en: "Unprovable superlative claims" },
            },
            {
              label: { tr: "Kapsanan yüzey", en: "Surfaces covered" },
              value: { tr: "Paket, hesap tanıtımı, tabela", en: "Pack, profile bio, shop sign" },
            },
          ],
          note: {
            tr: "Taslak yalnızca öneridir; yayına alınması sahibin kararına bağlıdır.",
            en: "The draft is only a proposal; publishing it is the owner's decision.",
          },
        },
      },
      {
        id: "marka-step-5",
        title: {
          tr: "Sahip onayına gönder",
          en: "Send to owner approval",
        },
        detail: {
          tr: "Özet, karşılaştırma ve dil taslağını kaynak etiketleriyle tek pakette sahibin inceleme kuyruğuna bırakır.",
          en: "Places the summary, comparison and voice draft with source tags in the owner's review queue as one package.",
        },
        outputLabel: { tr: "Onay paketi", en: "Approval package" },
        output: {
          tr: "Paket onay kuyruğunda. Hiçbir metin otomatik yayımlanmadı, hiçbir yere gönderilmedi. Sahibe sorulacak: hangi üretim adımı gerçekten elde yapılıyor, hediye kutuları kime hitap ediyor.",
          en: "Package is in the approval queue. Nothing was published or sent anywhere automatically. Questions for the owner: which production step is truly handmade, and who the gift boxes are for.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Sonuç", en: "Result" },
          title: {
            tr: "Marka dili önerisi onay bekliyor",
            en: "Brand voice proposal awaiting approval",
          },
          body: {
            tr: "Konumlandırma, rakip karşılaştırması ve dil taslağı kaynak etiketleriyle birlikte sahibin onayına hazır. Simülasyon sona erdi.",
            en: "Positioning, competitor comparison and voice draft are ready for the owner's approval with source tags. The simulation has ended.",
          },
          tags: [
            { tr: "Onay kapısı", en: "Approval gate" },
            { tr: "Kaynaklı", en: "Sourced" },
            { tr: "Kurgusal marka", en: "Fictional brand" },
          ],
          nextAction: {
            tr: "Sonraki adım: Sahip iki açık soruyu yanıtlar, taslak gözden geçirilir.",
            en: "Next step: The owner answers the two open questions and the draft is revised.",
          },
        },
      },
    ],
  },
};
