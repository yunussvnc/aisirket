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
        <p className="text-xs font-semibold tracking-wider text-teal-300 uppercase">
          {t.about.eyebrow}
        </p>
        <h1 className="mt-2 text-4xl font-bold text-white sm:text-5xl">
          <span className="text-gradient">{t.about.title}</span>
        </h1>
        <p className="mt-5 max-w-3xl text-lg leading-relaxed text-slate-200">
          {t.about.lead}
        </p>
      </Reveal>

      <div className="mt-10 grid gap-4 sm:grid-cols-3">
        {t.about.facts.map((fact) => (
          <div key={fact.label} className="glass-card rounded-2xl p-5">
            <p className="text-xs font-semibold tracking-wider text-slate-400 uppercase">
              {fact.label}
            </p>
            <p className="mt-1.5 text-base font-semibold text-white">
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
              <div className="glass-card h-full rounded-2xl p-6">
                <h2 className="text-lg font-semibold text-white">{val.title}</h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">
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
          className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 via-blue-600 to-teal-500 px-5 py-3 text-sm font-semibold text-white"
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
