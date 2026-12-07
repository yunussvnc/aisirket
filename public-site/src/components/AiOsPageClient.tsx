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
          <span className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
            {t.os.eyebrow}
          </span>
          <StatusBadge status="development" />
        </div>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.2rem,5.2vw,4.2rem)] leading-[1.02] font-semibold text-[var(--ink)]">
          {t.osPage.title}
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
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
              <div key={f.title} className="editorial-panel rounded-2xl p-5">
                <h3 className="text-base font-semibold text-[var(--ink)]">{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">
                  {f.desc}
                </p>
              </div>
            ))}
          </div>
        </Reveal>
      </section>

      <Reveal className="mt-16">
        <div className="editorial-panel flex flex-col items-start justify-between gap-6 rounded-2xl p-8 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-2xl font-semibold text-[var(--ink)]">{t.osPage.ctaTitle}</h2>
            <p className="mt-2 max-w-xl text-sm text-[var(--ink-soft)]">
              {t.osPage.ctaText}
            </p>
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
