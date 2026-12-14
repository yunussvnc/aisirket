"use client";

import { useState } from "react";
import Link from "next/link";
import { ArrowRight, Check, ChevronDown } from "lucide-react";
import {
  AUDIT_OFFER,
  PLANS,
  PRICING_FAQ,
  PRICING_NOTES,
  PRICING_PAGE as P,
  formatTry,
  pick,
  type Plan,
} from "@/config/pricing";
import { useLanguage } from "@/i18n/language-context";
import { whatsappHref } from "@/lib/whatsapp";
import { track } from "@/lib/track-client";
import { Reveal } from "./Reveal";
import { WhatsAppButton } from "./WhatsAppButton";

export function PricingClient() {
  const { locale } = useLanguage();
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
          {pick(P.eyebrow, locale)}
        </p>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.2rem,5.2vw,4.2rem)] leading-[1.02] font-semibold text-[var(--ink)]">
          {pick(P.title, locale)}
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
          {pick(P.lead, locale)}
        </p>
      </Reveal>

      <div className="mt-12 grid gap-6 pt-3 lg:grid-cols-3">
        {PLANS.map((plan, idx) => (
          <Reveal key={plan.id} delay={idx * 0.06}>
            <PlanCard plan={plan} locale={locale} />
          </Reveal>
        ))}
      </div>

      <Reveal className="mt-6">
        <div className="editorial-panel flex flex-col gap-6 rounded-2xl p-6 sm:p-8 lg:flex-row lg:items-center lg:justify-between">
          <div className="max-w-2xl">
            <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
              {locale === "tr" ? "Önce ölç, sonra teklif al" : "Measure first, quote later"}
            </p>
            <h2 className="mt-2 text-2xl font-semibold text-[var(--ink)] sm:text-3xl">
              {pick(AUDIT_OFFER.title, locale)}
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-[var(--ink-soft)]">
              {pick(AUDIT_OFFER.lead, locale)}
            </p>
            <ul className="mt-4 grid gap-2 sm:grid-cols-3">
              {AUDIT_OFFER.bullets.map((item) => (
                <li key={item.tr} className="flex gap-2 text-xs leading-relaxed text-slate-200">
                  <Check className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
                  <span>{pick(item, locale)}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="shrink-0 lg:text-right">
            <p className="text-3xl font-semibold tabular-nums text-[var(--ink)]">
              {formatTry(AUDIT_OFFER.price, locale)} ₺
            </p>
            <p className="mt-1 text-[11px] text-[var(--ink-faint)]">{pick(P.vatNote, locale)}</p>
            <WhatsAppButton
              message={pick(AUDIT_OFFER.waMessage, locale)}
              label={pick(AUDIT_OFFER.cta, locale)}
              variant="outline"
              plan="audit"
              className="mt-4"
            />
            <p className="mt-3 max-w-xs text-[11px] leading-relaxed text-[var(--ink-faint)] lg:ml-auto">
              {pick(AUDIT_OFFER.note, locale)}
            </p>
          </div>
        </div>
      </Reveal>

      <Reveal className="mt-8">
        <ul className="grid gap-x-8 gap-y-3 rounded-2xl border border-white/10 bg-white/[0.03] p-6 sm:grid-cols-2">
          <li className="sm:col-span-2 text-[11px] font-semibold tracking-[0.16em] text-[var(--ink-faint)] uppercase">
            {pick(P.notesTitle, locale)}
          </li>
          {PRICING_NOTES.map((note) => (
            <li key={note.tr} className="flex gap-2.5 text-sm leading-relaxed text-[var(--ink-soft)]">
              <span aria-hidden="true" className="mt-2 h-1 w-1 shrink-0 rounded-full bg-[var(--accent)]" />
              <span>{pick(note, locale)}</span>
            </li>
          ))}
        </ul>
      </Reveal>

      <Reveal className="mt-16">
        <h2 className="text-2xl font-semibold text-[var(--ink)] sm:text-3xl">
          {pick(P.compareTitle, locale)}
        </h2>
        <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)]">
          {pick(P.compareLead, locale)}
        </p>
        <div className="mt-6 divide-y divide-white/10 overflow-hidden rounded-2xl border border-white/10 bg-[#15110f]/60">
          {P.compare.map((row) => (
            <div
              key={row.q.tr}
              className="flex flex-col gap-2 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:gap-6"
            >
              <span className="text-sm leading-relaxed text-slate-200">{pick(row.q, locale)}</span>
              <span className="inline-flex shrink-0 items-center gap-1.5 self-start rounded-full border border-[var(--accent)]/40 bg-[var(--accent)]/10 px-3 py-1 text-xs font-semibold text-[var(--accent)] sm:self-auto">
                {pick(row.a, locale)}
              </span>
            </div>
          ))}
        </div>
      </Reveal>

      <Reveal className="mt-16">
        <h2 className="text-2xl font-semibold text-[var(--ink)] sm:text-3xl">{pick(P.faqTitle, locale)}</h2>
        <div className="mt-6 divide-y divide-white/10 overflow-hidden rounded-2xl border border-white/10 bg-[#15110f]/60">
          {PRICING_FAQ.map((item, idx) => {
            const isOpen = openFaq === idx;
            return (
              <div key={item.q.tr}>
                <h3>
                  <button
                    type="button"
                    onClick={() => setOpenFaq(isOpen ? null : idx)}
                    aria-expanded={isOpen}
                    className="flex w-full items-center justify-between gap-4 px-6 py-5 text-left text-base font-semibold text-slate-100 transition-colors hover:text-[var(--accent)]"
                  >
                    <span>{pick(item.q, locale)}</span>
                    <ChevronDown
                      className={`h-5 w-5 shrink-0 text-slate-400 transition-transform duration-200 ${
                        isOpen ? "rotate-180 text-[var(--accent)]" : ""
                      }`}
                      aria-hidden="true"
                    />
                  </button>
                </h3>
                {isOpen && (
                  <div className="px-6 pb-5 text-sm leading-relaxed text-slate-300">
                    {pick(item.a, locale)}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </Reveal>

      <Reveal className="mt-16">
        <div className="editorial-panel flex flex-col items-start justify-between gap-6 rounded-2xl p-8 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-2xl font-semibold text-[var(--ink)]">{pick(P.finalTitle, locale)}</h2>
            <p className="mt-2 max-w-xl text-sm leading-relaxed text-[var(--ink-soft)]">
              {pick(P.finalLead, locale)}
            </p>
          </div>
          <Link
            href="/contact"
            className="inline-flex shrink-0 items-center gap-2 rounded-full bg-[var(--ink)] px-5 py-3 text-sm font-semibold text-[var(--deep)] hover:bg-white"
          >
            {pick(P.finalCta, locale)}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
      </Reveal>
    </div>
  );
}

function PlanCard({ plan, locale }: { plan: Plan; locale: "tr" | "en" }) {
  const message =
    locale === "tr"
      ? `Merhaba, fiyatlar sayfanızdan yazıyorum. ${plan.name.tr} paketi ilgimi çekti; işletmem için konuşabilir miyiz?`
      : `Hello, I am writing from your pricing page. The ${plan.name.en} package caught my eye — can we talk about it for my business?`;
  const waHref = whatsappHref(message);

  return (
    <article
      className={`relative flex h-full flex-col rounded-2xl border p-6 backdrop-blur-md sm:p-7 ${
        plan.featured
          ? "border-[var(--accent)]/55 bg-[#1a1512]/80"
          : "border-white/10 bg-[#15110f]/60"
      }`}
    >
      {plan.featured && plan.badge && (
        <span className="absolute -top-3 left-6 rounded-full bg-[var(--accent)] px-3 py-1 text-[10px] font-semibold tracking-[0.12em] text-[#1a1512] uppercase">
          {pick(plan.badge, locale)}
        </span>
      )}

      <h2 className="text-lg font-semibold text-[var(--ink)]">{pick(plan.name, locale)}</h2>
      <p className="mt-1.5 min-h-[3rem] text-sm leading-relaxed text-[var(--ink-soft)]">
        {pick(plan.tagline, locale)}
      </p>

      <div className="mt-5 border-t border-white/10 pt-5">
        <p className="text-[10px] font-semibold tracking-[0.16em] text-[var(--ink-faint)] uppercase">
          {pick(P.fromLabel, locale)} · {pick(P.setupLabel, locale)}
        </p>
        <p className="mt-1 flex items-baseline gap-1.5">
          <span className="text-4xl font-semibold tabular-nums text-[var(--ink)]">
            {formatTry(plan.setup, locale)}
          </span>
          <span className="text-lg text-[var(--ink-soft)]">₺</span>
        </p>
        <p className="mt-1.5 text-sm text-[var(--ink-soft)]">
          <span className="font-semibold text-[var(--ink)]">
            {formatTry(plan.monthly, locale)} ₺{pick(P.perMonth, locale)}
          </span>{" "}
          · {pick(P.monthlyLabel, locale)}
        </p>
        <p className="mt-2 text-[11px] text-[var(--ink-faint)]">{pick(P.vatNote, locale)}</p>
      </div>

      <p className="mt-4 text-xs font-semibold text-[var(--accent)]">{pick(plan.delivery, locale)}</p>

      <div className="mt-4 rounded-xl border border-white/8 bg-white/[0.03] p-3">
        <p className="text-[10px] font-semibold tracking-[0.14em] text-[var(--ink-faint)] uppercase">
          {pick(P.audienceLabel, locale)}
        </p>
        <p className="mt-1 text-xs leading-relaxed text-[var(--ink-soft)]">
          {pick(plan.audience, locale)}
        </p>
      </div>

      <p className="mt-5 text-[10px] font-semibold tracking-[0.14em] text-[var(--ink-faint)] uppercase">
        {pick(P.includedLabel, locale)}
      </p>
      <ul className="mt-2 space-y-2">
        {plan.features.map((feature) => (
          <li key={feature.tr} className="flex gap-2 text-sm leading-snug text-slate-200">
            <Check className="mt-0.5 h-4 w-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
            <span>{pick(feature, locale)}</span>
          </li>
        ))}
      </ul>

      <div className="mt-auto pt-6">
        {waHref ? (
          <a
            href={waHref}
            target="_blank"
            rel="noopener noreferrer"
            onClick={() => track({ t: "cta", plan: plan.id, p: "/fiyatlar" })}
            className={`flex w-full items-center justify-center gap-2 rounded-full px-5 py-3 text-sm font-semibold transition-colors ${
              plan.featured
                ? "bg-[#1f9d63] text-white hover:bg-[#25b573]"
                : "border border-white/20 bg-white/5 text-slate-100 hover:border-white/35 hover:bg-white/10"
            }`}
          >
            {pick(P.ctaWhatsApp, locale)}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </a>
        ) : (
          <Link
            href={`/contact?plan=${plan.id}`}
            onClick={() => track({ t: "cta", plan: plan.id, p: "/fiyatlar" })}
            className={`flex w-full items-center justify-center gap-2 rounded-full px-5 py-3 text-sm font-semibold transition-colors ${
              plan.featured
                ? "bg-[var(--ink)] text-[var(--deep)] hover:bg-white"
                : "border border-white/20 bg-white/5 text-slate-100 hover:border-white/35 hover:bg-white/10"
            }`}
          >
            {pick(P.ctaFallback, locale)}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        )}
      </div>
    </article>
  );
}
