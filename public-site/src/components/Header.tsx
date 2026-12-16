"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Globe, Menu, X } from "lucide-react";
import { PRICING_PUBLIC } from "@/config/pricing";
import { navRoutes } from "@/config/site";
import { EXTRA_NAV } from "@/content/pages/nav";
import { useLanguage } from "@/i18n/language-context";
import { Logo } from "./Logo";
import { WhatsAppButton } from "./WhatsAppButton";

export function Header() {
  const { locale, t, setLocale } = useLanguage();
  const pathname = usePathname();
  const [open, setOpen] = useState(false);
  const [isScrolled, setIsScrolled] = useState(false);
  // Süreç birincil gezintide; SSS ve Sektörler altbilgide (kalabalık olmasın).
  const links = [
    ...navRoutes.slice(0, 4).map((r) => ({ href: r.href, label: t.nav[r.key] as string })),
    { href: EXTRA_NAV.surec.href, label: EXTRA_NAV.surec.label[locale] },
    ...navRoutes.slice(4).map((r) => ({ href: r.href, label: t.nav[r.key] as string })),
  ].filter((link) => PRICING_PUBLIC || link.href !== "/fiyatlar");

  // Transparent over the opening scene; a frosted bar once the page moves.
  useEffect(() => {
    const onScroll = () => setIsScrolled(window.scrollY > 24);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    if (!open) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);

  return (
    <>
      <a
        href="#main-content"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-teal-400 focus:px-4 focus:py-2 focus:text-sm focus:font-semibold focus:text-slate-950"
      >
        {t.nav.skip}
      </a>
      <header
        className={`sticky top-0 z-40 border-b transition-[background-color,border-color] duration-500 ${
          isScrolled || open
            ? "border-white/10 bg-[#0d0b0a]/72 backdrop-blur-xl"
            : "border-transparent bg-transparent"
        }`}
      >
        <div className="mx-auto flex max-w-6xl items-center justify-between gap-4 px-4 py-3.5 sm:px-6">
          <Logo />

          <nav aria-label="Primary" className="hidden items-center gap-1 xl:flex">
            {links.map((route) => {
              const active = pathname === route.href;
              return (
                <Link
                  key={route.href}
                  href={route.href}
                  className={`rounded-lg px-3.5 py-2 text-sm font-medium whitespace-nowrap transition-colors ${
                    active
                      ? "bg-white/10 text-white"
                      : "text-slate-300 hover:bg-white/5 hover:text-white"
                  }`}
                  aria-current={active ? "page" : undefined}
                >
                  {route.label}
                </Link>
              );
            })}
          </nav>

          <div className="hidden items-center gap-3 xl:flex">
            <div
              className="inline-flex items-center rounded-lg border border-white/10 bg-white/5 p-0.5 text-xs font-semibold"
              role="group"
              aria-label={t.nav.language}
            >
              <Globe className="mx-1.5 h-3.5 w-3.5 text-slate-400" aria-hidden="true" />
              <button
                type="button"
                onClick={() => setLocale("tr")}
                className={`rounded-md px-2 py-1 transition-colors ${
                  locale === "tr"
                    ? "bg-[var(--ink)] text-[var(--deep)]"
                    : "text-slate-300 hover:text-white"
                }`}
                aria-pressed={locale === "tr"}
              >
                TR
              </button>
              <button
                type="button"
                onClick={() => setLocale("en")}
                className={`rounded-md px-2 py-1 transition-colors ${
                  locale === "en"
                    ? "bg-[var(--ink)] text-[var(--deep)]"
                    : "text-slate-300 hover:text-white"
                }`}
                aria-pressed={locale === "en"}
              >
                EN
              </button>
            </div>

            <WhatsAppButton
              variant="icon"
              message={
                locale === "tr"
                  ? "Merhaba, ButikAI hizmetleri hakkında bilgi almak istiyorum."
                  : "Hello, I would like to learn about ButikAI services."
              }
            />

            <Link
              href="/contact"
              className="whitespace-nowrap rounded-full bg-[var(--ink)] px-4 py-2 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white"
            >
              {t.nav.cta}
            </Link>
          </div>

          <div className="flex items-center gap-2 xl:hidden">
            <button
              type="button"
              onClick={() => setLocale(locale === "tr" ? "en" : "tr")}
              className="inline-flex items-center gap-1 rounded-lg border border-white/15 bg-white/5 px-2.5 py-1.5 text-xs font-semibold text-slate-200"
              aria-label={t.nav.language}
            >
              <Globe className="h-3.5 w-3.5 text-teal-300" aria-hidden="true" />
              {locale.toUpperCase()}
            </button>
            <button
              type="button"
              onClick={() => setOpen((v) => !v)}
              className="inline-flex items-center justify-center rounded-lg border border-white/15 bg-white/5 p-2 text-slate-100"
              aria-expanded={open}
              aria-controls="mobile-nav"
              aria-label={open ? t.nav.close : t.nav.menu}
            >
              {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {open && (
          <nav
            id="mobile-nav"
            aria-label="Mobile"
            className="border-t border-white/10 bg-[#120f0d]/95 px-4 py-4 backdrop-blur-xl xl:hidden"
          >
            <div className="flex flex-col gap-1.5">
              {links.map((route) => {
                const active = pathname === route.href;
                return (
                  <Link
                    key={route.href}
                    href={route.href}
                    onClick={() => setOpen(false)}
                    className={`rounded-lg px-3.5 py-2.5 text-sm font-medium ${
                      active
                        ? "bg-white/10 text-white"
                        : "text-slate-300 hover:bg-white/5 hover:text-white"
                    }`}
                    aria-current={active ? "page" : undefined}
                  >
                    {route.label}
                  </Link>
                );
              })}
              <Link
                href="/contact"
                onClick={() => setOpen(false)}
                className="mt-2 rounded-full bg-[var(--ink)] px-4 py-2.5 text-center text-sm font-semibold text-[var(--deep)] hover:bg-white"
              >
                {t.nav.cta}
              </Link>
              <WhatsAppButton
                variant="outline"
                className="mt-1 w-full"
                message={
                  locale === "tr"
                    ? "Merhaba, ButikAI hizmetleri hakkında bilgi almak istiyorum."
                    : "Hello, I would like to learn about ButikAI services."
                }
              />
            </div>
          </nav>
        )}
      </header>
    </>
  );
}
