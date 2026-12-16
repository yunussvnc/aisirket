import type { ExampleKey } from "@/config/scenes";
import type { PlanId, LocalizedText } from "@/config/pricing";
import type { ServiceDemoSlug } from "@/content/demos/types";

export const SEKTORLER_META = {
  title: "Sektörler",
  description:
    "Kafe, restoran, butik otel, pilates, diş kliniği, mimarlık, kuaför, veteriner ve genel klinik: her sektör için kurgu örnek site, ilgili hizmet demoları ve önerilen paket.",
};

export const SEKTORLER_PAGE = {
  eyebrow: { tr: "Sektörler", en: "Sectors" },
  title: { tr: "Sektörünüzün müşterisi nasıl yazıyor, ona göre kuruyoruz.", en: "We build around how your sector's customers write." },
  lead: {
    tr: "Her kartta o sektör için hazırladığımız kurgu örnek site, ilgili hizmet demoları ve çoğu zaman işe yarayan paket var. Hepsi simülasyondur; gerçek işletme ya da müşteri değildir.",
    en: "Each card shows the fictional sample site for that sector, related service demos and the package that usually fits. All are simulations, not real businesses or customers.",
  },
  needLabel: { tr: "Tipik ihtiyaç", en: "Typical need" },
  flowLabel: { tr: "Önerdiğimiz akış", en: "Suggested flow" },
  demoLabel: { tr: "Örnek site", en: "Sample site" },
  servicesLabel: { tr: "İlgili hizmet demoları", en: "Related service demos" },
  planLabel: { tr: "Genelde uyan paket", en: "Usually fits" },
  openDemo: { tr: "Örnek siteyi açın", en: "Open the sample site" },
  allExamples: { tr: "Tüm örnekleri görün", en: "See all examples" },
  note: {
    tr: "Örnek siteler kurgu markalarla hazırlanmıştır; fotoğraflar temsili stok görsellerdir. Listede olmayan bir sektör için de baştan tasarım yaparız.",
    en: "Sample sites use fictional brands; photos are representative stock. For a sector not listed we design from scratch.",
  },
  ctaTitle: { tr: "Sektörünüz listede yoksa da yazın.", en: "Not on the list? Write anyway." },
  cta: { tr: "Projenizi konuşalım", en: "Discuss your project" },
} as const;

export interface SectorEntry {
  key: ExampleKey;
  demo: string;
  need: LocalizedText;
  flow: LocalizedText;
  services: ServiceDemoSlug[];
  plan: PlanId;
}

/** Demo ve hizmet bağlantıları yalnızca repoda var olan sayfalara gider. */
export const SECTOR_ENTRIES: SectorEntry[] = [
  {
    key: "kafe",
    demo: "sektor-kafe",
    need: { tr: "Menüyü ve atmosferi göstermek, masa ya da etkinlik talebini kaçırmamak.", en: "Show the menu and mood, and not miss table or event requests." },
    flow: { tr: "Menü vitrini, hızlı talep formu ve sık sorulara cevap veren WhatsApp temsilcisi.", en: "Menu showcase, a quick request form and a WhatsApp agent for common questions." },
    services: ["whatsapp-temsilci", "sosyal-medya"],
    plan: "randevu",
  },
  {
    key: "restoran",
    demo: "sektor-restoran",
    need: { tr: "Rezervasyon taleplerini düzenli toplamak ve mevsim menüsünü öne çıkarmak.", en: "Collect reservation requests tidily and feature the seasonal menu." },
    flow: { tr: "Menü sayfası, rezervasyon talebi ve gelen talepleri sıralayan müşteri kaydı.", en: "Menu page, reservation request and a customer record that lines requests up." },
    services: ["crm", "whatsapp-temsilci"],
    plan: "randevu",
  },
  {
    key: "otel",
    demo: "sektor-butik-otel",
    need: { tr: "Odaları sakin bir dille anlatmak ve doğrudan talep almak.", en: "Present rooms calmly and take direct requests." },
    flow: { tr: "Oda vitrini, Türkçe ve İngilizce metin ve mesajlara hızlı dönen temsilci.", en: "Room showcase, Turkish and English copy and an agent that answers messages quickly." },
    services: ["instagram-dm", "whatsapp-temsilci"],
    plan: "otomasyon",
  },
  {
    key: "pilates",
    demo: "sektor-pilates",
    need: { tr: "Ders programını göstermek ve deneme dersi talebini toplamak.", en: "Show the class schedule and collect trial class requests." },
    flow: { tr: "Program sayfası, randevu defteri ve Instagram'dan gelen soruları karşılayan akış.", en: "Schedule page, appointment book and a flow that handles Instagram questions." },
    services: ["randevu", "instagram-dm"],
    plan: "randevu",
  },
  {
    key: "klinik",
    demo: "sektor-dis-klinigi",
    need: { tr: "İlk muayene randevusunu kolaylaştırmak ve süreci açıkça anlatmak.", en: "Make the first appointment easy and explain the process openly." },
    flow: { tr: "Süreç anlatımı, randevu akışı ve otomatik hatırlatma. Tıbbi tavsiye vermeyen, devreden bir temsilci.", en: "Process explainer, booking flow and automatic reminders, with an agent that gives no medical advice and hands over." },
    services: ["randevu", "cagri-merkezi"],
    plan: "randevu",
  },
  {
    key: "mimarlik",
    demo: "sektor-mimarlik",
    need: { tr: "Yaklaşımı ve malzeme dilini anlatmak, keşif görüşmesi talebi almak.", en: "Explain the approach and material language, and take site-visit requests." },
    flow: { tr: "Proje yaklaşımı sayfaları ve talepleri görev olarak izleyen iş akışı.", en: "Project approach pages and a workflow that tracks requests as tasks." },
    services: ["is-surecleri", "ai-ajanlar"],
    plan: "vitrin",
  },
  {
    key: "kuafor",
    demo: "sektor-kuafor-guzellik",
    need: { tr: "Hizmetleri göstermek, randevuyu telefondan kurtarmak.", en: "Show services and take bookings off the phone." },
    flow: { tr: "Hizmet vitrini, randevu defteri ve kaçırılan mesajı geri kazanan temsilci.", en: "Service showcase, appointment book and an agent that recovers missed messages." },
    services: ["randevu", "instagram-dm"],
    plan: "randevu",
  },
  {
    key: "veteriner",
    demo: "sektor-veteriner",
    need: { tr: "Muayene ve aşı takvimi taleplerini evcil hayvan türüne göre toplamak.", en: "Collect exam and vaccine-schedule requests by pet type." },
    flow: { tr: "Tür seçimli talep formu, hatırlatma ve devredilen acil sorular.", en: "A request form with pet type, reminders and urgent questions handed over to you." },
    services: ["randevu", "whatsapp-temsilci"],
    plan: "randevu",
  },
  {
    key: "genelKlinik",
    demo: "sektor-klinik",
    need: { tr: "Birden çok branşı tek yerde anlatmak ve doğru bölüme yönlendirmek.", en: "Present several departments in one place and route to the right one." },
    flow: { tr: "Branş sayfaları, çağrıyı ve mesajı doğru birime yönlendiren akış.", en: "Department pages and a flow that routes calls and messages to the right unit." },
    services: ["cagri-merkezi", "randevu"],
    plan: "otomasyon",
  },
];

export const SERVICE_LABELS: Record<ServiceDemoSlug, LocalizedText> = {
  "whatsapp-temsilci": { tr: "WhatsApp temsilci", en: "WhatsApp agent" },
  "instagram-dm": { tr: "Instagram DM", en: "Instagram DM" },
  randevu: { tr: "Randevu", en: "Appointments" },
  crm: { tr: "CRM", en: "CRM" },
  "sosyal-medya": { tr: "Sosyal medya", en: "Social media" },
  "is-surecleri": { tr: "İş süreçleri", en: "Business processes" },
  "ai-ajanlar": { tr: "AI ajanlar", en: "AI agents" },
  "cagri-merkezi": { tr: "Çağrı merkezi", en: "Call centre" },
  "fabrika-b2b": { tr: "Fabrika B2B", en: "Factory B2B" },
  "musteri-bulma": { tr: "Müşteri bulma", en: "Lead finding" },
  "reklam-yonetimi": { tr: "Reklam yönetimi", en: "Ad management" },
  "icerik-uretimi": { tr: "İçerik üretimi", en: "Content production" },
  "yazilim-ajani": { tr: "Yazılım ajanı", en: "Software agent" },
  "marka-danismani": { tr: "Marka danışmanı", en: "Brand advisor" },
  "ar-ge": { tr: "Ar-Ge", en: "R&D" },
  "erp-panel": { tr: "ERP paneli", en: "ERP panel" },
  "ajan-ekibi": { tr: "Ajan ekibi", en: "Agent team" },
};
