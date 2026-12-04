"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/language-context";
import { Reveal } from "./Reveal";
import { ServiceGrid } from "./ServiceGrid";
import { StatusBadge } from "./StatusBadge";

export function ServicesClient() {
  const { t } = useLanguage();

  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <p className="text-xs font-semibold tracking-wider text-teal-300 uppercase">
          {t.services.eyebrow}
        </p>
        <h1 className="mt-2 text-4xl font-bold text-white sm:text-5xl">
          <span className="text-gradient">{t.servicesPage.title}</span>
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-slate-300 sm:text-lg">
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
            <StatusBadge status="development" />
            <span>{t.servicesPage.legend.development}</span>
          </span>
          <span className="inline-flex items-center gap-2">
            <StatusBadge status="soon" />
            <span>{t.servicesPage.legend.soon}</span>
          </span>
        </div>
      </Reveal>

      <div className="mt-10">
        <ServiceGrid />
      </div>

      <Reveal className="mt-16">
        <div className="glass-card flex flex-col items-start justify-between gap-6 rounded-3xl p-8 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-2xl font-bold text-white">{t.contact.title}</h2>
            <p className="mt-2 text-sm text-slate-300">{t.contact.lead}</p>
          </div>
          <Link
            href="/contact"
            className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 via-blue-600 to-teal-500 px-5 py-3 text-sm font-semibold text-white"
          >
            {t.nav.cta}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </Reveal>
    </div>
  );
}
