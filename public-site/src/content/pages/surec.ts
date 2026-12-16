import { PLANS, type LocalizedText } from "@/config/pricing";

export const SUREC_META = {
  title: "Çalışma süreci",
  description:
    "ButikAI ile çalışma dört adımda ilerler: tanışma ve analiz, kapsam, kurulum ve test, bakım. Her adımda ne yapıldığı, sizden ne beklendiği ve teslim süreleri.",
};

export const SUREC_PAGE = {
  eyebrow: { tr: "Süreç", en: "Process" },
  title: { tr: "Dört adımda, ne olacağını baştan bilerek.", en: "Four steps, and you know what happens next." },
  lead: {
    tr: "Sürecimizi sade tutuyoruz: önce işletmeni dinliyoruz, sonra tek sayfalık bir kapsam yazıyoruz; kurulumu yapıp denemelerini tamamlıyor, ardından bakımını da üstleniyoruz. Aşağıda her adımın içinde ne olduğunu ve senden ne beklediğimizi görebilirsin.",
    en: "We keep it simple: we listen first, write a one-page scope, build and test, then look after it. Below is what happens in each step and what we need from you.",
  },
  stepLabel: { tr: "Adım", en: "Step" },
  youDo: { tr: "Senden beklenen", en: "What we need from you" },
  weDo: { tr: "Bizim yaptığımız", en: "What we do" },
  deliveryTitle: { tr: "Teslim süreleri", en: "Delivery times" },
  deliveryLead: {
    tr: "Süreler, içerik ve onayların bizde olduğu günden itibaren iş günüdür. Gecikmelerin çoğu fotoğraf ve metin beklemekten çıkar; bu nedenle ilk haftayı içerik toplamaya ayırıyoruz.",
    en: "Times are business days from the day we hold your content and approvals. Most delays come from waiting on photos and copy, which is why week one is for gathering content.",
  },
  osTitle: { tr: "Arka planda: AI Şirket OS", en: "Behind the scenes: AI Company OS" },
  osBody: {
    tr: "Kendi işimizi de aynı sistemle yürütüyoruz: görev kuyruğu, rol verilmiş ajanlar ve patron onaylı akış. Varsayılan olarak ajanlar yalnızca taslak hazırlar; dışarıya giden mesaj, canlıya alınan değişiklik ve ödeme gerektiren adım bir insanın onayından geçer.",
    en: "We run our own work on the same system: a task queue, role-based agents and an owner-approved flow. By default agents only prepare drafts; outbound messages, live changes and paid steps wait for a human approval.",
  },
  osLink: { tr: "AI Şirket OS'i inceleyin", en: "See AI Company OS" },
  pricingLink: { tr: "Paketleri ve ticari koşulları görün", en: "See packages and commercial terms" },
  ctaTitle: { tr: "İlk adım 10 dakikalık bir konuşma.", en: "The first step is a 10-minute chat." },
  ctaBody: {
    tr: "İşletmeni anlat; gerekmiyorsa daha küçük paketi öneririz.",
    en: "Describe your business; if a smaller package fits, we say so.",
  },
  cta: { tr: "Görüşme planla", en: "Book a call" },
} as const;

export interface ProcessStep {
  id: string;
  title: LocalizedText;
  summary: LocalizedText;
  we: LocalizedText[];
  you: LocalizedText[];
  duration: LocalizedText;
}

export const SUREC_STEPS: ProcessStep[] = [
  {
    id: "tanisma",
    title: { tr: "İlk görüşme ve ihtiyaç", en: "First call and needs" },
    summary: {
      tr: "İşletmeni, müşterilerinin sana nereden ulaştığını ve hangi işin en çok zaman yediğini anlıyoruz.",
      en: "We learn your business, where customers reach you from and which task eats the most time.",
    },
    we: [
      {
        tr: "10 dakikalık ilk görüşmede işini dinler, mevcut siteni ve mesaj kanallarını birlikte gözden geçiririz.",
        en: "In a 10-minute first call we listen and review your current site and message channels together.",
      },
      {
        tr: "İstersen 30 dakikalık AI Hazırlık Denetimi yaparız: telefonda açılış, kaçırılan mesajlar, randevu akışı. Aynı gün tek sayfalık öncelik raporu gelir.",
        en: "If you like, a 30-minute AI Readiness Audit: mobile load, missed messages, booking flow. A one-page priority report arrives the same day.",
      },
      {
        tr: "Önce hangi sorunun çözülmesi gerektiğini söyleriz; gerekmeyen şeyi satmayız.",
        en: "We say which problem to solve first; we do not sell what you do not need.",
      },
    ],
    you: [
      { tr: "İşletmeni ve müşterilerinin en sık sorduğu soruları anlatman.", en: "Describe your business and the questions customers ask most." },
      { tr: "Varsa mevcut sitenin ve sosyal hesapların bağlantısı.", en: "Links to your current site and social accounts, if any." },
    ],
    duration: { tr: "Aynı gün ile birkaç gün arası", en: "Same day to a few days" },
  },
  {
    id: "kapsam",
    title: { tr: "Kapsam", en: "Scope" },
    summary: {
      tr: "Ne yapılacağını, ne zaman teslim edileceğini ve ne kadar ödeneceğini tek sayfada yazıyoruz.",
      en: "What is built, when it is delivered and what it costs, written on one page.",
    },
    we: [
      {
        tr: "Konuşmadan çıkan ihtiyaca göre Vitrin, Randevu ya da Otomasyon paketinden birini öneririz.",
        en: "From the conversation we suggest Showcase, Appointments or Automation.",
      },
      {
        tr: "Tek sayfalık kapsam sözleşmesini hazırlarız; sonradan sürpriz kalem eklemeyiz.",
        en: "We prepare a one-page scope; nothing is added later.",
      },
      {
        tr: "Kurulum bedeli iki parçada ödenir: yarısı başlangıçta, yarısı teslimde. Aylık bakım taahhütsüzdür.",
        en: "Setup is paid in two parts: half up front, half on delivery. The care plan has no lock-in.",
      },
    ],
    you: [
      { tr: "Kapsamı okuyup onaylaman ya da değiştirmek istediğin yeri söylemen.", en: "Read and approve the scope, or tell us what to change." },
      { tr: "Hangi alan adını kullanacağına karar vermen.", en: "Decide which domain name to use." },
    ],
    duration: { tr: "1–2 gün", en: "1–2 days" },
  },
  {
    id: "kurulum",
    title: { tr: "Kurulum ve test", en: "Build and test" },
    summary: {
      tr: "Siteyi ve seçtiysen WhatsApp temsilcisini kuruyor, yayına almadan önce senin gerçek sorularınla deniyoruz.",
      en: "We build the site and, if chosen, the WhatsApp agent, and test it with your real questions before launch.",
    },
    we: [
      {
        tr: "İlk hafta metin, fotoğraf ve hizmet bilgilerini topluyoruz; eski site varsa içeriği taşıyoruz, yeni site hazır olana kadar eskisi yayında kalır.",
        en: "Week one is for gathering copy, photos and service details; an existing site's content is carried over and the old site stays live until the new one is ready.",
      },
      {
        tr: "Yapay zekâ temsilciyi işletmenin gerçek soruları ve cevaplarıyla deneriz. Emin olmadığı konuyu uydurmaz, sana devreder.",
        en: "We test the AI agent with your real questions and answers. It does not invent what it is unsure of; it hands over to you.",
      },
      {
        tr: "Her konuşmayı panelden okuyabilirsin. Revizyon turları pakete göre 1, 2 ya da 3'tür.",
        en: "You can read every conversation in the panel. Revision rounds are 1, 2 or 3 depending on the package.",
      },
    ],
    you: [
      { tr: "Fotoğraf, metin ve hizmet listesi; elinde yoksa birlikte netleştiririz.", en: "Photos, copy and a service list; if you lack them we work them out together." },
      { tr: "Test sürümünü gözden geçirip yayın onayını vermen.", en: "Review the test version and give the go-ahead to launch." },
    ],
    duration: { tr: "Pakete göre aşağıdaki süreler", en: "Per package, see the times below" },
  },
  {
    id: "bakim",
    title: { tr: "Bakım", en: "Care" },
    summary: {
      tr: "Yayından sonra güncelleme, yedek ve destek bizde; site ve alan adı her zaman senin.",
      en: "After launch, updates, backups and support are ours; the site and domain always stay yours.",
    },
    we: [
      {
        tr: "Teslimden sonra 14 gün boyunca hata düzeltmelerini ek tutar istemeden yaparız.",
        en: "For 14 days after delivery we fix bugs at no extra charge.",
      },
      {
        tr: "Randevu ve Otomasyon paketlerinde aylık performans özeti çıkarır; Otomasyon'da strateji görüşmesi yaparız.",
        en: "Appointments and Automation get a monthly performance summary; Automation adds a strategy call.",
      },
      {
        tr: "Bakımı bıraktığında güncelleme, yedek ve destek durur; site çalışmaya devam eder.",
        en: "If you stop the care plan, updates, backups and support stop; the site keeps running.",
      },
    ],
    you: [
      { tr: "Yeni hizmet, saat ya da duyuru olduğunda bize haber vermen.", en: "Tell us when services, hours or announcements change." },
      { tr: "İstediğin ay bakımı bırakma hakkın var.", en: "You may stop the care plan in any month." },
    ],
    duration: { tr: "Aylık, taahhütsüz", en: "Monthly, no lock-in" },
  },
];

/** Teslim süreleri doğrudan config/pricing.ts'ten gelir; burada kopyalanmaz. */
export const SUREC_DELIVERY = PLANS.map((p) => ({ id: p.id, name: p.name, delivery: p.delivery }));
