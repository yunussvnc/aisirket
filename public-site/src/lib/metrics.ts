import { appendFile, mkdir, readFile } from "node:fs/promises";
import path from "node:path";

/**
 * Basit, çerezsiz olay kaydı.
 *
 * Veri container içindeki `data/events.jsonl` dosyasına eklenir (üretimde kalıcı
 * Docker volume). Kişisel veri tutulmaz: IP, user-agent ve çerez yoktur; yalnız
 * olay türü, sayfa yolu, paket kimliği, rastgele oturum kimliği, trafik kaynağı
 * kategorisi (`ref`) ve cihaz sınıfı (`dev`) yazılır. Kaynak ve cihaz kategorileri
 * tarayıcıda hesaplanır; ham referrer adresi veya ekran boyutu saklanmaz.
 */
const FILE = process.env.METRICS_FILE ?? path.join(process.cwd(), "data", "events.jsonl");
/** İletişim formu talepleri ayrı dosyada tutulur; genel olay akışına kişisel veri karışmaz. */
const LEAD_FILE = path.join(path.dirname(FILE), "leads.jsonl");

export type MetricType = "pv" | "cta" | "wa" | "lead";

export const METRIC_SOURCES = ["direct", "google", "instagram", "whatsapp", "facebook", "other"] as const;
export type MetricSource = (typeof METRIC_SOURCES)[number];

export const METRIC_DEVICES = ["mobile", "tablet", "desktop"] as const;
export type MetricDevice = (typeof METRIC_DEVICES)[number];

export interface MetricEvent {
  t: MetricType;
  p?: string;
  plan?: string;
  s?: string;
  ref?: string;
  dev?: string;
  ts: string;
}

export async function recordEvent(event: MetricEvent): Promise<void> {
  await mkdir(path.dirname(FILE), { recursive: true });
  await appendFile(FILE, `${JSON.stringify(event)}\n`, "utf8");
}

export async function readEvents(): Promise<MetricEvent[]> {
  try {
    const raw = await readFile(FILE, "utf8");
    const out: MetricEvent[] = [];
    for (const line of raw.split("\n")) {
      if (!line.trim()) continue;
      try {
        out.push(JSON.parse(line) as MetricEvent);
      } catch {
        // Bozuk satırı atla; kayıt akışını kesme.
      }
    }
    return out;
  } catch {
    return [];
  }
}

export interface SiteLead {
  id: string;
  name: string;
  email: string;
  company: string;
  topic: string;
  plan: string;
  message: string;
  ts: string;
}

/**
 * Form başarıyla doğrulandıktan sonra çağrılır. `id` istemciden gelmez; tekrar
 * gönderimlerde aynı aday/e-posta için aynı kimlik üretilir (içe aktarmada tekil).
 */
export async function recordLead(
  lead: Omit<SiteLead, "id" | "ts"> & { id?: string; ts?: string },
): Promise<SiteLead> {
  const ts = lead.ts ?? new Date().toISOString();
  const seed = `${lead.email.trim().toLowerCase()}|${lead.topic}`;
  // Node 18+ crypto.globalThis; tarayıcı tarafında bu modül sunucuda çalışır.
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(seed));
  const fingerprint = Array.from(new Uint8Array(digest))
    .slice(0, 12)
    .map((byte) => byte.toString(16).padStart(2, "0"))
    .join("");
  const entry: SiteLead = {
    id: lead.id ?? `site-${fingerprint}`,
    name: lead.name,
    email: lead.email,
    company: lead.company,
    topic: lead.topic,
    plan: lead.plan,
    message: lead.message,
    ts,
  };
  await mkdir(path.dirname(LEAD_FILE), { recursive: true });
  await appendFile(LEAD_FILE, `${JSON.stringify(entry)}\n`, "utf8");
  return entry;
}

export async function readLeads(): Promise<SiteLead[]> {
  try {
    const raw = await readFile(LEAD_FILE, "utf8");
    const out: SiteLead[] = [];
    for (const line of raw.split("\n")) {
      if (!line.trim()) continue;
      try {
        out.push(JSON.parse(line) as SiteLead);
      } catch {
        // Bozuk satırı atla; diğer kayıtları etkilemesin.
      }
    }
    return out;
  } catch {
    return [];
  }
}

export interface SourceRow {
  source: MetricSource | "unknown";
  views: number;
  clicks: number;
}

export interface DeviceRow {
  device: MetricDevice | "unknown";
  views: number;
}

export interface MetricsSummary {
  generatedAt: string;
  windowDays: number;
  total: { pageviews: number; sessions: number; cta: number; whatsapp: number; leads: number };
  topPages: { path: string; views: number }[];
  plans: { plan: string; clicks: number }[];
  daily: { date: string; pageviews: number; cta: number; whatsapp: number; leads: number }[];
  sources: SourceRow[];
  devices: DeviceRow[];
  hours: { hour: number; views: number }[];
}

/** Rapor gün ve saatleri Türkiye saatine (UTC+3, yaz saati yok) göre gruplanır. */
const ISTANBUL_OFFSET_MS = 3 * 60 * 60 * 1000;
const SOURCE_SET = new Set<string>(METRIC_SOURCES);
const DEVICE_SET = new Set<string>(METRIC_DEVICES);

function dayKey(ms: number): string {
  return new Date(ms + ISTANBUL_OFFSET_MS).toISOString().slice(0, 10);
}

function dayRange(startKey: string, endKey: string): string[] {
  const out: string[] = [];
  const end = Date.parse(`${endKey}T00:00:00Z`);
  for (let cursor = Date.parse(`${startKey}T00:00:00Z`); cursor <= end; cursor += 86_400_000) {
    out.push(new Date(cursor).toISOString().slice(0, 10));
  }
  return out;
}

function normalizeSource(value: string | undefined): MetricSource | "unknown" {
  return value && SOURCE_SET.has(value) ? (value as MetricSource) : "unknown";
}

function normalizeDevice(value: string | undefined): MetricDevice | "unknown" {
  return value && DEVICE_SET.has(value) ? (value as MetricDevice) : "unknown";
}

export function summarize(events: MetricEvent[], windowDays: number, now = new Date()): MetricsSummary {
  const since = new Date(now.getTime() - windowDays * 86_400_000);
  const recent = events.filter((event) => {
    const ts = Date.parse(event.ts);
    return Number.isFinite(ts) && ts >= since.getTime();
  });

  const pageCounts = new Map<string, number>();
  const planCounts = new Map<string, number>();
  const days = new Map<string, { pageviews: number; cta: number; whatsapp: number; leads: number }>();
  const sourceCounts = new Map<string, { views: number; clicks: number }>();
  const deviceCounts = new Map<string, number>();
  const hourCounts = new Array<number>(24).fill(0);
  const sessionIds = new Set<string>();
  const total = { pageviews: 0, sessions: 0, cta: 0, whatsapp: 0, leads: 0 };

  recent.forEach((event, index) => {
    const ms = Date.parse(event.ts);
    const day = dayKey(ms);
    const bucket = days.get(day) ?? { pageviews: 0, cta: 0, whatsapp: 0, leads: 0 };
    const source = normalizeSource(event.ref);

    if (event.t === "pv") {
      total.pageviews += 1;
      bucket.pageviews += 1;
      sessionIds.add(event.s ?? `anon-${index}`);
      if (event.p) pageCounts.set(event.p, (pageCounts.get(event.p) ?? 0) + 1);
      hourCounts[new Date(ms + ISTANBUL_OFFSET_MS).getUTCHours()] += 1;
      const device = normalizeDevice(event.dev);
      deviceCounts.set(device, (deviceCounts.get(device) ?? 0) + 1);
      const row = sourceCounts.get(source) ?? { views: 0, clicks: 0 };
      row.views += 1;
      sourceCounts.set(source, row);
    } else if (event.t === "cta") {
      total.cta += 1;
      bucket.cta += 1;
      if (event.plan) planCounts.set(event.plan, (planCounts.get(event.plan) ?? 0) + 1);
      const row = sourceCounts.get(source) ?? { views: 0, clicks: 0 };
      row.clicks += 1;
      sourceCounts.set(source, row);
    } else if (event.t === "wa") {
      total.whatsapp += 1;
      bucket.whatsapp += 1;
      if (event.plan) planCounts.set(event.plan, (planCounts.get(event.plan) ?? 0) + 1);
      const row = sourceCounts.get(source) ?? { views: 0, clicks: 0 };
      row.clicks += 1;
      sourceCounts.set(source, row);
    } else if (event.t === "lead") {
      total.leads += 1;
      bucket.leads += 1;
    }

    days.set(day, bucket);
  });

  total.sessions = sessionIds.size;

  const dayOrder = dayRange(dayKey(since.getTime()), dayKey(now.getTime()));
  const daily = dayOrder.map((date) => ({
    date,
    ...(days.get(date) ?? { pageviews: 0, cta: 0, whatsapp: 0, leads: 0 }),
  }));
  for (const [date, value] of days) {
    if (!dayOrder.includes(date)) daily.push({ date, ...value });
  }
  daily.sort((a, b) => a.date.localeCompare(b.date));

  const sourceOrder = [...METRIC_SOURCES, "unknown"];
  const sources: SourceRow[] = [...sourceCounts.entries()]
    .map(([source, row]) => ({ source: source as MetricSource | "unknown", views: row.views, clicks: row.clicks }))
    .sort((a, b) => b.views - a.views || sourceOrder.indexOf(a.source) - sourceOrder.indexOf(b.source));

  const deviceOrder = [...METRIC_DEVICES, "unknown"];
  const devices: DeviceRow[] = [...deviceCounts.entries()]
    .map(([device, views]) => ({ device: device as MetricDevice | "unknown", views }))
    .sort((a, b) => deviceOrder.indexOf(a.device) - deviceOrder.indexOf(b.device));

  return {
    generatedAt: now.toISOString(),
    windowDays,
    total,
    topPages: [...pageCounts.entries()]
      .map(([path_, views]) => ({ path: path_, views }))
      .sort((a, b) => b.views - a.views)
      .slice(0, 12),
    plans: [...planCounts.entries()]
      .map(([plan, clicks]) => ({ plan, clicks }))
      .sort((a, b) => b.clicks - a.clicks),
    daily,
    sources,
    devices,
    hours: hourCounts.map((views, hour) => ({ hour, views })),
  };
}
