import type { Metadata } from "next";
import type { ReactNode } from "react";
import { Suspense } from "react";
import { connection } from "next/server";
import { notFound } from "next/navigation";
import { Monitor, Smartphone, Tablet } from "lucide-react";
import { readEvents, summarize } from "@/lib/metrics";
import type { DeviceRow, MetricsSummary, SourceRow } from "@/lib/metrics";

export const metadata: Metadata = {
  title: "Site trafiği",
  robots: { index: false, follow: false, nocache: true },
};

const WINDOWS = [
  { days: 1, label: "Bugün" },
  { days: 7, label: "7 gün" },
  { days: 30, label: "30 gün" },
] as const;

const SOURCE_LABELS: Record<string, string> = {
  google: "Google / arama",
  instagram: "Instagram",
  whatsapp: "WhatsApp",
  facebook: "Facebook",
  direct: "Direkt giriş",
  other: "Diğer siteler",
  unknown: "Bilinmiyor (eski kayıt)",
};

const SOURCE_COLORS: Record<string, string> = {
  google: "#f0a57a",
  instagram: "#d79f93",
  whatsapp: "#8bd3c7",
  facebook: "#e6c26e",
  direct: "#9a8cff",
  other: "#7fb3f0",
  unknown: "#8a8178",
};

const DEVICE_LABELS: Record<string, string> = {
  mobile: "Mobil",
  tablet: "Tablet",
  desktop: "Masaüstü",
  unknown: "Bilinmiyor",
};

const DEVICE_COLORS: Record<string, string> = {
  mobile: "#f0a57a",
  tablet: "#e6c26e",
  desktop: "#8bd3c7",
  unknown: "#8a8178",
};

function pct(part: number, whole: number): number {
  return whole > 0 ? Math.round((part / whole) * 100) : 0;
}

function shortDate(date: string): string {
  return `${date.slice(8, 10)}.${date.slice(5, 7)}`;
}

/** Grafik üst sınırını okunaklı bir sayıya yuvarla (1, 2, 5 × 10^n). */
function niceMax(value: number): number {
  if (value <= 4) return Math.max(1, value);
  const magnitude = 10 ** Math.floor(Math.log10(value));
  const scaled = value / magnitude;
  const step = scaled <= 1 ? 1 : scaled <= 2 ? 2 : scaled <= 5 ? 5 : 10;
  return Math.round(step * magnitude);
}

function StatCard({ label, value, hint }: { label: string; value: number; hint: string }) {
  return (
    <div data-kpi className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-4">
      <p className="text-[10px] font-semibold tracking-[0.12em] text-[var(--ink-faint)] uppercase">{label}</p>
      <p className="mt-1.5 text-3xl font-semibold tabular-nums text-[var(--ink)]">{value.toLocaleString("tr-TR")}</p>
      <p className="mt-1 text-[11px] text-[var(--ink-faint)]">{hint}</p>
    </div>
  );
}

function DailyChart({ daily }: { daily: MetricsSummary["daily"] }) {
  const W = 720;
  const H = 240;
  const padL = 40;
  const padR = 16;
  const padT = 18;
  const padB = 30;
  const innerW = W - padL - padR;
  const innerH = H - padT - padB;
  const maxRaw = Math.max(1, ...daily.map((d) => Math.max(d.pageviews, d.cta + d.whatsapp)));
  const maxV = niceMax(maxRaw);
  const n = daily.length;
  const x = (i: number) => (n <= 1 ? padL + innerW / 2 : padL + (innerW * i) / (n - 1));
  const y = (v: number) => padT + innerH * (1 - v / maxV);
  const baseY = padT + innerH;
  const line = (get: (d: MetricsSummary["daily"][number]) => number) =>
    daily.map((d, i) => `${i === 0 ? "M" : "L"}${x(i).toFixed(1)} ${y(get(d)).toFixed(1)}`).join(" ");
  const area = `${line((d) => d.pageviews)} L${x(n - 1).toFixed(1)} ${baseY} L${x(0).toFixed(1)} ${baseY} Z`;
  const labelEvery = Math.max(1, Math.ceil(n / 7));

  return (
    <div data-chart="daily">
      <div className="flex flex-wrap items-center gap-4 text-[11px] text-[var(--ink-soft)]">
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full" style={{ background: "#f0a57a" }} />
          Görüntüleme
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="h-2 w-2 rounded-full" style={{ background: "#8bd3c7" }} />
          Tıklama (paket + WhatsApp)
        </span>
      </div>
      <svg
        viewBox={`0 0 ${W} ${H}`}
        className="mt-4 h-auto w-full"
        role="img"
        aria-label="Günlük görüntüleme ve tıklama grafiği"
      >
        <defs>
          <linearGradient id="dailyArea" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#f0a57a" stopOpacity="0.36" />
            <stop offset="100%" stopColor="#f0a57a" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        {[0, 0.5, 1].map((f) => (
          <g key={f}>
            <line
              x1={padL}
              x2={W - padR}
              y1={y(maxV * f)}
              y2={y(maxV * f)}
              stroke="rgba(244,239,232,0.10)"
              strokeDasharray={f === 0 ? undefined : "3 4"}
            />
            <text x={padL - 8} y={y(maxV * f) + 3} textAnchor="end" fontSize="9" fill="rgba(244,239,232,0.56)">
              {Math.round(maxV * f)}
            </text>
          </g>
        ))}
        <path d={area} fill="url(#dailyArea)" />
        <path
          d={line((d) => d.cta + d.whatsapp)}
          fill="none"
          stroke="#8bd3c7"
          strokeWidth="1.8"
          strokeLinejoin="round"
          strokeLinecap="round"
          opacity="0.9"
        />
        <path
          d={line((d) => d.pageviews)}
          fill="none"
          stroke="#f0a57a"
          strokeWidth="2.6"
          strokeLinejoin="round"
          strokeLinecap="round"
        />
        {daily.map((d, i) => {
          const clicks = d.cta + d.whatsapp;
          if (n > 14 && d.pageviews === 0 && clicks === 0) return null;
          return (
            <g key={d.date}>
              <circle
                cx={x(i)}
                cy={y(d.pageviews)}
                r={n > 14 ? 2.6 : 3.6}
                fill="#f0a57a"
                stroke="#15110f"
                strokeWidth="1.5"
              >
                <title>{`${shortDate(d.date)}: ${d.pageviews} görüntüleme · ${clicks} tıklama · ${d.leads} form`}</title>
              </circle>
              {clicks > 0 ? (
                <circle cx={x(i)} cy={y(clicks)} r="2.6" fill="#8bd3c7" stroke="#15110f" strokeWidth="1.2">
                  <title>{`${shortDate(d.date)}: ${clicks} tıklama`}</title>
                </circle>
              ) : null}
              {i % labelEvery === 0 || i === n - 1 ? (
                <text x={x(i)} y={H - 8} textAnchor="middle" fontSize="9" fill="rgba(244,239,232,0.56)">
                  {shortDate(d.date)}
                </text>
              ) : null}
            </g>
          );
        })}
      </svg>
    </div>
  );
}

function SourceDonut({ rows }: { rows: SourceRow[] }) {
  const R = 62;
  const C = 2 * Math.PI * R;
  const sum = rows.reduce((acc, row) => acc + row.views, 0) || 1;
  const segments = rows.map((row, index) => ({
    row,
    dash: (row.views / sum) * C,
    offset: rows.slice(0, index).reduce((acc, prev) => acc + (prev.views / sum) * C, 0),
  }));

  return (
    <div data-chart="sources" className="mt-4 flex flex-col items-center gap-5 sm:flex-row">
      <svg viewBox="0 0 180 180" className="h-40 w-40 shrink-0" role="img" aria-label="Trafik kaynakları dağılımı">
        <circle cx="90" cy="90" r={R} fill="none" stroke="rgba(244,239,232,0.08)" strokeWidth="22" />
        <g transform="rotate(-90 90 90)">
          {segments.map(({ row, dash, offset }) => (
            <circle
              key={row.source}
              cx="90"
              cy="90"
              r={R}
              fill="none"
              stroke={SOURCE_COLORS[row.source] ?? "#8a8178"}
              strokeWidth="22"
              strokeDasharray={`${dash} ${C - dash}`}
              strokeDashoffset={-offset}
            >
              <title>{`${SOURCE_LABELS[row.source] ?? row.source}: ${row.views} görüntüleme (%${pct(row.views, sum)})`}</title>
            </circle>
          ))}
        </g>
        <text x="90" y="86" textAnchor="middle" fontSize="26" fontWeight="600" fill="#f4efe8">
          {sum.toLocaleString("tr-TR")}
        </text>
        <text x="90" y="104" textAnchor="middle" fontSize="9" fill="rgba(244,239,232,0.56)">
          görüntüleme
        </text>
      </svg>
      <ul className="w-full min-w-0 flex-1 space-y-2.5">
        {rows.map((row) => (
          <li key={row.source} className="flex items-center gap-2.5 text-xs">
            <span
              className="h-2.5 w-2.5 shrink-0 rounded-full"
              style={{ background: SOURCE_COLORS[row.source] ?? "#8a8178" }}
            />
            <span className="min-w-0 flex-1 truncate text-slate-200">
              {SOURCE_LABELS[row.source] ?? row.source}
              {row.clicks > 0 ? (
                <span className="block text-[10px] text-[var(--ink-faint)]">{row.clicks} tıklama</span>
              ) : null}
            </span>
            <span className="tabular-nums text-[var(--ink-soft)]">{row.views}</span>
            <span className="w-10 text-right tabular-nums text-[var(--ink-faint)]">%{pct(row.views, sum)}</span>
          </li>
        ))}
      </ul>
    </div>
  );
}

const DEVICE_ICONS: Record<string, ReactNode> = {
  mobile: <Smartphone size={13} aria-hidden="true" />,
  tablet: <Tablet size={13} aria-hidden="true" />,
  desktop: <Monitor size={13} aria-hidden="true" />,
};

function DeviceBreakdown({ rows }: { rows: DeviceRow[] }) {
  const sum = rows.reduce((acc, row) => acc + row.views, 0) || 1;
  return (
    <div data-chart="devices" className="mt-5">
      <div className="flex h-3.5 w-full overflow-hidden rounded-full bg-white/8">
        {rows.map((row) => (
          <div
            key={row.device}
            title={`${DEVICE_LABELS[row.device] ?? row.device} — ${row.views} görüntüleme`}
            style={{ width: `${(row.views / sum) * 100}%`, background: DEVICE_COLORS[row.device] ?? "#8a8178" }}
          />
        ))}
      </div>
      <ul className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-3">
        {rows.map((row) => (
          <li key={row.device} className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
            <span className="flex items-center gap-1.5 text-[10px] font-semibold tracking-[0.1em] text-[var(--ink-faint)] uppercase">
              {DEVICE_ICONS[row.device]}
              {DEVICE_LABELS[row.device] ?? row.device}
            </span>
            <p className="mt-1.5 text-xl font-semibold tabular-nums text-[var(--ink)]">{row.views}</p>
            <p className="text-[11px] text-[var(--ink-faint)]">%{pct(row.views, sum)}</p>
          </li>
        ))}
      </ul>
    </div>
  );
}

function Funnel({ total }: { total: MetricsSummary["total"] }) {
  const views = Math.max(1, total.pageviews);
  const steps = [
    { label: "Sayfa görüntüleme", value: total.pageviews, color: "#f0a57a" },
    { label: "Paket tıklaması", value: total.cta, color: "#d79f93" },
    { label: "WhatsApp tıklaması", value: total.whatsapp, color: "#8bd3c7" },
    { label: "Form gönderimi", value: total.leads, color: "#e6c26e" },
  ];
  return (
    <div data-chart="funnel" className="mt-5 space-y-3">
      {steps.map((step) => (
        <div key={step.label}>
          <div className="flex items-baseline justify-between gap-3 text-xs">
            <span className="text-slate-200">{step.label}</span>
            <span className="tabular-nums text-[var(--ink-soft)]">
              {step.value} <span className="text-[var(--ink-faint)]">· %{pct(step.value, views)}</span>
            </span>
          </div>
          <div className="mt-1.5 h-2.5 overflow-hidden rounded-full bg-white/8">
            <div
              className="h-full rounded-full"
              style={{ width: `${Math.max(step.value > 0 ? 2 : 0, (step.value / views) * 100)}%`, background: step.color }}
            />
          </div>
        </div>
      ))}
    </div>
  );
}

function HourlyChart({ hours }: { hours: MetricsSummary["hours"] }) {
  const maxV = Math.max(1, ...hours.map((h) => h.views));
  return (
    <div data-chart="hours" className="mt-5">
      <div className="flex h-32 items-end gap-[3px]">
        {hours.map((h) => (
          <div key={h.hour} className="flex h-full min-w-0 flex-1 items-end">
            <div
              className="w-full rounded-t-sm"
              title={`${String(h.hour).padStart(2, "0")}:00 · ${h.views} görüntüleme`}
              style={{
                height: `${Math.max(h.views > 0 ? 6 : 2, (h.views / maxV) * 100)}%`,
                background: h.views > 0 ? "rgba(240,165,122,0.8)" : "rgba(244,239,232,0.08)",
              }}
            />
          </div>
        ))}
      </div>
      <div className="mt-1.5 flex gap-[3px] text-[9px] text-[var(--ink-faint)]">
        {hours.map((h) => (
          <span key={h.hour} className="min-w-0 flex-1 text-center">
            {h.hour % 3 === 0 ? String(h.hour).padStart(2, "0") : ""}
          </span>
        ))}
      </div>
    </div>
  );
}

function RankList({
  rows,
  empty,
}: {
  rows: { key: string; label: string; value: number; note?: string }[];
  empty: string;
}) {
  if (rows.length === 0) {
    return <p className="mt-4 text-sm text-[var(--ink-faint)]">{empty}</p>;
  }
  const max = Math.max(1, ...rows.map((row) => row.value));
  return (
    <ul className="mt-4 space-y-3">
      {rows.map((row) => (
        <li key={row.key}>
          <div className="flex items-baseline justify-between gap-3 text-xs">
            <span className="min-w-0 truncate text-slate-200">{row.label}</span>
            <span className="shrink-0 tabular-nums text-[var(--ink-soft)]">
              {row.value}
              {row.note ? <span className="ml-1.5 text-[var(--ink-faint)]">{row.note}</span> : null}
            </span>
          </div>
          <div className="mt-1.5 h-1.5 overflow-hidden rounded-full bg-white/8">
            <div
              className="h-full rounded-full bg-[var(--accent)]/70"
              style={{ width: `${Math.max(2, Math.round((row.value / max) * 100))}%` }}
            />
          </div>
        </li>
      ))}
    </ul>
  );
}

export default function TrafficPage({ searchParams }: PageProps<"/trafik">) {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <p className="text-sm text-[var(--ink-faint)]">Rapor hazırlanıyor…</p>
        </div>
      }
    >
      <TrafficReport searchParams={searchParams} />
    </Suspense>
  );
}

async function TrafficReport({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  // Rapor her istekte canlı veriden üretilir; önceden oluşturulmaz.
  await connection();
  const params = await searchParams;
  const key = typeof params.key === "string" ? params.key : "";
  const expected = process.env.METRICS_KEY?.trim();

  // Anahtar yoksa sayfa yok sayılır.
  if (!expected || key !== expected) notFound();

  const requested = Number(typeof params.gun === "string" ? params.gun : "7");
  const days = WINDOWS.some((w) => w.days === requested) ? requested : 7;

  const summary = summarize(await readEvents(), days);
  const { total, topPages, plans, daily, sources, devices, hours } = summary;

  const views = Math.max(1, total.pageviews);
  const clicks = total.cta + total.whatsapp;
  const sourceRows = sources.filter((row) => row.views > 0 || row.clicks > 0);

  const kpis = [
    { label: "Sayfa görüntüleme", value: total.pageviews, hint: "oturum başına 1" },
    { label: "Ziyaretçi oturumu", value: total.sessions, hint: "tekil sekme oturumu" },
    { label: "Paket tıklaması", value: total.cta, hint: `görüntülemenin %${pct(total.cta, views)}'i` },
    { label: "WhatsApp tıklaması", value: total.whatsapp, hint: `görüntülemenin %${pct(total.whatsapp, views)}'i` },
    { label: "Form gönderimi", value: total.leads, hint: `dönüşüm %${pct(total.leads, views)}` },
  ];

  return (
    <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 sm:py-16">
      <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">ButikAI · dahili</p>
      <h1 className="mt-3 text-[clamp(1.9rem,4.4vw,3rem)] leading-tight font-semibold text-[var(--ink)]">
        Site trafiği
      </h1>
      <p className="mt-2 text-sm text-[var(--ink-soft)]">
        Son güncelleme: {new Date(summary.generatedAt).toLocaleString("tr-TR")} · çerez kullanılmaz, IP ve kişisel
        veri kaydedilmez.
      </p>

      <nav className="mt-6 flex flex-wrap gap-2" aria-label="Dönem">
        {WINDOWS.map((w) => (
          <a
            key={w.days}
            href={`/trafik?key=${encodeURIComponent(key)}&gun=${w.days}`}
            aria-current={w.days === days ? "page" : undefined}
            className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors ${
              w.days === days
                ? "bg-[var(--ink)] text-[var(--deep)]"
                : "border border-white/15 bg-white/5 text-slate-200 hover:bg-white/10"
            }`}
          >
            {w.label}
          </a>
        ))}
      </nav>

      <section className="mt-8 grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-5">
        {kpis.map((kpi) => (
          <StatCard key={kpi.label} {...kpi} />
        ))}
      </section>

      <section className="mt-8 rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <h2 className="text-sm font-semibold text-[var(--ink)]">Günlük görüntüleme ve tıklama</h2>
          <p className="text-[11px] text-[var(--ink-faint)]">Türkiye saatiyle (TSİ) günlük toplam</p>
        </div>
        {total.pageviews === 0 && clicks === 0 ? (
          <p className="mt-4 text-sm text-[var(--ink-faint)]">Bu dönemde henüz görüntüleme yok.</p>
        ) : (
          <DailyChart daily={daily} />
        )}
      </section>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <section className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">Trafik kaynakları</h2>
          <p className="mt-1 text-[11px] text-[var(--ink-faint)]">
            Oturumun ilk giriş kaynağı: Google arama, Instagram, WhatsApp, direkt veya diğer.
          </p>
          {sourceRows.length === 0 ? (
            <p className="mt-4 text-sm text-[var(--ink-faint)]">Bu dönemde kayıt yok.</p>
          ) : (
            <SourceDonut rows={sourceRows} />
          )}
        </section>

        <section className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">Cihaz dağılımı</h2>
          <p className="mt-1 text-[11px] text-[var(--ink-faint)]">
            Ekran genişliğine göre kaba sınıf; marka/model veya ekran boyutu saklanmaz.
          </p>
          {devices.length === 0 ? (
            <p className="mt-4 text-sm text-[var(--ink-faint)]">Bu dönemde kayıt yok.</p>
          ) : (
            <DeviceBreakdown rows={devices} />
          )}
        </section>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <section className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">Dönüşüm hunisi</h2>
          <p className="mt-1 text-[11px] text-[var(--ink-faint)]">
            Görüntülemeden paket/WhatsApp tıklamasına, oradan form talebine.
          </p>
          <Funnel total={total} />
        </section>

        <section className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">Saatlik dağılım</h2>
          <p className="mt-1 text-[11px] text-[var(--ink-faint)]">Görüntülemelerin gün içindeki dağılımı (TSİ).</p>
          <HourlyChart hours={hours} />
        </section>
      </div>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <section className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">En çok görüntülenen sayfalar</h2>
          <RankList
            empty="Kayıt yok."
            rows={topPages.map((page) => ({
              key: page.path,
              label: page.path,
              value: page.views,
              note: `%${pct(page.views, views)}`,
            }))}
          />
        </section>

        <section className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">Paket ilgisi</h2>
          <p className="mt-1 text-[11px] text-[var(--ink-faint)]">CTA ve WhatsApp tıklamaları birlikte sayılır.</p>
          <RankList
            empty="Kayıt yok."
            rows={plans.map((plan) => ({
              key: plan.plan,
              label: plan.plan,
              value: plan.clicks,
              note: `%${pct(plan.clicks, Math.max(1, clicks))}`,
            }))}
          />
        </section>
      </div>

      <p className="mt-8 text-[11px] leading-relaxed text-[var(--ink-faint)]">
        Bu sayfa arama motorlarına kapalıdır ve yalnızca anahtar ile açılır. Ölçüm verisi sunucudaki kalıcı Docker
        volume içinde tutulur; IP, user-agent, çerez veya kişisel veri saklanmaz. Kaynak ve cihaz bilgisi 19 Aralık
        2026&apos;dan itibaren kaydedilir; daha eski kayıtlar &ldquo;Bilinmiyor&rdquo; olarak görünür.
      </p>
    </div>
  );
}
