"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { PRICING_PUBLIC, pick } from "@/config/pricing";
import { SSS_ITEMS, SSS_PAGE as P } from "@/content/pages/sss";
import { useLanguage } from "@/i18n/language-context";
import { FaqAccordion } from "./FaqAccordion";
import { Reveal } from "./Reveal";

export function SssClient() {
  const { locale } = useLanguage();
  const items = SSS_ITEMS.map((i) => ({ q: pick(i.q, locale), a: pick(i.a, locale) }));

  return (
    <div className="mx-auto max-w-4xl px-5 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
          {pick(P.eyebrow, locale)}
        </p>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.2rem,5.2vw,4.2rem)] leading-[1.02] font-semibold text-[var(--ink)]">
          {pick(P.title, locale)}
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
          {PRICING_PUBLIC ? (
            <>
              {pick(P.lead, locale)}{" "}
              <Link href="/fiyatlar" className="font-semibold text-[var(--accent)] underline underline-offset-4">
                {pick(P.pricingLink, locale)}
              </Link>
            </>
          ) : (
            pick(P.leadNoPricing, locale)
          )}
        </p>
      </Reveal>

      <Reveal className="mt-10">
        <FaqAccordion items={items} />
      </Reveal>

      <div className="mt-16 flex flex-col items-start justify-between gap-6 border-t border-white/10 pt-10 sm:flex-row sm:items-center">
        <h2 className="text-[clamp(1.6rem,3.4vw,2.6rem)] leading-[1.05] font-semibold text-[var(--ink)]">
          {pick(P.ctaTitle, locale)}
        </h2>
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
