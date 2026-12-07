"use client";

import Link from "next/link";
import { ArrowRight } from "lucide-react";
import { useLanguage } from "@/i18n/language-context";
import { Reveal } from "./Reveal";

export function AboutClient() {
  const { t } = useLanguage();

  return (
    <div className="mx-auto max-w-5xl px-4 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
          {t.about.eyebrow}
        </p>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.2rem,5.2vw,4.2rem)] leading-[1.02] font-semibold text-[var(--ink)]">
          {t.about.title}
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
          {t.about.lead}
        </p>
      </Reveal>

      <div className="mt-10 grid gap-4 sm:grid-cols-3">
        {t.about.facts.map((fact) => (
          <div key={fact.label} className="editorial-panel rounded-2xl p-5">
            <p className="text-[11px] font-semibold tracking-[0.14em] text-[var(--ink-faint)] uppercase">
              {fact.label}
            </p>
            <p className="mt-1.5 text-base font-semibold text-[var(--ink)]">
              {fact.value}
            </p>
          </div>
        ))}
      </div>

      <div className="mt-10 space-y-4 text-base leading-relaxed text-slate-300">
        {t.about.body.map((paragraph) => (
          <p key={paragraph}>{paragraph}</p>
        ))}
      </div>

      <section className="mt-14">
        <div className="grid gap-5 md:grid-cols-3">
          {t.about.values.map((val, i) => (
            <Reveal key={val.title} delay={i * 0.06}>
              <div className="editorial-panel h-full rounded-2xl p-6">
                <h2 className="text-lg font-semibold text-[var(--ink)]">{val.title}</h2>
                <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">
                  {val.desc}
                </p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <div className="mt-14 flex flex-wrap gap-4">
        <Link
          href="/ai-company-os"
          className="inline-flex items-center gap-2 rounded-full bg-[var(--ink)] px-5 py-3 text-sm font-semibold text-[var(--deep)] hover:bg-white"
        >
          {t.nav.os}
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
        <Link
          href="/contact"
          className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-5 py-3 text-sm font-semibold text-slate-100 hover:bg-white/10"
        >
          {t.nav.cta}
        </Link>
      </div>
    </div>
  );
}
