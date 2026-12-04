"use client";

import Link from "next/link";
import {
  ArrowRight,
  Cpu,
  MessageSquare,
  Layers,
  Mail,
  MapPin,
  MessageCircle,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { motion } from "motion/react";
import { siteConfig } from "@/config/site";
import { useLanguage } from "@/i18n/language-context";
import { ContactForm } from "./ContactForm";
import { FaqAccordion } from "./FaqAccordion";
import { Reveal } from "./Reveal";
import { ServiceGrid } from "./ServiceGrid";
import { StatusBadge } from "./StatusBadge";

const DEPT_KEYS = ["ceo", "sales", "marketing", "support", "dev", "finance", "ops"] as const;

export function HomeClient() {
  const { locale, t } = useLanguage();

  return (
    <div className="mx-auto max-w-6xl px-4 sm:px-6">
      {/* 1. HERO */}
      <section className="relative pt-14 pb-20 sm:pt-20 sm:pb-28">
        <div className="grid items-center gap-12 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
            >
              <span className="inline-flex items-center gap-2 rounded-full border border-teal-400/30 bg-teal-400/10 px-3.5 py-1 text-xs font-semibold text-teal-200">
                <Sparkles className="h-3.5 w-3.5 text-teal-300" aria-hidden="true" />
                {t.hero.eyebrow}
              </span>

              <h1 className="mt-6 text-4xl font-bold tracking-tight text-white sm:text-5xl lg:text-6xl lg:leading-[1.06]">
                <span className="text-gradient">{t.hero.title}</span>
              </h1>

              <p className="mt-6 max-w-2xl text-base leading-relaxed text-slate-300 sm:text-lg">
                {t.hero.subtitle}
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3.5">
                <Link
                  href="/services"
                  className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 via-blue-600 to-teal-500 px-6 py-3.5 text-sm font-semibold text-white shadow-[0_0_32px_rgba(59,130,246,0.4)] transition-transform hover:-translate-y-0.5"
                >
                  {t.hero.primary}
                  <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
                <Link
                  href="/contact"
                  className="inline-flex items-center gap-2 rounded-xl border border-white/15 bg-white/5 px-6 py-3.5 text-sm font-semibold text-slate-100 backdrop-blur-md transition-colors hover:border-teal-400/40 hover:bg-white/10"
                >
                  {t.hero.secondary}
                </Link>
              </div>

              <p className="mt-6 text-xs text-slate-400">{t.hero.note}</p>
            </motion.div>
          </div>

          {/* Animated AI Company OS Core Visual */}
          <div className="lg:col-span-5">
            <motion.div
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.6, delay: 0.1 }}
              className="glass-card relative overflow-hidden rounded-3xl p-6"
            >
              <div
                className="pointer-events-none absolute -top-16 -right-16 h-48 w-48 rounded-full bg-violet-500/25 blur-3xl"
                aria-hidden="true"
              />
              <div className="flex items-center justify-between border-b border-white/10 pb-4">
                <div className="flex items-center gap-2">
                  <Cpu className="h-4 w-4 text-teal-300" aria-hidden="true" />
                  <span className="text-xs font-semibold tracking-wide text-slate-200 uppercase">
                    {t.hero.coreLabel}
                  </span>
                </div>
                <StatusBadge status="development" />
              </div>

              <div className="mt-5 grid grid-cols-2 gap-2.5">
                {DEPT_KEYS.map((key, i) => (
                  <div
                    key={key}
                    className={`rounded-xl border border-white/10 bg-[#050b1c]/80 p-3 ${
                      i === 0 ? "col-span-2 border-violet-400/35 bg-violet-500/10" : ""
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-white">
                        {t.os.departments[key].name}
                      </span>
                      <span className="h-1.5 w-1.5 rounded-full bg-teal-400" aria-hidden="true" />
                    </div>
                    {i === 0 && (
                      <p className="mt-1 text-xs text-slate-300">
                        {t.os.departments[key].desc}
                      </p>
                    )}
                  </div>
                ))}
              </div>

              <div className="mt-5 flex items-center justify-between border-t border-white/10 pt-4 text-xs text-slate-400">
                <span>WhatsApp · Instagram · CRM</span>
                <Link
                  href="/ai-company-os"
                  className="inline-flex items-center gap-1 font-semibold text-teal-300 hover:text-teal-200"
                >
                  {t.os.cta}
                  <ArrowRight className="h-3.5 w-3.5" aria-hidden="true" />
                </Link>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* 2. SERVICES */}
      <section id="services" className="py-16 sm:py-20">
        <Reveal>
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
            <div>
              <p className="text-xs font-semibold tracking-wider text-teal-300 uppercase">
                {t.services.eyebrow}
              </p>
              <h2 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
                {t.services.title}
              </h2>
              <p className="mt-3 max-w-2xl text-sm text-slate-400 sm:text-base">
                {t.services.lead}
              </p>
            </div>
            <Link
              href="/services"
              className="inline-flex shrink-0 items-center gap-1.5 text-sm font-semibold text-teal-300 hover:text-teal-200"
            >
              {t.services.all}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </Reveal>

        <div className="mt-10">
          <ServiceGrid />
        </div>
      </section>

      {/* 3. AI COMPANY OS */}
      <section id="ai-company-os" className="py-16 sm:py-20">
        <Reveal>
          <div className="glass-card relative overflow-hidden rounded-3xl p-7 sm:p-10">
            <div
              className="pointer-events-none absolute -bottom-24 right-0 h-64 w-64 rounded-full bg-teal-400/15 blur-3xl"
              aria-hidden="true"
            />
            <div className="flex flex-wrap items-center gap-3">
              <span className="text-xs font-semibold tracking-wider text-violet-300 uppercase">
                {t.os.eyebrow}
              </span>
              <StatusBadge status="development" />
            </div>

            <div className="mt-3 flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
              <div className="max-w-2xl">
                <h2 className="text-3xl font-bold text-white sm:text-4xl">
                  {t.os.title}
                </h2>
                <p className="mt-3 text-sm leading-relaxed text-slate-300 sm:text-base">
                  {t.os.lead}
                </p>
              </div>
              <Link
                href="/ai-company-os"
                className="inline-flex shrink-0 items-center gap-2 rounded-xl bg-gradient-to-r from-violet-600 to-blue-600 px-5 py-3 text-sm font-semibold text-white hover:opacity-95"
              >
                <Layers className="h-4 w-4" aria-hidden="true" />
                {t.os.cta}
              </Link>
            </div>

            <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {DEPT_KEYS.map((key) => (
                <div
                  key={key}
                  className="rounded-2xl border border-white/10 bg-[#040a1a]/75 p-4"
                >
                  <h3 className="text-sm font-semibold text-white">
                    {t.os.departments[key].name}
                  </h3>
                  <p className="mt-1.5 text-xs leading-relaxed text-slate-400">
                    {t.os.departments[key].desc}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </Reveal>
      </section>

      {/* 4. HOW IT WORKS */}
      <section className="py-16 sm:py-20">
        <Reveal>
          <p className="text-xs font-semibold tracking-wider text-sky-300 uppercase">
            {t.how.eyebrow}
          </p>
          <h2 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
            {t.how.title}
          </h2>
        </Reveal>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {t.how.steps.map((step, i) => (
            <Reveal key={step.title} delay={i * 0.06}>
              <div className="glass-card h-full rounded-2xl p-6">
                <span className="font-mono text-xs font-bold text-teal-300">
                  0{i + 1}
                </span>
                <h3 className="mt-3 text-lg font-semibold text-white">
                  {step.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">
                  {step.desc}
                </p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* 5. WHATSAPP & INSTAGRAM INTEGRATIONS */}
      <section className="py-16 sm:py-20">
        <Reveal>
          <div className="glass-card rounded-3xl p-7 sm:p-10">
            <div className="max-w-2xl">
              <p className="text-xs font-semibold tracking-wider text-teal-300 uppercase">
                {t.integrations.eyebrow}
              </p>
              <h2 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
                {t.integrations.title}
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-300 sm:text-base">
                {t.integrations.lead}
              </p>
            </div>

            <div className="mt-8 grid gap-5 md:grid-cols-2">
              <div className="rounded-2xl border border-teal-400/20 bg-[#050e1c]/80 p-6">
                <div className="flex items-center justify-between gap-3">
                  <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-teal-400/15 text-teal-300">
                    <MessageCircle className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <StatusBadge status="development" />
                </div>
                <h3 className="mt-4 text-lg font-semibold text-white">
                  {t.integrations.whatsapp.name}
                </h3>
                <p className="mt-2 text-sm text-slate-400">
                  {t.integrations.whatsapp.desc}
                </p>
              </div>

              <div className="rounded-2xl border border-violet-400/20 bg-[#0b0a1f]/80 p-6">
                <div className="flex items-center justify-between gap-3">
                  <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-violet-500/15 text-violet-300">
                    <MessageSquare className="h-5 w-5" aria-hidden="true" />
                  </span>
                  <StatusBadge status="development" />
                </div>
                <h3 className="mt-4 text-lg font-semibold text-white">
                  {t.integrations.instagram.name}
                </h3>
                <p className="mt-2 text-sm text-slate-400">
                  {t.integrations.instagram.desc}
                </p>
              </div>
            </div>

            <p className="mt-6 flex items-center gap-2 text-xs text-slate-400">
              <ShieldCheck className="h-4 w-4 shrink-0 text-teal-300" aria-hidden="true" />
              {t.integrations.disclaimer}
            </p>
          </div>
        </Reveal>
      </section>

      {/* 6. USE CASES */}
      <section className="py-16 sm:py-20">
        <Reveal>
          <p className="text-xs font-semibold tracking-wider text-violet-300 uppercase">
            {t.useCases.eyebrow}
          </p>
          <h2 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
            {t.useCases.title}
          </h2>
          <p className="mt-3 max-w-2xl text-sm text-slate-400 sm:text-base">
            {t.useCases.lead}
          </p>
        </Reveal>

        <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {t.useCases.items.map((item, idx) => (
            <Reveal key={item.title} delay={Math.min(idx * 0.05, 0.2)}>
              <div className="glass-card glass-card-hover h-full rounded-2xl p-6">
                <h3 className="text-base font-semibold text-white">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">
                  {item.desc}
                </p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* 7. ABOUT */}
      <section id="about" className="py-16 sm:py-20">
        <Reveal>
          <div className="grid gap-10 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <p className="text-xs font-semibold tracking-wider text-teal-300 uppercase">
                {t.about.eyebrow}
              </p>
              <h2 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
                {t.about.title}
              </h2>
              <p className="mt-4 text-base text-slate-200">{t.about.lead}</p>
              <div className="mt-4 space-y-3 text-sm leading-relaxed text-slate-400">
                {t.about.body.map((p) => (
                  <p key={p}>{p}</p>
                ))}
              </div>
            </div>

            <div className="grid gap-4 lg:col-span-6">
              {t.about.values.map((v) => (
                <div key={v.title} className="glass-card rounded-2xl p-5">
                  <h3 className="text-base font-semibold text-white">{v.title}</h3>
                  <p className="mt-1.5 text-sm text-slate-400">{v.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </Reveal>
      </section>

      {/* 8. FAQ */}
      <section id="faq" className="py-16 sm:py-20">
        <Reveal>
          <div className="max-w-3xl">
            <p className="text-xs font-semibold tracking-wider text-sky-300 uppercase">
              {t.faq.eyebrow}
            </p>
            <h2 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
              {t.faq.title}
            </h2>
          </div>
          <div className="mt-8">
            <FaqAccordion />
          </div>
        </Reveal>
      </section>

      {/* 9. CONTACT */}
      <section id="contact" className="py-16 pb-24 sm:py-20 sm:pb-28">
        <Reveal>
          <div className="grid gap-10 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <p className="text-xs font-semibold tracking-wider text-teal-300 uppercase">
                {t.contact.eyebrow}
              </p>
              <h2 className="mt-2 text-3xl font-bold text-white sm:text-4xl">
                {t.contact.title}
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-slate-400 sm:text-base">
                {t.contact.lead}
              </p>

              <div className="mt-6 space-y-3 text-sm text-slate-300">
                <div className="flex items-center gap-2.5">
                  <MapPin className="h-4 w-4 text-teal-300" aria-hidden="true" />
                  <span>
                    <strong className="text-white">{t.contact.locationLabel}:</strong>{" "}
                    {siteConfig.location[locale]}
                  </span>
                </div>
                <div className="flex items-center gap-2.5">
                  <Mail className="h-4 w-4 text-violet-300" aria-hidden="true" />
                  <span>
                    <strong className="text-white">{t.contact.emailLabel}:</strong>{" "}
                    {siteConfig.contactEmail ? (
                      <a
                        href={`mailto:${siteConfig.contactEmail}`}
                        className="text-teal-300 hover:underline"
                      >
                        {siteConfig.contactEmail}
                      </a>
                    ) : (
                      <span className="text-slate-400">{t.contact.emailPending}</span>
                    )}
                  </span>
                </div>
                <p className="text-xs text-slate-500">{t.contact.whatsappNote}</p>
              </div>
            </div>

            <div className="lg:col-span-7">
              <ContactForm />
            </div>
          </div>
        </Reveal>
      </section>
    </div>
  );
}
