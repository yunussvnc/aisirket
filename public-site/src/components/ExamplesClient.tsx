"use client";

import Image from "next/image";
import Link from "next/link";
import { ArrowRight, ArrowUpRight } from "lucide-react";
import { SHOWCASE } from "@/config/scenes";
import { useLanguage } from "@/i18n/language-context";

/** "plain *accent* plain" → accent words in the serif voice. */
function Accent({ text }: { text: string }) {
  return (
    <>
      {text.split("*").map((part, i) => (i % 2 ? <em key={i}>{part}</em> : <span key={i}>{part}</span>))}
    </>
  );
}

export function ExamplesClient() {
  const { t } = useLanguage();
  const e = t.examples;

  return (
    <div className="mx-auto max-w-6xl px-5 py-16 sm:px-6 sm:py-24">
      <div>
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">{e.eyebrow}</p>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.4rem,6vw,4.6rem)] leading-[1] font-semibold text-[var(--ink)]">
          <Accent text={e.title} />
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">{e.lead}</p>
      </div>

      <ul className="mt-14 grid gap-x-6 gap-y-12 sm:grid-cols-2">
        {SHOWCASE.map(({ key, demo, scene }, i) => (
          <li key={key}>
            <a href={`/ornekler/${demo}`} className="group block focus-visible:rounded-2xl">
              <span className="relative block aspect-[16/10] overflow-hidden rounded-2xl border border-white/10 bg-[var(--deep-2)]">
                <Image
                  src={`/ornekler/assets/sectors/${demo.replace("sektor-", "")}-0-640.jpg`}
                  alt={`${e.brands[key]} — ${t.home.showcase.sectors[key]}`}
                  fill
                  unoptimized
                  sizes="(min-width: 640px) 50vw, 100vw"
                  className="object-cover transition-transform duration-[1200ms] ease-[cubic-bezier(0.2,0.8,0.2,1)] group-hover:scale-[1.05]"
                />
                <span className="absolute inset-0 bg-gradient-to-t from-[#0d0b0a]/90 via-[#0d0b0a]/20 to-[#0d0b0a]/30" />
                <span className="absolute top-4 left-4 inline-flex items-center gap-2 rounded-full border border-white/15 bg-[#0d0b0a]/70 px-3 py-1 text-[11px] tracking-[0.14em] text-[var(--ink)] backdrop-blur-sm tabular-nums">
                  <span>{String(i + 1).padStart(2, "0")}</span>
                  <span className="text-white/35">·</span>
                  <span className="tracking-[0.08em] text-[var(--ink-soft)] uppercase">{t.home.showcase.sectors[key]}</span>
                </span>
                <span className="absolute inset-x-5 bottom-4 flex items-end justify-between gap-4">
                  <span className="font-display text-[clamp(1.6rem,3vw,2.3rem)] leading-none font-semibold text-[var(--ink)]">
                    {e.brands[key]}
                  </span>
                  <span className="inline-flex h-11 w-11 shrink-0 items-center justify-center rounded-full bg-[var(--ink)] text-[var(--deep)] transition-transform duration-500 group-hover:rotate-45">
                    <ArrowUpRight className="h-5 w-5" aria-hidden="true" />
                  </span>
                </span>
              </span>
              <span className="mt-4 block border-b border-white/10 pb-4">
                <span className="block text-sm leading-relaxed text-[var(--ink-soft)]">{e.summaries[key]}</span>
                <span className="mt-2.5 flex items-baseline justify-between gap-4 text-sm">
                  <span className="font-semibold text-[var(--ink)] group-hover:text-[var(--accent)]">{e.open}</span>
                  <span className="text-xs text-[var(--ink-faint)]">{t.home.transitions[scene.transition]}</span>
                </span>
              </span>
            </a>
          </li>
        ))}
      </ul>

      <div>
        <p className="mt-12 max-w-3xl text-xs leading-relaxed text-[var(--ink-faint)]">{e.note}</p>
        <div className="mt-16 flex flex-col items-start justify-between gap-6 border-t border-white/10 pt-10 sm:flex-row sm:items-center">
          <h2 className="text-[clamp(1.8rem,3.6vw,2.8rem)] leading-[1.05] font-semibold text-[var(--ink)]">{e.ctaTitle}</h2>
          <Link
            href="/contact"
            className="inline-flex min-h-12 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white"
          >
            {e.cta}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </div>
    </div>
  );
}
