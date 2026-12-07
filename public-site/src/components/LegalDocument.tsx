"use client";

import Link from "next/link";
import { Mail } from "lucide-react";
import { siteConfig } from "@/config/site";
import { useLanguage } from "@/i18n/language-context";

export interface LegalSection {
  heading: string;
  paragraphs: string[];
  bullets?: string[];
}

export interface LegalContent {
  title: string;
  intro: string;
  sections: LegalSection[];
}

interface LegalDocumentProps {
  tr: LegalContent;
  en: LegalContent;
}

export function LegalDocument({ tr, en }: LegalDocumentProps) {
  const { locale, t } = useLanguage();
  const doc = locale === "tr" ? tr : en;

  return (
    <article className="mx-auto max-w-4xl px-4 py-16 sm:px-6 sm:py-24">
      <header className="border-b border-white/10 pb-8">
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
          {siteConfig.name} · {t.footer.legal}
        </p>
        <h1 className="mt-4 text-[clamp(2rem,4.6vw,3.4rem)] leading-[1.05] font-semibold text-[var(--ink)]">
          {doc.title}
        </h1>
        <p className="mt-3 text-xs text-slate-400">
          {t.legal.lastUpdated}: {siteConfig.legalLastUpdated}
        </p>
        <p className="mt-5 text-base leading-relaxed text-slate-300">
          {doc.intro}
        </p>
      </header>

      <div className="mt-10 space-y-8">
        {doc.sections.map((section) => (
          <section
            key={section.heading}
            className="editorial-panel rounded-2xl p-6 sm:p-7"
          >
            <h2 className="text-xl font-semibold text-white">
              {section.heading}
            </h2>
            <div className="mt-3 space-y-3 text-sm leading-relaxed text-slate-300">
              {section.paragraphs.map((p) => (
                <p key={p}>{p}</p>
              ))}
            </div>
            {section.bullets && section.bullets.length > 0 && (
              <ul className="mt-4 list-disc space-y-2 pl-5 text-sm leading-relaxed text-slate-300">
                {section.bullets.map((b) => (
                  <li key={b}>{b}</li>
                ))}
              </ul>
            )}
          </section>
        ))}
      </div>

      <footer className="mt-10 rounded-2xl border border-white/10 bg-white/5 p-6 text-sm text-slate-300">
        <p className="font-semibold text-white">{t.legal.contactPrompt}</p>
        <div className="mt-2 flex flex-wrap items-center gap-4">
          {siteConfig.contactEmail ? (
            <a
              href={`mailto:${siteConfig.contactEmail}`}
              className="inline-flex items-center gap-1.5 text-teal-300 hover:underline"
            >
              <Mail className="h-4 w-4" aria-hidden="true" />
              {siteConfig.contactEmail}
            </a>
          ) : (
            <span className="text-slate-400">{t.contact.emailPending}</span>
          )}
          <Link href="/contact" className="text-sky-300 hover:underline">
            {t.legal.contactPage}
          </Link>
          <Link href="/data-deletion" className="text-violet-300 hover:underline">
            {t.footer.deletion}
          </Link>
        </div>
        <p className="mt-4 text-xs text-slate-500">{t.legal.notice}</p>
      </footer>
    </article>
  );
}
