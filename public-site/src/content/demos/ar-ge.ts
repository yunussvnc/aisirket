import type { ServiceDemoScenario } from "./types";

export const arGeDemo: ServiceDemoScenario = {
  slug: "ar-ge",
  serviceKey: "rnd",
  pattern: "steps",
  brandName: "Yeşil Katman Ambalaj",
  brandSector: { tr: "Ambalaj üreticisi", en: "Packaging manufacturer" },
  title: {
    tr: "Ar-Ge Ajanı",
    en: "R&D Agent",
  },
  shortDescription: {
    tr: "Bir teknik soruyu netleştiren, kaynak taraması planı kuran ve belirsizlikleri açıkça işaretleyen bir fizibilite notu hazırlayan simülasyon. Tüm çıktılar örnek çıktıdır; gerçek kaynak veya ölçüm içermez.",
    en: "A simulation that sharpens a technical question, plans a source search, and prepares a feasibility note that flags uncertainty openly. All outputs are samples; they contain no real sources or measurements.",
  },
  benefits: [
    {
      tr: "Dağınık bir merakı, cevaplanabilir bir araştırma sorusuna ve kapsam sınırına dönüştürür.",
      en: "Turns a vague curiosity into an answerable research question with a clear scope boundary.",
    },
    {
      tr: "Hangi tür kaynağa bakılacağını önceden planlar; bulunmayan kaynağı varmış gibi göstermez.",
      en: "Plans in advance which kinds of sources to check and never presents a missing source as if it existed.",
    },
    {
      tr: "Fizibilite notunda bilinenleri, bilinmeyenleri ve pilot test önerisini ayrı ayrı yazar.",
      en: "Writes what is known, what is unknown and a pilot test suggestion separately in the feasibility note.",
    },
  ],
  initialLead: {
    title: {
      tr: "Ar-Ge Sorusu · Yeşil Katman Ambalaj",
      en: "R&D Question · Yeşil Katman Ambalaj",
    },
    status: { tr: "Ajan bekliyor", en: "Awaiting agent" },
    channel: { tr: "Dahili soru formu (kurgusal)", en: "Internal question form (fictional)" },
    fields: [
      {
        label: { tr: "Soru", en: "Question" },
        value: {
          tr: "Kuru gıda paketinde kâğıt bazlı bir kaplama plastik katmanın yerini tutabilir mi?",
          en: "Could a paper-based coating replace the plastic layer in a dry food pack?",
        },
      },
      {
        label: { tr: "Soran", en: "Asked by" },
        value: { tr: "Ürün geliştirme sorumlusu", en: "Product development lead" },
      },
      {
        label: { tr: "Beklenen çıktı", en: "Expected output" },
        value: { tr: "Karar için kısa fizibilite notu", en: "Short feasibility note for a decision" },
      },
    ],
    note: {
      tr: "Bu bir simülasyondur: soru ve tüm çıktılar kurgusal örnektir, bilimsel veya ticari bir bulgu değildir.",
      en: "This is a simulation: the question and all outputs are fictional samples, not a scientific or commercial finding.",
    },
  },
  initialSummary: {
    eyebrow: { tr: "Ajan durumu", en: "Agent status" },
    title: {
      tr: "Ar-Ge ajanı hazır (simülasyon)",
      en: "R&D agent ready (simulation)",
    },
    body: {
      tr: "Çalıştırdığınızda ajan soruyu netleştirir, kaynak planını kurar ve örnek bir fizibilite notunu burada günceller.",
      en: "When you run it, the agent sharpens the question, builds the source plan and updates a sample feasibility note here.",
    },
    tags: [
      { tr: "Örnek çıktı", en: "Sample output" },
      { tr: "Kaynak uydurmaz", en: "No invented sources" },
      { tr: "Belirsizlik işaretli", en: "Uncertainty flagged" },
    ],
    nextAction: {
      tr: "Başlatmak için 'Ar-Ge çalışmasını başlat' düğmesine tıklayın.",
      en: "Click 'Start R&D study' to begin.",
    },
  },
  steps: {
    runLabel: { tr: "Ar-Ge çalışmasını başlat", en: "Start R&D study" },
    resetLabel: { tr: "Akışı sıfırla", en: "Reset run" },
    contextTitle: {
      tr: "Çalışma Kuralları · Ar-Ge Ajanı",
      en: "Working Rules · R&D Agent",
    },
    contextItems: [
      {
        tr: "Bu demoda hiçbir gerçek makale, standart veya istatistik yoktur; kaynak satırları yer tutucudur ve 'örnek çıktı' diye etiketlenir.",
        en: "This demo contains no real article, standard or statistic; source lines are placeholders labelled 'sample output'.",
      },
      {
        tr: "Canlı kullanımda her bulgunun yanında doğrulanabilir bağlantı veya belge adı bulunur; bulunamayan şey 'bulunamadı' diye yazılır.",
        en: "In live use, every finding sits next to a verifiable link or document name; whatever is not found is written as 'not found'.",
      },
      {
        tr: "Ajan test yapmaz ve sonuç vaat etmez; yalnızca bilinenle bilinmeyeni ayırır.",
        en: "The agent runs no tests and promises no outcome; it only separates what is known from what is not.",
      },
      {
        tr: "Not bir karar önerisi değil, karar verecek kişi için hazırlık materyalidir.",
        en: "The note is preparation material for the decision-maker, not a decision.",
      },
    ],
    steps: [
      {
        id: "arge-step-1",
        title: {
          tr: "Soruyu netleştir",
          en: "Sharpen the question",
        },
        detail: {
          tr: "Geniş soruyu ölçülebilir parçalara ayırır: neyin yerine geçecek, hangi koşulda, hangi başarı ölçütüyle.",
          en: "Breaks the broad question into measurable parts: what it would replace, under what conditions, against which success criterion.",
        },
        outputLabel: { tr: "Netleştirilmiş soru", en: "Sharpened question" },
        output: {
          tr: "Alt sorular: (1) Kuru ürün için nem ve yağ geçirgenliği hangi düzeyde gerekli? (2) Kâğıt bazlı kaplama bu düzeyi hangi koşulda sağlayabilir? (3) Mevcut hat bu malzemeyi işleyebilir mi? Kapsam dışı: sıvı ürün ve dondurulmuş ürün.",
          en: "Sub-questions: (1) What moisture and grease barrier level does a dry product need? (2) Under what conditions can a paper-based coating meet it? (3) Can the current line process this material? Out of scope: liquid and frozen products.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 1 · Soru", en: "Step 1 · Question" },
          title: {
            tr: "Soru üç alt soruya bölündü",
            en: "Question split into three sub-questions",
          },
          body: {
            tr: "Kapsam sınırı yazıldı. Sıvı ve dondurulmuş ürünler bu çalışmanın dışında bırakıldı.",
            en: "A scope boundary was written. Liquid and frozen products were left outside this study.",
          },
          tags: [
            { tr: "3 alt soru", en: "3 sub-questions" },
            { tr: "Örnek çıktı", en: "Sample output" },
          ],
        },
      },
      {
        id: "arge-step-2",
        title: {
          tr: "Kaynak taraması planla",
          en: "Plan the source search",
        },
        detail: {
          tr: "Her alt soru için hangi kaynak türüne bakılacağını ve hangi arama ifadelerinin deneneceğini listeler.",
          en: "Lists, for each sub-question, which kinds of sources to consult and which search phrases to try.",
        },
        outputLabel: { tr: "Tarama planı (örnek çıktı)", en: "Search plan (sample output)" },
        output: {
          tr: "Soru 1: gıda temas malzemesi mevzuatı ve ambalaj standartları. Soru 2: hakemli makaleler ve tedarikçi teknik föyleri. Soru 3: makine üreticisi uyumluluk belgeleri. Arama ifadeleri: 'paper barrier coating dry food', 'kâğıt bazlı bariyer'. Not: Bu liste bir plandır; henüz hiçbir kaynak bulunmuş sayılmaz.",
          en: "Question 1: food-contact material regulations and packaging standards. Question 2: peer-reviewed articles and supplier technical sheets. Question 3: machine maker compatibility documents. Search phrases: 'paper barrier coating dry food', 'paper-based barrier'. Note: this list is a plan; no source counts as found yet.",
        },
        leadUpdate: {
          title: {
            tr: "Ar-Ge Sorusu · Yeşil Katman Ambalaj",
            en: "R&D Question · Yeşil Katman Ambalaj",
          },
          status: { tr: "Tarama planı hazır", en: "Search plan ready" },
          channel: { tr: "Dahili soru formu (kurgusal)", en: "Internal question form (fictional)" },
          fields: [
            {
              label: { tr: "Kaynak türleri", en: "Source types" },
              value: { tr: "Mevzuat, standart, makale, teknik föy", en: "Regulation, standard, article, technical sheet" },
            },
            {
              label: { tr: "Bulunan kaynak", en: "Sources found" },
              value: { tr: "Henüz yok (plan aşaması)", en: "None yet (planning stage)" },
            },
            {
              label: { tr: "Arama dili", en: "Search language" },
              value: { tr: "Türkçe ve İngilizce", en: "Turkish and English" },
            },
          ],
          note: {
            tr: "Plan aşamasında hiçbir kaynak bulunmuş gibi gösterilmez.",
            en: "No source is presented as found at the planning stage.",
          },
        },
      },
      {
        id: "arge-step-3",
        title: {
          tr: "Kaynakları tara ve not et",
          en: "Scan sources and take notes",
        },
        detail: {
          tr: "Planlanan kaynak türlerinden gelen bulguları kaynak kimliğiyle birlikte kısa notlara çevirir. Bu demoda notlar yer tutucudur.",
          en: "Turns findings from the planned source types into short notes with source identity. In this demo the notes are placeholders.",
        },
        outputLabel: { tr: "Kaynak notları (örnek çıktı)", en: "Source notes (sample output)" },
        output: {
          tr: "[Kaynak A: tedarikçi teknik föyü, canlı sistemde bağlantı eklenir] bariyer düzeyi için ölçüm yöntemini tarif eder. [Kaynak B: hakemli makale, canlı sistemde künye eklenir] geri dönüşüm uyumunu tartışır. [Kaynak C: mevzuat metni, canlı sistemde madde numarası eklenir] temas malzemesi şartlarını sayar. Bu üç satır örnektir, gerçek bir belgeye işaret etmez.",
          en: "[Source A: supplier technical sheet, link added in live system] describes the barrier measurement method. [Source B: peer-reviewed article, citation added in live system] discusses recycling compatibility. [Source C: regulation text, article number added in live system] lists contact material conditions. These three lines are samples and point to no real document.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Adım 3 · Kaynak notları", en: "Step 3 · Source notes" },
          title: {
            tr: "Kaynak notları yer tutucu olarak yazıldı",
            en: "Source notes written as placeholders",
          },
          body: {
            tr: "Canlı sistemde her not bir bağlantı ya da belge künyesiyle eşleşir. Eşleşmeyen not çıktıya alınmaz.",
            en: "In a live system each note matches a link or document citation. A note without a match is left out of the output.",
          },
          tags: [
            { tr: "Örnek çıktı", en: "Sample output" },
            { tr: "Gerçek kaynak yok", en: "No real sources" },
          ],
        },
      },
      {
        id: "arge-step-4",
        title: {
          tr: "Fizibilite notunu yaz",
          en: "Write the feasibility note",
        },
        detail: {
          tr: "Bilinenleri, bilinmeyenleri, riskleri ve önerilen pilot test çerçevesini üç ayrı bölüm halinde yazar.",
          en: "Writes what is known, what is unknown, risks and a suggested pilot test frame in three separate sections.",
        },
        outputLabel: { tr: "Fizibilite notu (örnek çıktı)", en: "Feasibility note (sample output)" },
        output: {
          tr: "Bilinen: soru üç alt soruya ayrıldı, kaynak türleri belirlendi. Bilinmeyen: hat uyumluluğu ve gerçek bariyer değerleri henüz ölçülmedi. Risk: tedarikçi beyanı ile gerçek hat koşulları farklı çıkabilir. Öneri: karar vermeden önce küçük ölçekli bir pilot deneme planlanması. Bu not bir sonuç değil, karar için hazırlıktır.",
          en: "Known: the question was split into three sub-questions and source types were set. Unknown: line compatibility and actual barrier values are not yet measured. Risk: supplier claims and real line conditions may differ. Suggestion: plan a small-scale pilot trial before deciding. This note is preparation for a decision, not a result.",
        },
        leadUpdate: {
          title: {
            tr: "Ar-Ge Sorusu · Yeşil Katman Ambalaj",
            en: "R&D Question · Yeşil Katman Ambalaj",
          },
          status: { tr: "Fizibilite notu taslak", en: "Feasibility note drafted" },
          channel: { tr: "Dahili soru formu (kurgusal)", en: "Internal question form (fictional)" },
          fields: [
            {
              label: { tr: "Bilinmeyen", en: "Unknown" },
              value: { tr: "Hat uyumu ve gerçek bariyer değerleri", en: "Line fit and actual barrier values" },
            },
            {
              label: { tr: "Öneri", en: "Suggestion" },
              value: { tr: "Küçük ölçekli pilot deneme planla", en: "Plan a small-scale pilot trial" },
            },
            {
              label: { tr: "Çıktı etiketi", en: "Output label" },
              value: { tr: "Örnek çıktı", en: "Sample output" },
            },
          ],
          note: {
            tr: "Not, karar verecek kişi için hazırlıktır; ajan sonuç vaat etmez.",
            en: "The note is preparation for the decision-maker; the agent promises no outcome.",
          },
        },
      },
      {
        id: "arge-step-5",
        title: {
          tr: "Sorumlu uzmana ilet",
          en: "Hand to the responsible expert",
        },
        detail: {
          tr: "Notu ve açık soruları ürün geliştirme sorumlusunun inceleme kuyruğuna bırakır; kimseye otomatik dağıtmaz.",
          en: "Places the note and open questions in the product development lead's review queue; nothing is distributed automatically.",
        },
        outputLabel: { tr: "Devir kaydı", en: "Handover record" },
        output: {
          tr: "Not inceleme kuyruğunda. Açık sorular: gerçek ölçüm verisi kimden istenecek, pilot deneme için hangi hat zamanı ayrılabilir. Tedarikçilere veya dış kişilere hiçbir mesaj gönderilmedi.",
          en: "Note is in the review queue. Open questions: who will supply real measurement data, and which line time can be set aside for a pilot. No message was sent to suppliers or outside parties.",
        },
        summaryUpdate: {
          eyebrow: { tr: "Sonuç", en: "Result" },
          title: {
            tr: "Fizibilite notu inceleme bekliyor",
            en: "Feasibility note awaiting review",
          },
          body: {
            tr: "Soru, kaynak planı ve not hazır; bilinmeyenler açıkça işaretli. Simülasyon sona erdi, çıktılar örnektir.",
            en: "The question, source plan and note are ready, with unknowns clearly flagged. The simulation has ended and the outputs are samples.",
          },
          tags: [
            { tr: "Örnek çıktı", en: "Sample output" },
            { tr: "İnceleme kapısı", en: "Review gate" },
            { tr: "Kurgusal marka", en: "Fictional brand" },
          ],
          nextAction: {
            tr: "Sonraki adım: Uzman gerçek kaynakları ekler ve pilot deneme kararını verir.",
            en: "Next step: The expert adds real sources and decides on the pilot trial.",
          },
        },
      },
    ],
  },
};
