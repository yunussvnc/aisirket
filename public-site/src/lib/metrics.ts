import { appendFile, mkdir, readFile } from "node:fs/promises";
import path from "node:path";

/**
 * Basit, çerezsiz olay kaydı.
 *
 * Veri container içindeki `data/events.jsonl` dosyasına eklenir (üretimde kalıcı
 * Docker volume). Kişisel veri tutulmaz: IP, user-agent ve çerez yoktur; yalnız
 * olay türü, sayfa yolu, paket kimliği ve rastgele oturum kimliği yazılır.
 */
const FILE = process.env.METRICS_FILE ?? path.join(process.cwd(), "data", "events.jsonl");

export type MetricType = "pv" | "cta" | "wa" | "lead";

export interface MetricEvent {
  t: MetricType;
  p?: string;
  plan?: string;
  s?: string;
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

export interface MetricsSummary {
  generatedAt: string;
  windowDays: number;
  total: { pageviews: number; cta: number; whatsapp: number; leads: number };
  topPages: { path: string; views: number }[];
  plans: { plan: string; clicks: number }[];
  daily: { date: string; pageviews: number; cta: number; whatsapp: number; leads: number }[];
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
  const total = { pageviews: 0, cta: 0, whatsapp: 0, leads: 0 };

  for (const event of recent) {
    const day = event.ts.slice(0, 10);
    const bucket = days.get(day) ?? { pageviews: 0, cta: 0, whatsapp: 0, leads: 0 };

    if (event.t === "pv") {
      total.pageviews += 1;
      bucket.pageviews += 1;
      if (event.p) pageCounts.set(event.p, (pageCounts.get(event.p) ?? 0) + 1);
    } else if (event.t === "cta") {
      total.cta += 1;
      bucket.cta += 1;
      if (event.plan) planCounts.set(event.plan, (planCounts.get(event.plan) ?? 0) + 1);
    } else if (event.t === "wa") {
      total.whatsapp += 1;
      bucket.whatsapp += 1;
      if (event.plan) planCounts.set(event.plan, (planCounts.get(event.plan) ?? 0) + 1);
    } else if (event.t === "lead") {
      total.leads += 1;
      bucket.leads += 1;
    }

    days.set(day, bucket);
  }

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
    daily: [...days.entries()]
      .map(([date, value]) => ({ date, ...value }))
      .sort((a, b) => a.date.localeCompare(b.date)),
  };
}
