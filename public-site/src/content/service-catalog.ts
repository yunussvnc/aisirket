import type { ServiceDemoSlug } from "./demos/types";

/** Sözlükteki hizmet anahtarları (t.services.items). */
export type ServiceKey =
  | "factory"
  | "whatsapp"
  | "instagram"
  | "callcenter"
  | "crm"
  | "appointments"
  | "web"
  | "social"
  | "process"
  | "agents"
  | "leadfinder"
  | "ads"
  | "content"
  | "devagent"
  | "brand"
  | "rnd"
  | "erp"
  | "team";

export type ServiceGroupId = "sales" | "ops" | "brand" | "agents";

export interface Bilingual {
  tr: string;
  en: string;
}

/** Demo slug → sözlük anahtarı. Tek kaynak: ana sayfa, hizmetler ve /bul bunu kullanır. */
export const SLUG_TO_KEY: Record<ServiceDemoSlug, ServiceKey> = {
  "whatsapp-temsilci": "whatsapp",
  "instagram-dm": "instagram",
  randevu: "appointments",
  crm: "crm",
  "sosyal-medya": "social",
  "is-surecleri": "process",
  "ai-ajanlar": "agents",
  "cagri-merkezi": "callcenter",
  "fabrika-b2b": "factory",
  "musteri-bulma": "leadfinder",
  "reklam-yonetimi": "ads",
  "icerik-uretimi": "content",
  "yazilim-ajani": "devagent",
  "marka-danismani": "brand",
  "ar-ge": "rnd",
  "erp-panel": "erp",
  "ajan-ekibi": "team",
};

export const KEY_TO_SLUG = Object.fromEntries(
  Object.entries(SLUG_TO_KEY).map(([slug, key]) => [key, slug]),
) as Partial<Record<ServiceKey, ServiceDemoSlug>>;

export const SERVICE_GROUPS: {
  id: ServiceGroupId;
  title: Bilingual;
  lead: Bilingual;
  keys: ServiceKey[];
}[] = [
  {
    id: "sales",
    title: { tr: "Satış ve müşteri", en: "Sales and customers" },
    lead: {
      tr: "Müşteriyi bulan, mesajına yanıt hazırlayan ve kaydını tutan sistemler.",
      en: "Systems that find customers, prepare replies and keep the records.",
    },
    keys: ["web", "whatsapp", "instagram", "callcenter", "crm", "leadfinder", "factory"],
  },
  {
    id: "ops",
    title: { tr: "Operasyon", en: "Operations" },
    lead: {
      tr: "Randevu, sipariş, stok ve ofis işlerini tek düzene bağlayan akışlar.",
      en: "Flows that tie appointments, orders, stock and office work into one routine.",
    },
    keys: ["appointments", "process", "erp"],
  },
  {
    id: "brand",
    title: { tr: "İçerik ve marka", en: "Content and brand" },
    lead: {
      tr: "Markanın sesini taslaklara döken; yayını sizin onayınıza bırakan hatlar.",
      en: "Pipelines that turn your brand voice into drafts and leave publishing to your approval.",
    },
    keys: ["social", "content", "ads", "brand"],
  },
  {
    id: "agents",
    title: { tr: "Ajan sistemleri", en: "Agent systems" },
    lead: {
      tr: "Belirli bir görevi üstlenen ya da birlikte çalışan yapay zekâ ajanları.",
      en: "AI agents that take on one task or work together as a team.",
    },
    keys: ["agents", "team", "devagent", "rnd"],
  },
];
