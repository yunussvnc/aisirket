import type {
  LeadCardData,
  LocalizedText,
  ServiceDemoScenario,
  SummaryCardData,
  WorkflowStep,
} from "./types";

const t = (tr: string, en: string): LocalizedText => ({ tr, en });

const BRAND = "Kuzey Sevkiyat";

function lead(status: LocalizedText, rows: [LocalizedText, LocalizedText][], note?: LocalizedText): LeadCardData {
  return {
    title: t("İş isteği · Takip sayfası", "Work request · Tracking page"),
    status,
    channel: t(`${BRAND} · kurgusal iç araç`, `${BRAND} · fictional internal tool`),
    fields: rows.map(([label, value]) => ({ label, value })),
    note,
  };
}

function summary(
  eyebrow: LocalizedText,
  title: LocalizedText,
  body: LocalizedText,
  tags: LocalizedText[],
  nextAction?: LocalizedText,
): SummaryCardData {
  return { eyebrow, title, body, tags, nextAction };
}

const steps: WorkflowStep[] = [
  {
    id: "dev-step-1",
    title: t("İş isteği anlaşıldı", "Work request understood"),
    detail: t(
      "Operasyon ekibinin yazdığı küçük istek, kabul ölçütleriyle birlikte net bir iş tanımına çevrilir ve belirsiz noktalar sorulur.",
      "A small request written by the operations team is turned into a clear work item with acceptance criteria, and unclear points are asked about.",
    ),
    outputLabel: t("İş tanımı", "Work item"),
    output: t(
      "İstek: Kargo takip sayfasında \"teslim edildi\" durumu yeşil rozetle görünsün.\nKabul ölçütleri: rozet yalnızca teslim edilmiş siparişlerde görünür; mobilde taşmaz; klavye ile erişilebilir.\nSoru: Kısmi teslimat için ayrı bir durum istenir mi?",
      "Request: show a green badge for the \"delivered\" status on the shipment tracking page.\nAcceptance criteria: the badge appears only on delivered orders; it does not overflow on mobile; it is keyboard accessible.\nQuestion: is a separate state wanted for partial deliveries?",
    ),
    leadUpdate: lead(t("İş tanımlandı", "Scoped"), [
      [t("İstek türü", "Request type"), t("Küçük arayüz değişikliği", "Small UI change")],
      [t("Kabul ölçütü", "Acceptance criteria"), t("3 madde", "3 items")],
      [t("Açık soru", "Open question"), t("1", "1")],
    ]),
    summaryUpdate: summary(
      t("Adım 1 · Anlama", "Step 1 · Understanding"),
      t("İstek ölçülebilir bir işe dönüştü", "The request became a measurable task"),
      t(
        "Kod yazılmadan önce kapsam ve kabul ölçütleri netleştirildi.",
        "Scope and acceptance criteria were clarified before any code was written.",
      ),
      [t("Simülasyon", "Simulation"), t("Kapsam net", "Scope clear")],
    ),
  },
  {
    id: "dev-step-2",
    title: t("Taslak değişiklik hazırlandı", "Draft change prepared"),
    detail: t(
      "Ajan ayrı bir çalışma dalında, yalnızca ilgili bileşeni değiştiren küçük bir taslak üretir. Ana koda dokunmaz.",
      "On a separate working branch, the agent produces a small draft that touches only the relevant component. The main code is untouched.",
    ),
    outputLabel: t("Değişiklik özeti", "Change summary"),
    output: t(
      "Dal: taslak/teslim-rozeti\nDeğişen dosya: 2 (rozet bileşeni, takip sayfası)\nYeni satır: yaklaşık 24, silinen: 3\nAna dal: değiştirilmedi.",
      "Branch: draft/delivered-badge\nFiles changed: 2 (badge component, tracking page)\nNew lines: about 24, removed: 3\nMain branch: unchanged.",
    ),
    leadUpdate: lead(t("Taslak hazır", "Draft ready"), [
      [t("Çalışma dalı", "Working branch"), t("taslak/teslim-rozeti", "draft/delivered-badge")],
      [t("Değişen dosya", "Files changed"), t("2", "2")],
      [t("Ana dal", "Main branch"), t("Dokunulmadı", "Untouched")],
    ]),
    summaryUpdate: summary(
      t("Adım 2 · Taslak", "Step 2 · Draft"),
      t("Değişiklik ayrı dalda, küçük ve geri alınabilir", "Change is on its own branch, small and reversible"),
      t(
        "Taslak yalnızca öneridir. Hiçbir şey canlıya gitmedi.",
        "The draft is only a proposal. Nothing has gone live.",
      ),
      [t("Ayrı dal", "Separate branch"), t("Canlı değil", "Not live")],
    ),
  },
  {
    id: "dev-step-3",
    title: t("Testler çalıştırıldı", "Tests ran"),
    detail: t(
      "Mevcut testler ve bu değişiklik için yazılan yeni testler çalıştırılır. Başarısız olan her test açıkça listelenir.",
      "Existing tests and new tests written for this change are run. Every failing test is listed openly.",
    ),
    outputLabel: t("Test sonucu (örnek)", "Test result (sample)"),
    output: t(
      "Mevcut testler: geçti\nYeni testler: 3 yazıldı, 2 geçti, 1 başarısız\nBaşarısız: rozet 320 piksel genişlikte taşıyor\nAjan düzeltme önerir ve testi yeniden çalıştırır.",
      "Existing tests: passed\nNew tests: 3 written, 2 passed, 1 failed\nFailed: the badge overflows at 320 pixels wide\nThe agent proposes a fix and reruns the test.",
    ),
    leadUpdate: lead(t("Test düzeltmede", "Fixing a test"), [
      [t("Mevcut testler", "Existing tests"), t("Geçti", "Passed")],
      [t("Yeni testler", "New tests"), t("2 geçti, 1 başarısız", "2 passed, 1 failed")],
      [t("Neden", "Cause"), t("Dar ekranda taşma", "Overflow on narrow screens")],
    ]),
    summaryUpdate: summary(
      t("Adım 3 · Test", "Step 3 · Tests"),
      t("Başarısızlık gizlenmedi, düzeltildi", "The failure was shown, then fixed"),
      t(
        "Başarısız test raporlandı, rozet metni kısaltılarak düzeltildi ve testler yeniden çalıştırıldı. Sonuçlar örnek simülasyon verisidir.",
        "The failing test was reported, the badge text was shortened to fix it, and the tests were rerun. Results are simulated sample data.",
      ),
      [t("Test raporu", "Test report"), t("Düzeltildi", "Fixed")],
    ),
  },
  {
    id: "dev-step-4",
    title: t("İnsan incelemesine gönderildi", "Sent to human review"),
    detail: t(
      "Değişiklik, testler ve notlarla birlikte bir geliştiriciye incelemeye sunulur. Birleştirme kararı insandadır.",
      "The change goes to a developer for review together with tests and notes. The decision to merge belongs to a person.",
    ),
    outputLabel: t("İnceleme isteği", "Review request"),
    output: t(
      "Gözden geçiren: geliştirici (insan)\nİçerik: 2 dosya, 3 test, ekran görüntüsü notu\nAjanın yapmadıkları: ana dala birleştirme, canlıya alma\nDurum: inceleme bekliyor.",
      "Reviewer: developer (a person)\nContents: 2 files, 3 tests, screenshot note\nWhat the agent does not do: merge into main, release to production\nStatus: awaiting review.",
    ),
    leadUpdate: lead(
      t("İnceleme bekliyor", "Awaiting review"),
      [
        [t("Gözden geçiren", "Reviewer"), t("Geliştirici (insan)", "Developer (a person)")],
        [t("Birleştirme", "Merge"), t("İnsan kararı", "A person decides")],
        [t("Canlıya alma", "Release"), t("Ayrı onay gerekir", "Needs separate approval")],
      ],
      t("Bu kurgusal bir simülasyondur; gerçek bir koda dokunulmaz.", "This is a fictional simulation; no real code is touched."),
    ),
    summaryUpdate: summary(
      t("Adım 4 · İnceleme", "Step 4 · Review"),
      t("Son karar her zaman insanda", "A person always has the last word"),
      t(
        "Ajan hazırlar, test eder ve açıklar; birleştirme ve canlıya alma insan onayıyla yapılır.",
        "The agent prepares, tests and explains; merging and release happen with human approval.",
      ),
      [t("Simülasyon", "Simulation"), t("İnsan incelemesi", "Human review")],
      t(
        "Gerçek akışta onay gelirse değişiklik birleştirilir, aksi halde ajan geri bildirime göre yeniden düzenler.",
        "In a real flow, approved changes are merged; otherwise the agent revises based on feedback.",
      ),
    ),
  },
];

export const yazilimAjaniDemo: ServiceDemoScenario = {
  slug: "yazilim-ajani",
  serviceKey: "devagent",
  pattern: "steps",
  brandName: BRAND,
  brandSector: { tr: "Kurgusal sevkiyat şirketi iç aracı", en: "Fictional shipping company internal tool" },
  title: { tr: "Yazılım Yardımcısı", en: "Software Helper" },
  shortDescription: {
    tr: "Küçük bir iş isteğini taslak değişikliğe, teste ve insan incelemesine taşıyan akışın simülasyonu. Kurgusal marka, gerçek koda dokunulmaz.",
    en: "A simulation of a flow that carries a small work request through a draft change, tests and human review. Fictional brand; no real code is touched.",
  },
  benefits: [
    {
      tr: "Küçük ve tekrarlı geliştirme işlerini taslak olarak hazırlar, ekibi büyük işlere bırakır.",
      en: "Prepares small, repetitive development tasks as drafts, leaving your team free for bigger work.",
    },
    {
      tr: "Her değişiklik ayrı dalda, testleriyle ve başarısızlıkları saklanmadan gelir.",
      en: "Every change arrives on its own branch, with tests and with failures shown openly.",
    },
    {
      tr: "Birleştirme ve canlıya alma kararı her zaman insan incelemesinden sonra verilir.",
      en: "Merge and release decisions are always made after human review.",
    },
  ],
  initialLead: lead(
    t("İstek bekliyor", "Waiting for a request"),
    [
      [t("İstek", "Request"), t("Teslim edildi rozeti", "Delivered badge")],
      [t("Kaynak", "Source"), t("Operasyon ekibi", "Operations team")],
      [t("Durum", "State"), t("Henüz çalıştırılmadı", "Not run yet")],
    ],
    t("Akışı çalıştırarak isteğin taslağa, teste ve incelemeye dönüşmesini izleyin.", "Run the flow to watch the request become a draft, tests and a review."),
  ),
  initialSummary: summary(
    t("Simülasyon · Kuzey Sevkiyat", "Simulation · Kuzey Sevkiyat"),
    t("Küçük iş isteği hazır", "Small work request ready"),
    t(
      "Ajan isteği anlayacak, ayrı bir dalda taslak değişiklik hazırlayacak, testleri çalıştıracak ve sonucu insan incelemesine sunacak.",
      "The agent will understand the request, prepare a draft change on a separate branch, run the tests and hand the result to human review.",
    ),
    [t("Simülasyon", "Simulation"), t("Ayrı dal", "Separate branch"), t("İnsan incelemesi", "Human review")],
  ),
  steps: {
    runLabel: t("İsteği işle", "Process the request"),
    resetLabel: t("Başa sar", "Reset"),
    contextTitle: t("Yazılım ajanı kuralları", "Software agent rules"),
    contextItems: [
      t("Ajan ana dala doğrudan yazmaz; her değişiklik ayrı dalda yapılır.", "The agent never writes to the main branch; every change lives on its own branch."),
      t("Başarısız testler gizlenmez, raporlanır ve düzeltilir.", "Failing tests are not hidden; they are reported and fixed."),
      t("Birleştirme ve canlıya alma yalnızca insan onayıyla yapılır.", "Merging and release happen only with human approval."),
    ],
    steps,
  },
};
