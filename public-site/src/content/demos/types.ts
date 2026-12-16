/**
 * Shared schema for ButikAI service showcase simulations (SERVICE-DEMOS-01).
 *
 * All copy lives in each scenario file as `{ tr, en }` so parallel Phase 1
 * agents never collide on `dictionaries.ts`.
 *
 * Recommended pattern mapping per service (8 services, 6 fictional brands):
 * - whatsapp-temsilci (Tane Kahve)  : `chat` + handoff card + optional LeadCard
 * - instagram-dm      (Denge Stüdyo): `chat` + live `LeadCard` in side panel
 * - randevu           (Kuzey Diş)   : `chat` (booking/reminder/cancel) + `LeadCard` / `SummaryCard`
 * - crm               (Lodos Mutfak): `board` (draggable & button-movable cards) + live `LeadCard`
 * - sosyal-medya      (Kıyı Evleri) : `steps` or `board` (weekly calendar / drafts / comments) + `SummaryCard`
 * - is-surecleri      (Çizgi & Taş) : `steps` (sequential run with step outputs) + `SummaryCard`
 * - ai-ajanlar        (Çizgi & Taş) : `steps` (goal, rules, step outputs) + `SummaryCard`
 * - cagri-merkezi     (Kuzey Diş)   : `chat` (transcript mode, no audio) + routing `SummaryCard`
 */

export const SERVICE_DEMO_SLUGS = [
  "whatsapp-temsilci",
  "instagram-dm",
  "randevu",
  "crm",
  "sosyal-medya",
  "is-surecleri",
  "ai-ajanlar",
  "cagri-merkezi",
  "fabrika-b2b",
  "musteri-bulma",
  "reklam-yonetimi",
  "icerik-uretimi",
  "yazilim-ajani",
  "marka-danismani",
  "ar-ge",
  "erp-panel",
  "ajan-ekibi",
] as const;

export type ServiceDemoSlug = (typeof SERVICE_DEMO_SLUGS)[number];

export type ServiceDemoPattern = "chat" | "steps" | "board";

export interface LocalizedText {
  tr: string;
  en: string;
}

export interface LeadField {
  label: LocalizedText;
  value: LocalizedText;
}

export interface LeadCardData {
  title: LocalizedText;
  status?: LocalizedText;
  channel?: LocalizedText;
  fields: LeadField[];
  note?: LocalizedText;
}

export interface SummaryCardData {
  eyebrow?: LocalizedText;
  title: LocalizedText;
  body: LocalizedText;
  tags?: LocalizedText[];
  nextAction?: LocalizedText;
}

export interface HandoffCardData {
  title: LocalizedText;
  department: LocalizedText;
  reason: LocalizedText;
  summary: LocalizedText;
}

export interface ChatMessage {
  id: string;
  sender: "customer" | "assistant" | "system";
  text: LocalizedText;
  time?: string;
  handoff?: HandoffCardData;
  /** Yapay zekâ ile üretilmiş cevap (arayüzde etiketlenir). */
  ai?: boolean;
}

export interface ChatPreset {
  id: string;
  label: LocalizedText;
  userText: LocalizedText;
  replies: ChatMessage[];
  leadUpdate?: LeadCardData;
  summaryUpdate?: SummaryCardData;
}

export interface KeywordRule {
  id: string;
  keywords: string[];
  replies: ChatMessage[];
  leadUpdate?: LeadCardData;
  summaryUpdate?: SummaryCardData;
}

export interface ChatScenarioConfig {
  channelLabel: LocalizedText;
  assistantName: LocalizedText;
  /** Optional "transcript" hint for voice-call text simulation (no audio). */
  mode?: "messaging" | "transcript";
  initialMessages: ChatMessage[];
  presets: ChatPreset[];
  keywordRules: KeywordRule[];
  fallbackReply: LocalizedText;
  inputPlaceholder?: LocalizedText;
}

export interface WorkflowStep {
  id: string;
  title: LocalizedText;
  detail: LocalizedText;
  outputLabel?: LocalizedText;
  output: LocalizedText;
  leadUpdate?: LeadCardData;
  summaryUpdate?: SummaryCardData;
}

export interface StepsScenarioConfig {
  runLabel: LocalizedText;
  resetLabel?: LocalizedText;
  contextTitle?: LocalizedText;
  contextItems?: LocalizedText[];
  steps: WorkflowStep[];
}

export interface BoardStage {
  id: string;
  title: LocalizedText;
}

export interface BoardCard {
  id: string;
  stageId: string;
  title: LocalizedText;
  subtitle: LocalizedText;
  channel: LocalizedText;
  lead?: LeadCardData;
}

export interface BoardScenarioConfig {
  stages: BoardStage[];
  cards: BoardCard[];
}

export interface ServiceDemoScenario {
  slug: ServiceDemoSlug;
  /** Matching key in `siteConfig` / `dictionaries.services.items`. */
  serviceKey:
    | "factory"
    | "whatsapp"
    | "instagram"
    | "appointments"
    | "crm"
    | "social"
    | "process"
    | "agents"
    | "callcenter"
    | "leadfinder"
    | "ads"
    | "content"
    | "devagent"
    | "brand"
    | "rnd"
    | "erp"
    | "team";
  pattern: ServiceDemoPattern;
  brandName: string;
  brandSector: LocalizedText;
  title: LocalizedText;
  shortDescription: LocalizedText;
  benefits: LocalizedText[];
  initialLead?: LeadCardData;
  initialSummary?: SummaryCardData;
  chat?: ChatScenarioConfig;
  steps?: StepsScenarioConfig;
  board?: BoardScenarioConfig;
}
