"use client";

import { AtSign, Mail, MapPin, ShieldAlert } from "lucide-react";
import { siteConfig } from "@/config/site";
import { useLanguage } from "@/i18n/language-context";
import { hasWhatsApp } from "@/lib/whatsapp";
import { ContactForm } from "./ContactForm";
import { Reveal } from "./Reveal";
import { WhatsAppButton } from "./WhatsAppButton";

export function ContactPageClient() {
  const { locale, t } = useLanguage();

  return (
    <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-24">
      <Reveal>
        <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase">
          {t.contact.eyebrow}
        </p>
        <h1 className="mt-4 max-w-3xl text-[clamp(2.2rem,5.2vw,4.2rem)] leading-[1.02] font-semibold text-[var(--ink)]">
          {t.contact.title}
        </h1>
        <p className="mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
          {t.contact.lead}
        </p>
      </Reveal>

      <div className="mt-12 grid gap-10 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-5">
          <div className="editorial-panel rounded-2xl p-6">
            <h2 className="text-base font-semibold text-white">{siteConfig.name}</h2>
            <p className="mt-1.5 text-sm text-slate-400">{t.footer.tagline}</p>

            <dl className="mt-5 space-y-3 text-sm">
              <div className="flex items-start gap-2.5">
                <MapPin className="mt-0.5 h-4 w-4 shrink-0 text-teal-300" aria-hidden="true" />
                <div>
                  <dt className="text-xs font-semibold text-slate-400">
                    {t.contact.locationLabel}
                  </dt>
                  <dd className="text-slate-200">
                    {siteConfig.location[locale]} · {t.footer.company}
                  </dd>
                </div>
              </div>

              <div className="flex items-start gap-2.5">
                <AtSign className="mt-0.5 h-4 w-4 shrink-0 text-sky-300" aria-hidden="true" />
                <div>
                  <dt className="text-xs font-semibold text-slate-400">
                    Instagram
                  </dt>
                  <dd className="text-slate-200">
                    <a
                      href={siteConfig.instagramUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-sky-300 hover:underline"
                    >
                      {siteConfig.instagramHandle}
                    </a>
                  </dd>
                </div>
              </div>

              <div className="flex items-start gap-2.5">
                <Mail className="mt-0.5 h-4 w-4 shrink-0 text-violet-300" aria-hidden="true" />
                <div>
                  <dt className="text-xs font-semibold text-slate-400">
                    {t.contact.emailLabel}
                  </dt>
                  <dd className="text-slate-200">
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
                  </dd>
                </div>
              </div>
            </dl>
          </div>

          {hasWhatsApp() ? (
            <div className="rounded-2xl border border-[#1f9d63]/35 bg-[#1f9d63]/10 p-4">
              <p className="text-sm font-semibold text-slate-100">{t.contact.whatsappCta}</p>
              <p className="mt-1 text-xs leading-relaxed text-slate-400">
                {locale === "tr"
                  ? "En hızlı yol: işletmeni tek mesajla anlat, aynı gün dönüş yapalım."
                  : "Fastest route: describe your business in one message and we reply the same day."}
              </p>
              <WhatsAppButton
                className="mt-3"
                message={
                  locale === "tr"
                    ? "Merhaba, ButikAI hizmetleri hakkında bilgi almak istiyorum."
                    : "Hello, I would like to learn about ButikAI services."
                }
              />
            </div>
          ) : (
            <div className="flex items-start gap-2.5 rounded-2xl border border-white/10 bg-white/5 p-4 text-xs leading-relaxed text-slate-400">
              <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-sky-300" aria-hidden="true" />
              <span>{t.contact.whatsappNote}</span>
            </div>
          )}
        </div>

        <div className="lg:col-span-7">
          <ContactForm />
        </div>
      </div>
    </div>
  );
}
