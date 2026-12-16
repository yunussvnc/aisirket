import type {
  LeadCardData,
  LocalizedText,
  ServiceDemoScenario,
  SummaryCardData,
  WorkflowStep,
} from "./types";

const t = (tr: string, en: string): LocalizedText => ({ tr, en });

const BRAND = "Tahıl & Tuz Fırın";
const AI_NOTE = t(
  "Bu içerik yapay zekâ ile üretilmiş kurgusal bir örnektir.",
  "This content is a fictional example produced with AI.",
);

function lead(status: LocalizedText, rows: [LocalizedText, LocalizedText][], note: LocalizedText = AI_NOTE): LeadCardData {
  return {
    title: t("Haftalık içerik paketi", "Weekly content pack"),
    status,
    channel: t(`${BRAND} · kurgusal marka`, `${BRAND} · fictional brand`),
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
    id: "content-step-1",
    title: t("Haftalık plan çıkarıldı", "Weekly plan drafted"),
    detail: t(
      "Marka tonu, hafta içi rutini ve yaklaşan etkinlikler göz önüne alınarak üç gönderilik bir hafta planı önerilir.",
      "A three-post weekly plan is proposed from brand tone, weekday routine and upcoming events.",
    ),
    outputLabel: t("Hafta planı", "Weekly plan"),
    output: t(
      "Pazartesi · Sabah fırın çıkışı, kısa video fikri\nÇarşamba · Ekşi mayanın hikâyesi, kart görseli\nCuma · Hafta sonu kahvaltı sepeti, kart görseli\nTon: sıcak, sade, abartısız.",
      "Monday · Morning bake, short video idea\nWednesday · The story of sourdough, card visual\nFriday · Weekend breakfast basket, card visual\nTone: warm, simple, understated.",
    ),
    leadUpdate: lead(t("Plan hazır", "Plan ready"), [
      [t("Gönderi sayısı", "Posts"), t("3", "3")],
      [t("Biçim", "Format"), t("2 kart, 1 kısa video", "2 cards, 1 short video")],
      [t("Ton", "Tone"), t("Sıcak ve sade", "Warm and simple")],
    ]),
    summaryUpdate: summary(
      t("Adım 1 · Plan", "Step 1 · Plan"),
      t("Üç gönderilik hafta planı", "A three-post weekly plan"),
      t(
        "Plan yalnızca öneridir; hiçbir şey paylaşılmadı ve henüz görsel üretilmedi.",
        "The plan is only a proposal; nothing has been published and no visuals exist yet.",
      ),
      [t("Simülasyon", "Simulation"), t("Öneri", "Proposal")],
    ),
  },
  {
    id: "content-step-2",
    title: t("Kart ve video taslakları üretildi", "Card and video drafts created"),
    detail: t(
      "Her gönderi için başlık, kısa metin, görsel yönlendirmesi ve videonun sahne sırası taslak olarak yazılır.",
      "For each post, a headline, short caption, visual direction and the video's scene order are written as drafts.",
    ),
    outputLabel: t("Taslaklar", "Drafts"),
    output: t(
      "Kart 1 · Başlık: \"Ekşi maya sabırla olur\"\nMetin: Her somun, uzun bir bekleyişin sonunda fırından çıkar.\nVideo · 3 sahne: hamur, fırın, dilimlenen ekmek. Süre: yaklaşık 12 saniye.\nEtiket: Yapay zekâ ile üretilmiş taslak.",
      "Card 1 · Headline: \"Sourdough takes patience\"\nCaption: Every loaf comes out of the oven after a long wait.\nVideo · 3 scenes: dough, oven, sliced bread. Length: about 12 seconds.\nLabel: AI-generated draft.",
    ),
    leadUpdate: lead(t("Taslaklar hazır", "Drafts ready"), [
      [t("Kart taslağı", "Card drafts"), t("2", "2")],
      [t("Video taslağı", "Video drafts"), t("1 · 3 sahne", "1 · 3 scenes")],
      [t("Etiket", "Label"), t("Yapay zekâ ile üretildi", "AI-generated")],
    ]),
    summaryUpdate: summary(
      t("Adım 2 · Taslak", "Step 2 · Drafts"),
      t("Taslaklar yapay zekâ notuyla işaretlendi", "Drafts carry an AI note"),
      t(
        "Üretilen her görsel ve metin, yapay zekâ ile hazırlandığı notunu taşır. Gerçek müşteri yorumu ya da sahte kanıt eklenmez.",
        "Every generated visual and text carries a note that it was prepared with AI. No real customer quotes or fake proof are added.",
      ),
      [t("Yapay zekâ notu", "AI note"), t("Taslak", "Draft")],
    ),
  },
  {
    id: "content-step-3",
    title: t("Marka tutarlılığı kontrol edildi", "Brand consistency checked"),
    detail: t(
      "Taslaklar marka kurallarına karşı taranır: abartılı vaat, kanıtlanamayan iddia ve ton uyumsuzluğu işaretlenir.",
      "Drafts are scanned against brand rules: exaggerated promises, unprovable claims and tone mismatches are flagged.",
    ),
    outputLabel: t("Kontrol raporu", "Check report"),
    output: t(
      "Abartılı vaat: bulunmadı\nKanıtlanamayan iddia: bulunmadı\nTon uyumu: uygun\nÖneri: Cuma kartındaki sepet açıklaması bir cümle kısaltılsın.",
      "Exaggerated promises: none found\nUnprovable claims: none found\nTone fit: good\nSuggestion: shorten the basket description on the Friday card by one sentence.",
    ),
    leadUpdate: lead(t("Kontrol tamam", "Checked"), [
      [t("İşaretlenen sorun", "Issues flagged"), t("0", "0")],
      [t("Küçük öneri", "Minor suggestion"), t("1 kısaltma", "1 trim")],
      [t("Durum", "State"), t("Onaya hazır", "Ready for approval")],
    ]),
    summaryUpdate: summary(
      t("Adım 3 · Kontrol", "Step 3 · Check"),
      t("Taslaklar marka kurallarına uyuyor", "Drafts follow the brand rules"),
      t(
        "Kontrol ajanın kendi taramasıdır; son söz yine insandadır.",
        "The check is the agent's own scan; the final word still belongs to a person.",
      ),
      [t("Marka kuralları", "Brand rules")],
    ),
  },
  {
    id: "content-step-4",
    title: t("İçerik sahibi onayı", "Content owner approval"),
    detail: t(
      "Paket, düzenleme ve onay için içerik sahibine sunulur. Reddedilen ya da değiştirilen taslak yeniden üretilebilir.",
      "The pack is shown to the content owner for editing and approval. A rejected or changed draft can be regenerated.",
    ),
    outputLabel: t("Onay durumu", "Approval status"),
    output: t(
      "Kart 1: onaylandı\nVideo: küçük düzenleme istendi, yeniden üretiliyor\nKart 2: onaylandı\nOnaylanmayan hiçbir şey planlamaya geçmez.",
      "Card 1: approved\nVideo: small edit requested, regenerating\nCard 2: approved\nNothing unapproved moves to scheduling.",
    ),
    leadUpdate: lead(t("Onay alındı", "Approved"), [
      [t("Onaylanan", "Approved"), t("2 kart", "2 cards")],
      [t("Düzenlemede", "In revision"), t("1 video", "1 video")],
      [t("Onaylayan", "Approver"), t("İçerik sahibi (insan)", "Content owner (a person)")],
    ]),
    summaryUpdate: summary(
      t("Adım 4 · Onay", "Step 4 · Approval"),
      t("Onaylananlar planlamaya geçiyor", "Approved items move to scheduling"),
      t(
        "Düzenleme isteyen video yeniden üretilir ve ayrıca onaylanır.",
        "The video that needs edits is regenerated and approved separately.",
      ),
      [t("2 onaylı", "2 approved"), t("1 düzenlemede", "1 in revision")],
    ),
  },
  {
    id: "content-step-5",
    title: t("Paylaşım takvimine yerleştirildi", "Placed on the publishing calendar"),
    detail: t(
      "Onaylı içerikler önerilen gün ve saatlere planlanır. Simülasyonda gerçek bir hesaba hiçbir şey gönderilmez.",
      "Approved items are scheduled for the suggested days and times. In this simulation nothing is sent to a real account.",
    ),
    outputLabel: t("Takvim", "Calendar"),
    output: t(
      "Çarşamba 18:30 · Kart 1 · planlandı\nCuma 13:00 · Kart 2 · planlandı\nVideo · onay sonrası eklenecek\nİptal: Her planlanan gönderi tek adımda geri çekilebilir.",
      "Wednesday 18:30 · Card 1 · scheduled\nFriday 13:00 · Card 2 · scheduled\nVideo · will be added after approval\nCancel: Every scheduled post can be withdrawn in one step.",
    ),
    leadUpdate: lead(
      t("Planlandı", "Scheduled"),
      [
        [t("Planlanan", "Scheduled"), t("2 gönderi", "2 posts")],
        [t("Bekleyen", "Pending"), t("1 video", "1 video")],
        [t("Gerçek paylaşım", "Real publishing"), t("Yok (simülasyon)", "None (simulation)")],
      ],
    ),
    summaryUpdate: summary(
      t("Adım 5 · Planlama", "Step 5 · Scheduling"),
      t("Hafta içeriği takvimde", "The week's content is on the calendar"),
      t(
        "Tüm metin ve görseller yapay zekâ ile üretilmiş kurgusal örneklerdir. Gerçek bir hesapta paylaşım yapılmaz.",
        "All text and visuals are fictional examples produced with AI. Nothing is published to a real account.",
      ),
      [t("Simülasyon", "Simulation"), t("Yapay zekâ ile üretildi", "AI-generated"), t("Geri çekilebilir", "Withdrawable")],
      t(
        "Gerçek kurulumda yayın, hesap bağlantısı ve sizin açık izninizle yapılır.",
        "In a real setup, publishing requires an account connection and your explicit permission.",
      ),
    ),
  },
];

export const icerikUretimiDemo: ServiceDemoScenario = {
  slug: "icerik-uretimi",
  serviceKey: "content",
  pattern: "steps",
  brandName: BRAND,
  brandSector: { tr: "Kurgusal mahalle fırını", en: "Fictional neighbourhood bakery" },
  title: { tr: "İçerik Üretimi", en: "Content Production" },
  shortDescription: {
    tr: "Haftalık plan, kart ve video taslağı, onay ve planlama adımlarını gösteren simülasyon. Tüm içerik yapay zekâ ile üretilmiş kurgusal örnektir.",
    en: "A simulation of weekly planning, card and video drafts, approval and scheduling. All content is a fictional example produced with AI.",
  },
  benefits: [
    {
      tr: "Haftalık içerik planını ve ilk taslakları dakikalar içinde ortaya koyar.",
      en: "Puts the weekly content plan and first drafts on the table within minutes.",
    },
    {
      tr: "Her üretimi yapay zekâ notuyla işaretler; gerçek yorum ya da sahte kanıt eklemez.",
      en: "Labels every output with an AI note and adds no real quotes or fake proof.",
    },
    {
      tr: "Onaylanmayan hiçbir içerik planlamaya geçmez; her gönderi geri çekilebilir.",
      en: "Nothing unapproved moves to scheduling, and every post can be withdrawn.",
    },
  ],
  initialLead: lead(
    t("Plan bekliyor", "Waiting for a plan"),
    [
      [t("Marka", "Brand"), t(BRAND, BRAND)],
      [t("Hafta", "Week"), t("Örnek hafta", "Sample week")],
      [t("Durum", "State"), t("Henüz çalıştırılmadı", "Not run yet")],
    ],
    t("Akışı çalıştırarak planın taslağa, onaya ve takvime dönüşmesini izleyin.", "Run the flow to watch the plan become drafts, approval and a calendar."),
  ),
  initialSummary: summary(
    t("Simülasyon · Tahıl & Tuz Fırın", "Simulation · Tahıl & Tuz Fırın"),
    t("Haftalık içerik paketi hazırlanmaya hazır", "Weekly content pack ready to be prepared"),
    t(
      "Ajan plan çıkaracak, kart ve video taslağı hazırlayacak, onayınızı alacak ve ancak ondan sonra takvime yerleştirecek. Bu içerik yapay zekâ ile üretilmiş kurgusal bir örnektir.",
      "The agent will draft a plan, prepare card and video drafts, collect your approval and only then place them on the calendar. This content is a fictional example produced with AI.",
    ),
    [t("Simülasyon", "Simulation"), t("Yapay zekâ ile üretildi", "AI-generated"), t("Onaylı akış", "Approval flow")],
  ),
  steps: {
    runLabel: t("Haftayı planla", "Plan the week"),
    resetLabel: t("Başa sar", "Reset"),
    contextTitle: t("İçerik ajanı kuralları", "Content agent rules"),
    contextItems: [
      t("Her üretim yapay zekâ ile hazırlandığı notunu taşır.", "Every output carries a note that it was prepared with AI."),
      t("Gerçek müşteri yorumu, ödül ya da istatistik uydurulmaz.", "No real customer quotes, awards or statistics are invented."),
      t("Onay almayan içerik takvime girmez.", "Content without approval never enters the calendar."),
    ],
    steps,
  },
};
