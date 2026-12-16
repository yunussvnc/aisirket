import type {
  LeadCardData,
  LocalizedText,
  ServiceDemoScenario,
  SummaryCardData,
  WorkflowStep,
} from "./types";

const t = (tr: string, en: string): LocalizedText => ({ tr, en });

const BRAND = "Fidanlık Örnek";

function lead(status: LocalizedText, rows: [LocalizedText, LocalizedText][], note?: LocalizedText): LeadCardData {
  return {
    title: t("Haftalık reklam incelemesi", "Weekly ad review"),
    status,
    channel: t(`${BRAND} · kurgusal örnek veri`, `${BRAND} · fictional sample data`),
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
    id: "ads-step-1",
    title: t("Günlük analiz çalıştı", "Daily analysis ran"),
    detail: t(
      "Ajan, kurgusal hesaptaki üç reklam grubunun dünkü gösterim, tıklama ve satın alma sayılarını okur ve bir önceki günle karşılaştırır.",
      "The agent reads yesterday's impressions, clicks and purchases for three ad groups in the fictional account and compares them with the day before.",
    ),
    outputLabel: t("Analiz notu (örnek veri)", "Analysis note (sample data)"),
    output: t(
      "Grup A · Bahar fidanları: 4 satın alma, 120 tıklama\nGrup B · Bahçe aletleri: 1 satın alma, 95 tıklama\nGrup C · Hediye saksı: 0 satın alma, 60 tıklama\nNot: Tüm sayılar örnek amaçlı uydurulmuştur, gerçek bir müşteri sonucu değildir.",
      "Group A · Spring saplings: 4 purchases, 120 clicks\nGroup B · Garden tools: 1 purchase, 95 clicks\nGroup C · Gift planters: 0 purchases, 60 clicks\nNote: All numbers are made up for illustration and are not a real customer result.",
    ),
    leadUpdate: lead(t("Veri okundu", "Data read"), [
      [t("Hesap", "Account"), t("Kurgusal örnek hesap", "Fictional sample account")],
      [t("Okunan grup", "Groups read"), t("3 reklam grubu", "3 ad groups")],
      [t("Dönem", "Period"), t("Dün", "Yesterday")],
    ]),
    summaryUpdate: summary(
      t("Adım 1 · Analiz", "Step 1 · Analysis"),
      t("Dünün verisi okundu", "Yesterday's data was read"),
      t(
        "Üç grubun sayıları yan yana getirildi. Henüz hiçbir ayar değiştirilmedi; ajan yalnızca okuyor.",
        "The numbers of three groups were lined up side by side. Nothing has been changed yet; the agent only reads.",
      ),
      [t("Simülasyon", "Simulation"), t("Salt okunur", "Read-only")],
    ),
  },
  {
    id: "ads-step-2",
    title: t("Dikkat çeken noktalar işaretlendi", "Points of attention flagged"),
    detail: t(
      "Gruplar arasındaki fark ve tıklama başına sonuç yorumlanır; veri azsa bunun belirsizlik yarattığı açıkça yazılır.",
      "Differences between groups and results per click are interpreted; when data is thin, that uncertainty is stated openly.",
    ),
    outputLabel: t("Gözlemler", "Observations"),
    output: t(
      "1) Grup A bu örnekte en iyi dönüşen grup görünüyor.\n2) Grup C tıklama alıyor ama satın alma yok; ürün sayfası ya da hedef kitle sorusu olabilir.\n3) Birkaç günlük veri kesin hüküm için yeterli değildir; ajan bunu not düşer.",
      "1) Group A looks like the best converting group in this example.\n2) Group C gets clicks but no purchases; it could be the product page or the audience.\n3) A few days of data is not enough for firm conclusions; the agent notes this.",
    ),
    leadUpdate: lead(t("Gözlemler çıkarıldı", "Observations drafted"), [
      [t("En güçlü grup", "Strongest group"), t("Grup A · Bahar fidanları", "Group A · Spring saplings")],
      [t("Dikkat gerektiren", "Needs attention"), t("Grup C · Hediye saksı", "Group C · Gift planters")],
      [t("Veri durumu", "Data status"), t("Az veri, temkinli yorum", "Thin data, cautious reading")],
    ]),
    summaryUpdate: summary(
      t("Adım 2 · Yorum", "Step 2 · Interpretation"),
      t("Üç gözlem, bir uyarı", "Three observations, one caution"),
      t(
        "Ajan kesinlik iddia etmez; az veriyle neyin söylenebileceğini ve neyin söylenemeyeceğini ayırır.",
        "The agent does not claim certainty; it separates what can and cannot be said from thin data.",
      ),
      [t("Temkinli yorum", "Cautious reading")],
    ),
  },
  {
    id: "ads-step-3",
    title: t("Öneri listesi hazırlandı", "Recommendation list drafted"),
    detail: t(
      "Gözlemlerden uygulanabilir, küçük ve geri alınabilir öneriler çıkarılır. Her öneri bir gerekçe ve bir geri alma yolu taşır.",
      "Small, reversible recommendations are drawn from the observations. Each one carries a reason and a way to undo it.",
    ),
    outputLabel: t("Öneriler", "Recommendations"),
    output: t(
      "Öneri 1: Grup A'nın günlük bütçesini bir kademe artır. Gerekçe: örnekte en iyi dönüşen grup. Geri alma: eski bütçe değeri kayıtlı.\nÖneri 2: Grup C'yi duraklat ve ürün sayfasını gözden geçir. Geri alma: tek tıkla yeniden başlatılabilir.\nÖneri 3: Grup B için ikinci bir görsel dene.",
      "Recommendation 1: Raise Group A's daily budget by one step. Reason: best converting group in the example. Undo: the previous budget value is stored.\nRecommendation 2: Pause Group C and review its product page. Undo: can be restarted in one click.\nRecommendation 3: Try a second creative for Group B.",
    ),
    leadUpdate: lead(t("Öneriler hazır", "Recommendations ready"), [
      [t("Öneri sayısı", "Recommendations"), t("3", "3")],
      [t("Değişiklik yapıldı mı", "Changes applied"), t("Hayır, henüz onay yok", "No, not approved yet")],
      [t("Geri alma", "Undo"), t("Her öneri için tanımlı", "Defined for every item")],
    ]),
    summaryUpdate: summary(
      t("Adım 3 · Öneri", "Step 3 · Recommendation"),
      t("Önerilerin hiçbiri uygulanmadı", "None of the recommendations is applied"),
      t(
        "Öneriler yalnızca liste halinde. Reklam hesabında hiçbir bütçe ya da durum değişikliği yapılmadı.",
        "Recommendations exist as a list only. No budget or status change has been made in the ad account.",
      ),
      [t("Uygulanmadı", "Not applied"), t("Geri alınabilir", "Reversible")],
    ),
  },
  {
    id: "ads-step-4",
    title: t("Onay isteği hazırlandı", "Approval request prepared"),
    detail: t(
      "Öneriler tek ekranlık bir onay kartına dönüştürülür. İnsan her maddeyi ayrı ayrı onaylayabilir ya da reddedebilir.",
      "Recommendations become a one-screen approval card. A person can approve or reject each item separately.",
    ),
    outputLabel: t("Onay kartı", "Approval card"),
    output: t(
      "[ ] Öneri 1: Grup A bütçesi bir kademe artsın\n[ ] Öneri 2: Grup C duraklatılsın\n[ ] Öneri 3: Grup B için ikinci görsel denensin\nDurum: Onay bekleniyor. Onay gelmeden hesapta değişiklik yapılmaz.",
      "[ ] Recommendation 1: raise Group A budget by one step\n[ ] Recommendation 2: pause Group C\n[ ] Recommendation 3: try a second creative for Group B\nStatus: waiting for approval. Nothing changes in the account until it arrives.",
    ),
    leadUpdate: lead(
      t("Onay bekliyor", "Awaiting approval"),
      [
        [t("Onaylayan", "Approver"), t("Reklam sorumlusu (insan)", "Ad owner (a person)")],
        [t("Onaylanan madde", "Approved items"), t("0 / 3", "0 / 3")],
        [t("Hesap durumu", "Account state"), t("Değiştirilmedi", "Unchanged")],
      ],
      t(
        "Gerçek bir kurulumda onay sonrası bile değişiklikler kayıt altına alınır.",
        "In a real setup, even approved changes are logged.",
      ),
    ),
    summaryUpdate: summary(
      t("Adım 4 · Onay", "Step 4 · Approval"),
      t("İnsan onayı olmadan hiçbir şey değişmez", "Nothing changes without human approval"),
      t(
        "Bu bir simülasyondur; kurgusal hesapta onay bekleyen üç madde var. Sayılar uydurulmuştur ve gerçek bir müşteri sonucu değildir.",
        "This is a simulation; three items wait for approval in a fictional account. The numbers are made up and are not a real customer result.",
      ),
      [t("Simülasyon", "Simulation"), t("Onay bekliyor", "Awaiting approval")],
      t(
        "Gerçek akışta onaylanan maddeler uygulanır, ertesi gün sonuçlar yeniden raporlanır.",
        "In a real flow, approved items are applied and results are reported again the next day.",
      ),
    ),
  },
];

export const reklamYonetimiDemo: ServiceDemoScenario = {
  slug: "reklam-yonetimi",
  serviceKey: "ads",
  pattern: "steps",
  brandName: BRAND,
  brandSector: {
    tr: "Kurgusal çevrim içi fidan ve bahçe mağazası",
    en: "Fictional online sapling and garden store",
  },
  title: { tr: "Reklam Yönetimi Ajanı", en: "Ad Management Agent" },
  shortDescription: {
    tr: "Her gün reklam verisini okuyan, öneri çıkaran ve uygulamadan önce insan onayı isteyen bir akışın simülasyonu. Tüm sayılar kurgusal örnektir.",
    en: "A simulation of a flow that reads ad data every day, drafts recommendations and asks for human approval before acting. All numbers are fictional examples.",
  },
  benefits: [
    {
      tr: "Günlük veriyi okuma ve karşılaştırma yükünü ajana devreder.",
      en: "Hands the daily reading and comparing of data over to the agent.",
    },
    {
      tr: "Her öneri gerekçe ve geri alma yoluyla gelir; belirsizlik gizlenmez.",
      en: "Every recommendation comes with a reason and an undo path; uncertainty is not hidden.",
    },
    {
      tr: "Bütçe ve durum değişiklikleri yalnızca sizin onayınızla yapılır.",
      en: "Budget and status changes happen only with your approval.",
    },
  ],
  initialLead: lead(
    t("Analiz bekliyor", "Waiting for analysis"),
    [
      [t("Hesap", "Account"), t("Kurgusal örnek hesap", "Fictional sample account")],
      [t("Reklam grubu", "Ad groups"), t("3", "3")],
      [t("Durum", "State"), t("Henüz çalıştırılmadı", "Not run yet")],
    ],
    t("Akışı çalıştırarak analiz, öneri ve onay adımlarını izleyin.", "Run the flow to watch analysis, recommendation and approval."),
  ),
  initialSummary: summary(
    t("Simülasyon · Fidanlık Örnek", "Simulation · Fidanlık Örnek"),
    t("Günlük reklam incelemesi hazır", "Daily ad review is ready"),
    t(
      "Ajan veriyi okuyacak, gözlem ve öneri çıkaracak, ardından onayınızı bekleyecek. Gösterilen sayılar gerçek bir müşteriye ait değildir.",
      "The agent will read the data, draft observations and recommendations, then wait for your approval. The numbers shown do not belong to any real customer.",
    ),
    [t("Simülasyon", "Simulation"), t("Kurgusal veri", "Fictional data"), t("Onaylı akış", "Approval flow")],
  ),
  steps: {
    runLabel: t("Günlük analizi çalıştır", "Run daily analysis"),
    resetLabel: t("Başa sar", "Reset"),
    contextTitle: t("Reklam ajanı kuralları", "Ad agent rules"),
    contextItems: [
      t("Ajan reklam hesabında kendi başına bütçe ya da durum değiştirmez.", "The agent never changes budgets or status in the ad account on its own."),
      t("Az veriyle kesin sonuç iddia edilmez, belirsizlik yazılır.", "Firm claims are not made from thin data; uncertainty is written down."),
      t("Her öneri geri alınabilir şekilde kaydedilir.", "Every recommendation is stored in a reversible form."),
    ],
    steps,
  },
};
