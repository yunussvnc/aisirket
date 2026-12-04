"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/language-context";
import { AiCompanyOsDemo } from "./AiCompanyOsDemo";
import { Reveal } from "./Reveal";
import { StatusBadge } from "./StatusBadge";

export function AiOsPageClient() {
  const { t } = useLanguage();

  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <div className="flex flex-wrap items-center gap-3">
          <span className="text-xs font-semibold tracking-wider text-violet-300 uppercase">
            {t.os.eyebrow}
          </span>
          <StatusBadge status="development" />
        </div>
        <h1 className="mt-3 text-4xl font-bold text-white sm:text-5xl">
          <span className="text-gradient">{t.osPage.title}</span>
        </h1>
        <p className="mt-4 max-w-3xl text-base leading-relaxed text-slate-300 sm:text-lg">
          {t.osPage.lead}
        </p>
      </Reveal>

      <div className="mt-10">
        <AiCompanyOsDemo />
      </div>

      <section className="mt-16">
        <Reveal>
          <h2 className="text-2xl font-bold text-white sm:text-3xl">
            {t.osPage.featuresTitle}
          </h2>
          <div className="mt-6 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {t.osPage.features.map((f) => (
              <div key={f.title} className="glass-card rounded-2xl p-5">
                <h3 className="text-base font-semibold text-white">{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">
                  {f.desc}
                </p>
              </div>
            ))}
          </div>
        </Reveal>
      </section>

      <Reveal className="mt-16">
        <div className="glass-card flex flex-col items-start justify-between gap-6 rounded-3xl p-8 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-2xl font-bold text-white">{t.osPage.ctaTitle}</h2>
            <p className="mt-2 max-w-xl text-sm text-slate-300">
              {t.osPage.ctaText}
            </p>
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
