"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Check, ClipboardCheck, Lock } from "lucide-react";
import { AUDIT_OFFER, PRICING_PUBLIC, formatTry, pick } from "@/config/pricing";
import { BUL_COPY as C, BUL_QUESTIONS, scoreAnswers } from "@/content/bul";
import { SERVICE_DEMO_SLUGS } from "@/content/demos/types";
import { SLUG_TO_KEY } from "@/content/service-catalog";
import { useLanguage } from "@/i18n/language-context";
import { Reveal } from "./Reveal";
import { WhatsAppButton } from "./WhatsAppButton";

export function BulClient() {
  const { locale, t } = useLanguage();
  const [answers, setAnswers] = useState<Record<string, string>>({});
  const [step, setStep] = useState(0);
  const [done, setDone] = useState(false);
  const headingRef = useRef<HTMLHeadingElement | null>(null);
  const mounted = useRef(false);

  // After a step or result change, move focus to the new heading so keyboard and screen-reader users follow along.
  useEffect(() => {
    if (!mounted.current) {
      mounted.current = true;
      return;
    }
    headingRef.current?.focus();
  }, [step, done]);

  const total = BUL_QUESTIONS.length;
  const q = BUL_QUESTIONS[step];
  const current = answers[q.id];

  const restart = () => {
    setAnswers({});
    setStep(0);
    setDone(false);
  };

  const serviceTitle = (slug: (typeof SERVICE_DEMO_SLUGS)[number]) => t.services.items[SLUG_TO_KEY[slug]].title;
  const serviceDesc = (slug: (typeof SERVICE_DEMO_SLUGS)[number]) => t.services.items[SLUG_TO_KEY[slug]].desc;

  const result = done ? scoreAnswers(answers, SERVICE_DEMO_SLUGS) : null;
  const top = result?.ranking[0];

  return (
    <div className="mx-auto max-w-4xl px-4 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
          {pick(C.eyebrow, locale)}
        </p>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.2rem,5.2vw,4rem)] leading-[1.04] font-semibold text-[var(--ink)]">
          {pick(C.title, locale)}
        </h1>
        <p className="mt-5 flex max-w-2xl items-start gap-2.5 text-base leading-relaxed text-[var(--ink-soft)]">
          <Lock className="mt-1 h-4 w-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
          {pick(C.lead, locale)}
        </p>
      </Reveal>

      {!done && (
        <section className="editorial-panel mt-10 rounded-2xl p-6 sm:p-8" aria-labelledby="bul-q">
          <p className="text-xs font-semibold tracking-wide text-[var(--ink-faint)]" aria-live="polite">
            {pick(C.question, locale)} {step + 1} {pick(C.of, locale)} {total}
          </p>
          <div className="mt-3 flex gap-1.5" aria-hidden="true">
            {BUL_QUESTIONS.map((item, i) => (
              <span
                key={item.id}
                className={`h-1 flex-1 rounded-full ${i <= step ? "bg-[var(--accent)]" : "bg-white/12"}`}
              />
            ))}
          </div>

          <fieldset className="mt-6 min-w-0 border-0 p-0">
            <legend className="w-full">
              <h2
                id="bul-q"
                ref={headingRef}
                tabIndex={-1}
                className="text-xl font-semibold text-[var(--ink)] outline-none sm:text-2xl"
              >
                {pick(q.title, locale)}
              </h2>
            </legend>
            <div className="mt-5 grid gap-3">
              {q.options.map((o) => {
                const checked = current === o.id;
                return (
                  <label
                    key={o.id}
                    className={`flex min-h-12 cursor-pointer items-center gap-3 rounded-xl border px-4 py-3 text-sm transition-colors focus-within:outline focus-within:outline-2 focus-within:outline-offset-2 focus-within:outline-[var(--accent)] sm:text-base ${
                      checked
                        ? "border-[var(--accent)]/70 bg-[var(--accent)]/10 text-[var(--ink)]"
                        : "border-white/12 bg-white/[0.03] text-[var(--ink-soft)] hover:border-white/30"
                    }`}
                  >
                    <input
                      type="radio"
                      name={q.id}
                      value={o.id}
                      checked={checked}
                      onChange={() => setAnswers((a) => ({ ...a, [q.id]: o.id }))}
                      className="sr-only"
                    />
                    <span
                      aria-hidden="true"
                      className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full border ${
                        checked ? "border-[var(--accent)] bg-[var(--accent)] text-[var(--deep)]" : "border-white/35"
                      }`}
                    >
                      {checked && <Check className="h-3 w-3" />}
                    </span>
                    <span>{pick(o.label, locale)}</span>
                  </label>
                );
              })}
            </div>
          </fieldset>

          <div className="mt-7 flex items-center justify-between gap-3">
            <button
              type="button"
              onClick={() => setStep((s) => Math.max(0, s - 1))}
              disabled={step === 0}
              className="inline-flex min-h-11 items-center gap-2 rounded-full border border-white/20 px-5 text-sm font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)] disabled:cursor-not-allowed disabled:opacity-40"
            >
              <ArrowLeft className="h-4 w-4" aria-hidden="true" />
              {pick(C.back, locale)}
            </button>
            {step < total - 1 ? (
              <button
                type="button"
                onClick={() => setStep((s) => s + 1)}
                disabled={!current}
                className="inline-flex min-h-11 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white disabled:cursor-not-allowed disabled:opacity-40"
              >
                {pick(C.next, locale)}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </button>
            ) : (
              <button
                type="button"
                onClick={() => setDone(true)}
                disabled={!current}
                className="inline-flex min-h-11 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white disabled:cursor-not-allowed disabled:opacity-40"
              >
                {pick(C.show, locale)}
                <ClipboardCheck className="h-4 w-4" aria-hidden="true" />
              </button>
            )}
          </div>
        </section>
      )}

      {result && top && (
        <div className="mt-10 grid gap-6" aria-live="polite">
          <section className="editorial-panel rounded-2xl p-6 sm:p-8" aria-labelledby="bul-top">
            <p className="text-[11px] font-semibold tracking-[0.16em] text-[var(--accent)] uppercase">
              {pick(C.pick, locale)}
            </p>
            <h2
              id="bul-top"
              ref={headingRef}
              tabIndex={-1}
              className="mt-2 text-2xl font-semibold text-[var(--ink)] outline-none sm:text-3xl"
            >
              {serviceTitle(top)}
            </h2>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)] sm:text-base">
              {serviceDesc(top)}
            </p>

            <h3 className="mt-6 text-sm font-semibold text-[var(--ink)]">{pick(C.why, locale)}</h3>
            <ul className="mt-3 space-y-2">
              {result.reasons.map(({ question, option }) => (
                <li key={question.id} className="flex gap-2 text-sm leading-snug text-[var(--ink-soft)]">
                  <Check className="mt-0.5 h-4 w-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
                  <span>
                    <span className="text-[var(--ink-faint)]">{pick(question.short, locale)}:</span>{" "}
                    {pick(option.label, locale)}
                  </span>
                </li>
              ))}
            </ul>

            <div className="mt-6 flex flex-wrap items-center gap-3">
              <Link
                href={`/hizmetler/${top}`}
                className="inline-flex min-h-12 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white"
              >
                {pick(C.openDemo, locale)}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <WhatsAppButton
                variant="outline"
                label={pick(C.waTalk, locale)}
                plan="bul"
                message={`${pick(C.waPick, locale)} ${serviceTitle(top)}`}
              />
            </div>
            <p className="mt-4 text-xs leading-relaxed text-[var(--ink-faint)]">
              {pick(C.demoNote, locale)} {pick(C.guide, locale)}
            </p>
          </section>

          <section aria-labelledby="bul-others">
            <h3 id="bul-others" className="text-sm font-semibold text-[var(--ink)]">
              {pick(C.others, locale)}
            </h3>
            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              {result.ranking.slice(1, 3).map((slug) => (
                <Link
                  key={slug}
                  href={`/hizmetler/${slug}`}
                  className="rounded-2xl border border-white/10 bg-[#15110f]/70 p-5 transition-colors hover:border-[var(--accent)]/45"
                >
                  <span className="text-base font-semibold text-[var(--ink)]">{serviceTitle(slug)}</span>
                  <span className="mt-1.5 block text-sm leading-relaxed text-[var(--ink-soft)]">
                    {serviceDesc(slug)}
                  </span>
                </Link>
              ))}
            </div>
          </section>

          <section className="rounded-2xl border border-[var(--accent)]/45 bg-[#1a1512]/80 p-6 sm:p-8" aria-labelledby="bul-audit">
            <h3 id="bul-audit" className="text-lg font-semibold text-[var(--ink)]">
              {pick(C.auditTitle, locale)}
            </h3>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)]">
              {pick(AUDIT_OFFER.lead, locale)}
            </p>
            {PRICING_PUBLIC && (
              <>
                <p className="mt-4 flex items-baseline gap-1.5">
                  <span className="text-4xl font-semibold tabular-nums text-[var(--ink)]">
                    {formatTry(AUDIT_OFFER.price, locale)}
                  </span>
                  <span className="text-lg text-[var(--ink-soft)]">₺</span>
                  <span className="ml-1 text-xs text-[var(--ink-faint)]">{pick(C.auditVat, locale)}</span>
                </p>
                <p className="mt-2 text-xs text-[var(--ink-faint)]">{pick(C.auditCredit, locale)}</p>
              </>
            )}
            <div className="mt-5 flex flex-wrap items-center gap-3">
              <WhatsAppButton
                plan="bul-audit"
                label={pick(C.waAudit, locale)}
                message={pick(AUDIT_OFFER.waMessage, locale)}
              />
              {PRICING_PUBLIC && (
                <Link
                  href="/fiyatlar"
                  className="inline-flex min-h-11 items-center rounded-full border border-white/20 px-5 text-sm font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)]"
                >
                  {pick(C.pricing, locale)}
                </Link>
              )}
              <Link
                href="/contact"
                className="inline-flex min-h-11 items-center rounded-full border border-white/20 px-5 text-sm font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)]"
              >
                {pick(C.contact, locale)}
              </Link>
            </div>
          </section>

          <div>
            <button
              type="button"
              onClick={restart}
              className="inline-flex min-h-11 items-center rounded-full border border-white/20 px-5 text-sm font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)]"
            >
              {pick(C.restart, locale)}
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
