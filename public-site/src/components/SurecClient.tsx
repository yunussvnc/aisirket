"use client";

import Link from "next/link";
import { ArrowRight, Check } from "lucide-react";
import { PRICING_PUBLIC, pick } from "@/config/pricing";
import { SUREC_DELIVERY, SUREC_PAGE as P, SUREC_STEPS } from "@/content/pages/surec";
import { useLanguage } from "@/i18n/language-context";
import { Reveal } from "./Reveal";

export function SurecClient() {
  const { locale } = useLanguage();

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

      <ol className="mt-14 space-y-6">
        {SUREC_STEPS.map((step, i) => (
          <li key={step.id}>
            <Reveal>
              <article className="editorial-panel rounded-2xl p-6 sm:p-8">
                <div className="flex flex-wrap items-baseline justify-between gap-3">
                  <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase tabular-nums">
                    {pick(P.stepLabel, locale)} {String(i + 1).padStart(2, "0")}
                  </p>
                  <p className="text-xs text-[var(--ink-faint)]">{pick(step.duration, locale)}</p>
                </div>
                <h2 className="mt-2 text-2xl font-semibold text-[var(--ink)] sm:text-3xl">{pick(step.title, locale)}</h2>
                <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)] sm:text-base">
                  {pick(step.summary, locale)}
                </p>
                <div className="mt-6 grid gap-6 md:grid-cols-[1.5fr_1fr]">
                  <div>
                    <h3 className="text-[11px] font-semibold tracking-[0.16em] text-[var(--ink-faint)] uppercase">
                      {pick(P.weDo, locale)}
                    </h3>
                    <ul className="mt-3 space-y-2.5">
                      {step.we.map((line) => (
                        <li key={line.tr} className="flex gap-2.5 text-sm leading-relaxed text-slate-200">
                          <Check className="mt-0.5 h-4 w-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
                          <span>{pick(line, locale)}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div>
                    <h3 className="text-[11px] font-semibold tracking-[0.16em] text-[var(--ink-faint)] uppercase">
                      {pick(P.youDo, locale)}
                    </h3>
                    <ul className="mt-3 space-y-2.5">
                      {step.you.map((line) => (
                        <li key={line.tr} className="flex gap-2.5 text-sm leading-relaxed text-[var(--ink-soft)]">
                          <span aria-hidden="true" className="mt-2 h-1 w-1 shrink-0 rounded-full bg-[var(--accent)]" />
                          <span>{pick(line, locale)}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </article>
            </Reveal>
          </li>
        ))}
      </ol>

      <Reveal className="mt-14">
        <h2 className="text-2xl font-semibold text-[var(--ink)] sm:text-3xl">{pick(P.deliveryTitle, locale)}</h2>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)]">{pick(P.deliveryLead, locale)}</p>
        <ul className="mt-6 grid gap-4 sm:grid-cols-3">
          {SUREC_DELIVERY.map((d) => (
            <li key={d.id} className="rounded-2xl border border-white/10 bg-white/[0.03] p-5">
              <p className="text-sm font-semibold text-[var(--ink)]">{pick(d.name, locale)}</p>
              <p className="mt-1 text-sm text-[var(--accent)]">{pick(d.delivery, locale)}</p>
            </li>
          ))}
        </ul>
        {PRICING_PUBLIC && (
          <p className="mt-4 text-sm">
            <Link href="/fiyatlar" className="font-semibold text-[var(--accent)] underline underline-offset-4">
              {pick(P.pricingLink, locale)}
            </Link>
          </p>
        )}
      </Reveal>

      <Reveal className="mt-14">
        <div className="rounded-2xl border border-white/10 bg-[#15110f]/60 p-6 sm:p-8">
          <h2 className="text-xl font-semibold text-[var(--ink)] sm:text-2xl">{pick(P.osTitle, locale)}</h2>
          <p className="mt-3 max-w-3xl text-sm leading-relaxed text-[var(--ink-soft)]">{pick(P.osBody, locale)}</p>
          <Link
            href="/ai-company-os"
            className="mt-4 inline-flex items-center gap-1.5 text-sm font-semibold text-[var(--accent)] underline underline-offset-4"
          >
            {pick(P.osLink, locale)}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </Reveal>

      <div className="mt-16 flex flex-col items-start justify-between gap-6 border-t border-white/10 pt-10 sm:flex-row sm:items-center">
        <div>
          <h2 className="text-[clamp(1.6rem,3.4vw,2.6rem)] leading-[1.05] font-semibold text-[var(--ink)]">
            {pick(P.ctaTitle, locale)}
          </h2>
          <p className="mt-2 text-sm text-[var(--ink-soft)]">{pick(P.ctaBody, locale)}</p>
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
