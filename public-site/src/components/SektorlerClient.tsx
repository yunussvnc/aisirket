"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight, ArrowUpRight } from "lucide-react";
import { PLANS, PRICING_PUBLIC, pick } from "@/config/pricing";
import { SECTOR_ENTRIES, SEKTORLER_PAGE as P, SERVICE_LABELS } from "@/content/pages/sektorler";
import { useLanguage } from "@/i18n/language-context";
import { Reveal } from "./Reveal";

export function SektorlerClient() {
  const { locale, t } = useLanguage();
  const e = t.examples;

  return (
    <div className="mx-auto max-w-6xl px-5 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
          {pick(P.eyebrow, locale)}
        </p>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.2rem,5.2vw,4.2rem)] leading-[1.02] font-semibold text-[var(--ink)]">
          {pick(P.title, locale)}
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
          {pick(P.lead, locale)}
        </p>
      </Reveal>

      <ul className="mt-14 grid gap-6 md:grid-cols-2 lg:grid-cols-3">
        {SECTOR_ENTRIES.map((s) => {
          const plan = PLANS.find((p) => p.id === s.plan);
          return (
            <li key={s.key}>
              <Reveal className="h-full">
                <article className="flex h-full flex-col overflow-hidden rounded-2xl border border-white/10 bg-[#15110f]/60">
                  <a href={`/ornekler/${s.demo}`} className="group relative block aspect-[16/10] overflow-hidden bg-[var(--deep-2)]">
                    <Image
                      src={`/ornekler/assets/sectors/${s.demo.replace("sektor-", "")}-0-640.jpg`}
                      alt={`${e.brands[s.key]} — ${e.sectors[s.key]}`}
                      fill
                      unoptimized
                      sizes="(min-width: 1024px) 33vw, (min-width: 768px) 50vw, 100vw"
                      className="object-cover transition-transform duration-[1200ms] ease-[cubic-bezier(0.2,0.8,0.2,1)] group-hover:scale-[1.05]"
                    />
                    <span className="absolute inset-0 bg-gradient-to-t from-[#0d0b0a]/85 via-transparent to-[#0d0b0a]/20" />
                    <span className="absolute inset-x-4 bottom-3 flex items-end justify-between gap-3">
                      <h2 className="font-display text-2xl leading-none font-semibold text-[var(--ink)]">{e.sectors[s.key]}</h2>
                      <ArrowUpRight className="h-5 w-5 shrink-0 text-[var(--ink)]" aria-hidden="true" />
                    </span>
                    <span className="sr-only">{pick(P.openDemo, locale)}</span>
                  </a>
                  <div className="flex flex-1 flex-col gap-4 p-5">
                    <div>
                      <p className="text-[11px] font-semibold tracking-[0.16em] text-[var(--ink-faint)] uppercase">{pick(P.needLabel, locale)}</p>
                      <p className="mt-1.5 text-sm leading-relaxed text-slate-200">{pick(s.need, locale)}</p>
                    </div>
                    <div>
                      <h3 className="text-[11px] font-semibold tracking-[0.16em] text-[var(--ink-faint)] uppercase">{pick(P.flowLabel, locale)}</h3>
                      <p className="mt-1.5 text-sm leading-relaxed text-[var(--ink-soft)]">{pick(s.flow, locale)}</p>
                    </div>
                    <div className="mt-auto space-y-3">
                      <div>
                        <p className="text-[11px] font-semibold tracking-[0.16em] text-[var(--ink-faint)] uppercase">{pick(P.servicesLabel, locale)}</p>
                        <ul className="mt-1.5 flex flex-wrap gap-2">
                          {s.services.map((slug) => (
                            <li key={slug}>
                              <Link
                                href={`/hizmetler/${slug}`}
                                className="inline-flex rounded-full border border-white/15 bg-white/5 px-3 py-1 text-xs font-medium text-slate-200 hover:border-[var(--accent)]/50 hover:text-white"
                              >
                                {pick(SERVICE_LABELS[slug], locale)}
                              </Link>
                            </li>
                          ))}
                        </ul>
                      </div>
                      <div className="flex items-center justify-between gap-3 border-t border-white/10 pt-3 text-xs">
                        <span className="text-[var(--ink-faint)]">
                          {pick(P.planLabel, locale)}:{" "}
                          <Link href={PRICING_PUBLIC ? "/fiyatlar" : `/contact?plan=${s.plan}`} className="font-semibold text-[var(--accent)]">
                            {plan ? pick(plan.name, locale) : ""}
                          </Link>
                        </span>
                        <a href={`/ornekler/${s.demo}`} className="font-semibold text-[var(--ink)] hover:text-[var(--accent)]">
                          {pick(P.openDemo, locale)}
                        </a>
                      </div>
                    </div>
                  </div>
                </article>
              </Reveal>
            </li>
          );
        })}
      </ul>

      <p className="mt-10 max-w-3xl text-xs leading-relaxed text-[var(--ink-faint)]">{pick(P.note, locale)}</p>

      <div className="mt-12 flex flex-col items-start justify-between gap-6 border-t border-white/10 pt-10 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-[clamp(1.6rem,3.4vw,2.6rem)] leading-[1.05] font-semibold text-[var(--ink)]">{pick(P.ctaTitle, locale)}</h2>
          <Link href="/ornekler" className="mt-3 inline-block text-sm font-semibold text-[var(--accent)] underline underline-offset-4">
            {pick(P.allExamples, locale)}
          </Link>
        </div>
        <Link
          href="/contact"
          className="inline-flex min-h-12 shrink-0 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white"
        >
          {pick(P.cta, locale)}
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </div>
    </div>
  );
}
