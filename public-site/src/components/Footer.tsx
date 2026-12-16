"use client";

import Link from "next/link";
import { AtSign, Mail, MapPin } from "lucide-react";
import { PRICING_PUBLIC } from "@/config/pricing";
import { siteConfig } from "@/config/site";
import { EXTRA_NAV } from "@/content/pages/nav";
import { useLanguage } from "@/i18n/language-context";
import { hasWhatsApp, whatsappHref } from "@/lib/whatsapp";
import { Logo } from "./Logo";

export function Footer() {
  const { locale, t } = useLanguage();
  const year = 2026;

  return (
    <footer className="relative z-10 mt-auto border-t border-white/10 bg-[#0a0908]/85 backdrop-blur-md">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="grid gap-10 md:grid-cols-4">
          <div className="md:col-span-1">
            <Logo size="sm" />
            <p className="mt-3 text-sm leading-relaxed text-slate-400">
              {t.footer.tagline}
            </p>
            <p className="mt-2 inline-flex items-center gap-1.5 text-xs text-slate-400">
              <MapPin className="h-3.5 w-3.5 text-teal-400" aria-hidden="true" />
              {siteConfig.location[locale]} · {t.footer.company}
            </p>
            {siteConfig.instagramUrl && (
              <p className="mt-2">
                <a
                  href={siteConfig.instagramUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-sky-300 hover:underline"
                >
                  <AtSign className="h-3.5 w-3.5" aria-hidden="true" />
                  Instagram: {siteConfig.instagramHandle}
                </a>
              </p>
            )}
            {siteConfig.contactEmail && (
              <p className="mt-2">
                <a
                  href={`mailto:${siteConfig.contactEmail}`}
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-teal-300 hover:underline"
                >
                  <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                  {siteConfig.contactEmail}
                </a>
              </p>
            )}
          </div>

          <div>
            <h2 className="text-xs font-semibold tracking-wider text-slate-300 uppercase">
              {t.footer.product}
            </h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-400">
              <li>
                <Link href="/bul" className="hover:text-white">
                  {locale === "en" ? "Find my demo" : "Bana uygun demo"}
                </Link>
              </li>
              <li>
                <Link href="/ornekler" className="hover:text-white">
                  {t.nav.examples}
                </Link>
              </li>
              <li>
                <Link href="/services" className="hover:text-white">
                  {t.nav.services}
                </Link>
              </li>
              <li>
                <Link href={EXTRA_NAV.sektorler.href} className="hover:text-white">
                  {EXTRA_NAV.sektorler.label[locale]}
                </Link>
              </li>
              {PRICING_PUBLIC && (
                <li>
                  <Link href="/fiyatlar" className="hover:text-white">
                    {t.nav.pricing}
                  </Link>
                </li>
              )}
              <li>
                <Link href="/yorum-asistani" className="hover:text-white">
                  {t.footer.reviewAssistant}
                </Link>
              </li>
              <li>
                <Link href="/ai-company-os" className="hover:text-white">
                  {t.nav.os}
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h2 className="text-xs font-semibold tracking-wider text-slate-300 uppercase">
              {t.footer.companyTitle}
            </h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-400">
              <li>
                <Link href="/about" className="hover:text-white">
                  {t.nav.about}
                </Link>
              </li>
              <li>
                <Link href={EXTRA_NAV.surec.href} className="hover:text-white">
                  {EXTRA_NAV.surec.label[locale]}
                </Link>
              </li>
              <li>
                <Link href={EXTRA_NAV.sss.href} className="hover:text-white">
                  {EXTRA_NAV.sss.label[locale]}
                </Link>
              </li>
              <li>
                <Link href="/contact" className="hover:text-white">
                  {t.nav.contact}
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h2 className="text-xs font-semibold tracking-wider text-slate-300 uppercase">
              {t.footer.legal}
            </h2>
            <ul className="mt-3 space-y-2 text-sm text-slate-400">
              <li>
                <Link href="/privacy-policy" className="hover:text-white">
                  {t.footer.privacy}
                </Link>
              </li>
              <li>
                <Link href="/terms-of-service" className="hover:text-white">
                  {t.footer.terms}
                </Link>
              </li>
              <li>
                <Link href="/data-deletion" className="hover:text-white">
                  {t.footer.deletion}
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-10 flex flex-col items-start justify-between gap-3 border-t border-white/10 pt-6 text-xs text-slate-500 sm:flex-row sm:items-center">
          <p>
            © {year} {siteConfig.name}. {t.footer.rights}
          </p>
          {hasWhatsApp() ? (
            <p>
              <a
                href={
                  whatsappHref(
                    locale === "tr"
                      ? "Merhaba, ButikAI hizmetleri hakkında bilgi almak istiyorum."
                      : "Hello, I would like to learn about ButikAI services.",
                  ) ?? "#"
                }
                target="_blank"
                rel="noopener noreferrer"
                className="font-semibold text-[#3ddc8f] hover:underline"
              >
                {t.contact.whatsappCta}
              </a>
            </p>
          ) : (
            <p>{t.contact.whatsappNote}</p>
          )}
        </div>
      </div>
    </footer>
  );
}
