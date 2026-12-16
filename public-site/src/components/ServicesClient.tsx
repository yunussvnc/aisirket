"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { BUL_COPY } from "@/content/bul";
import { useLanguage } from "@/i18n/language-context";
import { Reveal } from "./Reveal";
import { ServiceGrid } from "./ServiceGrid";
import { StatusBadge } from "./StatusBadge";

export function ServicesClient() {
  const { locale, t } = useLanguage();

  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
          {t.services.eyebrow}
        </p>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.2rem,5.2vw,4.2rem)] leading-[1.02] font-semibold text-[var(--ink)]">
          {t.servicesPage.title}
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
          {t.servicesPage.lead}
        </p>

        <div className="mt-6 flex flex-wrap items-center gap-4 rounded-2xl border border-white/10 bg-white/5 p-4 text-xs text-slate-300">
          <span className="font-semibold text-slate-200">
            {t.servicesPage.statusLegend}:
          </span>
          <span className="inline-flex items-center gap-2">
            <StatusBadge status="available" />
            <span>{t.servicesPage.legend.available}</span>
          </span>
          <span className="inline-flex items-center gap-2">
            <StatusBadge status="demo" />
            <span>{t.servicesPage.legend.demo}</span>
          </span>
        </div>
        <Link
          href="/bul"
          className="mt-4 inline-flex min-h-11 items-center gap-2 text-sm font-semibold text-[var(--accent)] hover:text-[var(--ink)]"
        >
          {BUL_COPY.eyebrow[locale]}: {BUL_COPY.title[locale]}
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </Reveal>

      <div className="mt-10">
        <ServiceGrid grouped />
      </div>

      <Reveal className="mt-16">
        <div className="editorial-panel flex flex-col items-start justify-between gap-6 rounded-2xl p-8 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-2xl font-semibold text-[var(--ink)]">{t.contact.title}</h2>
            <p className="mt-2 text-sm text-[var(--ink-soft)]">{t.contact.lead}</p>
          </div>
          <Link
            href="/contact"
            className="inline-flex shrink-0 items-center gap-2 rounded-full bg-[var(--ink)] px-5 py-3 text-sm font-semibold text-[var(--deep)] hover:bg-white"
          >
            {t.nav.cta}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </Reveal>
    </div>
  );
}
