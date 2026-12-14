import type { Metadata } from "next";
import { Suspense } from "react";
import { connection } from "next/server";
import { notFound } from "next/navigation";
import { readEvents, summarize } from "@/lib/metrics";

export const metadata: Metadata = {
  title: "Site trafiği",
  robots: { index: false, follow: false, nocache: true },
};

const WINDOWS = [
  { days: 1, label: "Bugün" },
  { days: 7, label: "7 gün" },
  { days: 30, label: "30 gün" },
] as const;

export default function TrafficPage({ searchParams }: PageProps<"/trafik">) {
  return (
    <Suspense
      fallback={
        <div className="mx-auto max-w-5xl px-4 py-16 sm:px-6">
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
  const { total, topPages, plans, daily } = summary;

  const maxDaily = Math.max(1, ...daily.map((d) => d.pageviews));
  const views = Math.max(1, total.pageviews);
  const ctaRate = Math.round((total.cta / views) * 100);
  const waRate = Math.round((total.whatsapp / views) * 100);
  const maxPage = Math.max(1, ...topPages.map((p) => p.views));
  const maxPlan = Math.max(1, ...plans.map((p) => p.clicks));

  const kpis = [
    { label: "Sayfa görüntüleme", value: total.pageviews, hint: "oturum başına 1" },
    { label: "Paket tıklaması", value: total.cta, hint: `görüntülemenin %${ctaRate}'i` },
    { label: "WhatsApp tıklaması", value: total.whatsapp, hint: `görüntülemenin %${waRate}'i` },
    { label: "Form gönderimi", value: total.leads, hint: "gerçek talep" },
  ];

  return (
    <div className="mx-auto max-w-5xl px-4 py-12 sm:px-6 sm:py-16">
      <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
        ButikAI · dahili
      </p>
      <h1 className="mt-3 text-[clamp(1.9rem,4.4vw,3rem)] leading-tight font-semibold text-[var(--ink)]">
        Site trafiği
      </h1>
      <p className="mt-2 text-sm text-[var(--ink-soft)]">
        Son güncelleme: {new Date(summary.generatedAt).toLocaleString("tr-TR")} · çerez kullanılmaz,
        IP kaydedilmez.
      </p>

      <nav className="mt-6 flex flex-wrap gap-2" aria-label="Dönem">
        {WINDOWS.map((w) => {
          const active = w.days === days;
          return (
            <a
              key={w.days}
              href={`/trafik?key=${encodeURIComponent(key)}&gun=${w.days}`}
              aria-current={active ? "page" : undefined}
              className={`rounded-full px-4 py-2 text-sm font-semibold transition-colors ${
                active
                  ? "bg-[var(--ink)] text-[var(--deep)]"
                  : "border border-white/15 bg-white/5 text-slate-200 hover:bg-white/10"
              }`}
            >
              {w.label}
            </a>
          );
        })}
      </nav>

      <section className="mt-8 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {kpis.map((kpi) => (
          <div key={kpi.label} className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-4">
            <p className="text-[10px] font-semibold tracking-[0.12em] text-[var(--ink-faint)] uppercase">
              {kpi.label}
            </p>
            <p className="mt-1.5 text-3xl font-semibold tabular-nums text-[var(--ink)]">{kpi.value}</p>
            <p className="mt-1 text-[11px] text-[var(--ink-faint)]">{kpi.hint}</p>
          </div>
        ))}
      </section>

      <section className="mt-8 rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
        <h2 className="text-sm font-semibold text-[var(--ink)]">Günlük görüntüleme</h2>
        {daily.length === 0 ? (
          <p className="mt-4 text-sm text-[var(--ink-faint)]">Bu dönemde kayıt yok.</p>
        ) : (
          <div className="mt-5 flex h-40 items-end gap-1.5">
            {daily.map((day) => {
              const height = Math.max(3, Math.round((day.pageviews / maxDaily) * 100));
              return (
                <div
                  key={day.date}
                  className="flex h-full min-w-0 flex-1 flex-col items-center justify-end gap-1.5"
                >
                  <div
                    className="mx-auto w-full max-w-10 rounded-t bg-[var(--accent)]/75"
                    style={{ height: `${height}%` }}
                    title={`${day.date}: ${day.pageviews} görüntüleme, ${day.cta} tıklama`}
                  />
                  <span className="truncate text-[9px] text-[var(--ink-faint)]">
                    {day.date.slice(8)}.{day.date.slice(5, 7)}
                  </span>
                </div>
              );
            })}
          </div>
        )}
      </section>

      <div className="mt-8 grid gap-4 lg:grid-cols-2">
        <section className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">En çok görüntülenen sayfalar</h2>
          {topPages.length === 0 ? (
            <p className="mt-3 text-sm text-[var(--ink-faint)]">Kayıt yok.</p>
          ) : (
            <ul className="mt-4 space-y-2.5">
              {topPages.map((page) => (
                <li key={page.path}>
                  <div className="flex items-baseline justify-between gap-3 text-xs">
                    <span className="truncate text-slate-200">{page.path}</span>
                    <span className="tabular-nums text-[var(--ink-soft)]">{page.views}</span>
                  </div>
                  <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-white/8">
                    <div
                      className="h-full rounded-full bg-[var(--accent)]/70"
                      style={{ width: `${Math.round((page.views / maxPage) * 100)}%` }}
                    />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <section className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-5">
          <h2 className="text-sm font-semibold text-[var(--ink)]">Paket ilgisi</h2>
          <p className="mt-1 text-[11px] text-[var(--ink-faint)]">
            CTA ve WhatsApp tıklamaları birlikte sayılır.
          </p>
          {plans.length === 0 ? (
            <p className="mt-3 text-sm text-[var(--ink-faint)]">Kayıt yok.</p>
          ) : (
            <ul className="mt-4 space-y-2.5">
              {plans.map((plan) => (
                <li key={plan.plan}>
                  <div className="flex items-baseline justify-between gap-3 text-xs">
                    <span className="capitalize text-slate-200">{plan.plan}</span>
                    <span className="tabular-nums text-[var(--ink-soft)]">{plan.clicks}</span>
                  </div>
                  <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-white/8">
                    <div
                      className="h-full rounded-full bg-[var(--accent)]/70"
                      style={{ width: `${Math.round((plan.clicks / maxPlan) * 100)}%` }}
                    />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>

      <p className="mt-8 text-[11px] leading-relaxed text-[var(--ink-faint)]">
        Bu sayfa arama motorlarına kapalıdır ve yalnızca anahtar ile açılır. Ölçüm verisi sunucudaki
        kalıcı Docker volume içinde tutulur; kişisel veri saklanmaz.
      </p>
    </div>
  );
}
