"use client";

import { ClipboardList, Sparkles } from "lucide-react";
import type { LeadCardData, SummaryCardData } from "@/content/demos/types";

interface LeadCardProps {
  lead: LeadCardData;
  locale: "tr" | "en";
  eyebrow: string;
}

export function LeadCard({ lead, locale, eyebrow }: LeadCardProps) {
  return (
    <section
      aria-live="polite"
      className="editorial-panel rounded-2xl border border-[var(--accent)]/35 bg-[#171210]/95 p-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="inline-flex items-center gap-1.5 font-mono text-[10px] tracking-[0.16em] text-[var(--accent)] uppercase">
          <ClipboardList className="h-3.5 w-3.5" aria-hidden="true" />
          {eyebrow}
        </p>
        {lead.status && (
          <span className="rounded-full border border-[var(--accent)]/40 bg-[var(--accent)]/12 px-2.5 py-0.5 text-[11px] font-semibold text-[var(--accent)]">
            {lead.status[locale]}
          </span>
        )}
      </div>

      <h3 className="mt-2.5 font-display text-base font-semibold text-[var(--ink)]">
        {lead.title[locale]}
      </h3>
      {lead.channel && (
        <p className="mt-0.5 text-xs text-[var(--ink-faint)]">
          {lead.channel[locale]}
        </p>
      )}

      {lead.fields.length > 0 && (
        <dl className="mt-4 space-y-2.5 border-t border-white/10 pt-3.5 text-xs">
          {lead.fields.map((field) => (
            <div key={field.label.tr} className="flex items-baseline justify-between gap-4">
              <dt className="text-[var(--ink-faint)]">{field.label[locale]}</dt>
              <dd className="text-right font-medium text-[var(--ink)]">
                {field.value[locale]}
              </dd>
            </div>
          ))}
        </dl>
      )}

      {lead.note && (
        <p className="mt-3.5 border-t border-white/10 pt-3 text-xs leading-relaxed text-[var(--ink-soft)]">
          {lead.note[locale]}
        </p>
      )}
    </section>
  );
}

interface SummaryCardProps {
  summary: SummaryCardData;
  locale: "tr" | "en";
  defaultEyebrow: string;
}

export function SummaryCard({
  summary,
  locale,
  defaultEyebrow,
}: SummaryCardProps) {
  return (
    <section
      aria-live="polite"
      className="editorial-panel rounded-2xl border border-white/15 bg-[#161210]/95 p-5"
    >
      <p className="inline-flex items-center gap-1.5 font-mono text-[10px] tracking-[0.16em] text-[var(--accent)] uppercase">
        <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
        {(summary.eyebrow ? summary.eyebrow[locale] : defaultEyebrow)}
      </p>
      <h3 className="mt-2 font-display text-base font-semibold text-[var(--ink)]">
        {summary.title[locale]}
      </h3>
      <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">
        {summary.body[locale]}
      </p>
      {summary.tags && summary.tags.length > 0 && (
        <ul className="mt-3 flex flex-wrap gap-1.5">
          {summary.tags.map((tag) => (
            <li
              key={tag.tr}
              className="rounded-full border border-white/12 bg-white/[0.04] px-2.5 py-0.5 text-[11px] text-[var(--ink-soft)]"
            >
              {tag[locale]}
            </li>
          ))}
        </ul>
      )}
      {summary.nextAction && (
        <p className="mt-3.5 border-t border-white/10 pt-3 text-xs font-medium text-[var(--accent)]">
          {summary.nextAction[locale]}
        </p>
      )}
    </section>
  );
}
