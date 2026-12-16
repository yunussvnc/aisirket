"use client";

import { Fragment, useCallback, useEffect, useState, type CSSProperties, type ReactNode } from "react";
import Link from "next/link";
import { ArrowRight, Pause, Play, ShieldCheck } from "lucide-react";
import { ALL_SCENES, CHAPTER_SCENES, SHOWCASE, type SectorKey } from "@/config/scenes";
import credits from "@/config/scene-credits.json";
import { AUDIT_OFFER, PRICING_PUBLIC, formatTry, pick as pickText } from "@/config/pricing";
import { FEATURED_KEYS, HOME_BUILD, HOME_CTA, HOME_PROOF, OS_ROLES } from "@/content/home-sections";
import { KEY_TO_SLUG, type ServiceKey } from "@/content/service-catalog";
import { useLanguage } from "@/i18n/language-context";
import { CineStage } from "./CineStage";
import { ContactForm } from "./ContactForm";
import { FaqAccordion } from "./FaqAccordion";
import { ServiceGrid } from "./ServiceGrid";
import { StatusBadge } from "./StatusBadge";
import { WhatsAppButton } from "./WhatsAppButton";

/** The ten services the cinematic chapter has always shown; the new ones live in "What we can build" below it. */
const CORE_KEYS: ServiceKey[] = ["factory", "web", "whatsapp", "instagram", "appointments", "crm", "social", "process", "agents", "callcenter"];
const DEPT_KEYS = ["ceo", "sales", "marketing", "support", "dev", "finance", "ops"] as const;
const CHAPTER_IDS = ["baslangic", "vitrin", "hizmetler", "ai-company-os", "surec", "iletisim"] as const;
const SHOWCASE_CHAPTER = 1;
const AUTOPLAY_MS = 4200;

/** Photo file stem prefix → sector, for the stage caption. */
const SECTOR_OF_FILE: [string, SectorKey][] = [
  ["kafe", "kafe"],
  ["restoran", "restoran"],
  ["butik-otel", "otel"],
  ["pilates", "pilates"],
  ["dis-klinigi", "klinik"],
  ["mimarlik", "mimarlik"],
];

const usedFiles = new Set(ALL_SCENES.map((s) => s.file));
const usedCredits = credits.filter((c) => usedFiles.has(c.file)).filter(
  (c, idx, arr) => arr.findIndex((x) => x.photographer === c.photographer) === idx
);

const delay = (s: number): CSSProperties => ({ transitionDelay: `${s}s` });

/** Splits "plain *accent* plain" into words that rise in one by one; *…* renders as <em>. */
function Words({ text }: { text: string }) {
  let n = 0;
  return (
    <>
      {text.split("*").map((part, i) => {
        const words = part.split(/\s+/).filter(Boolean).map((w) => {
          const k = n++;
          // The space sits outside the inline-block word, or it would collapse.
          return (
            <Fragment key={k}>
              <span className="word">
                <span style={delay(0.15 + k * 0.07)}>{w}</span>
              </span>{" "}
            </Fragment>
          );
        });
        return i % 2 ? <em key={i}>{words}</em> : <span key={i}>{words}</span>;
      })}
    </>
  );
}

interface ChapterProps {
  index: number;
  scene: string;
  isDim?: boolean;
  className?: string;
  children: ReactNode;
}

function Chapter({ index, scene, isDim = false, className = "", children }: ChapterProps) {
  return (
    <section
      id={CHAPTER_IDS[index]}
      data-scene={scene}
      data-dim={String(isDim)}
      className={`relative flex min-h-[100svh] scroll-mt-16 items-center px-5 py-24 sm:px-10 lg:px-16 ${className}`}
    >
      <div data-reveal className="mx-auto w-full max-w-6xl">
        {children}
      </div>
    </section>
  );
}

const eyebrowCls = "rise text-[11px] font-semibold tracking-[0.18em] text-[var(--accent)] uppercase";
const h2Cls = "mt-4 text-[clamp(2.1rem,4.6vw,3.8rem)] leading-[1.02] font-semibold text-[var(--ink)]";
const leadCls = "rise mt-5 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg";

export function HomeClient() {
  const { locale, t } = useLanguage();
  const h = t.home;
  const [chapter, setChapter] = useState(0);
  const [sceneFile, setSceneFile] = useState<string>(CHAPTER_SCENES.hero.file);
  const [picked, setPicked] = useState(0);
  const [isAutoplay, setIsAutoplay] = useState(true);
  // Once the plain sections start, the fixed cinematic chrome (frame, chapter rail) steps aside.
  const [inPlain, setInPlain] = useState(false);

  useEffect(() => {
    const el = document.getElementById("home-plain");
    if (!el) return;
    const check = () => setInPlain(el.getBoundingClientRect().top < window.innerHeight * 0.6);
    check();
    window.addEventListener("scroll", check, { passive: true });
    window.addEventListener("resize", check);
    return () => {
      window.removeEventListener("scroll", check);
      window.removeEventListener("resize", check);
    };
  }, []);

  const handleChapter = useCallback((i: number) => setChapter(i), []);
  const handleScene = useCallback((f: string) => setSceneFile(f), []);

  // The showcase changes on its own while it is on screen, until the visitor picks or pauses.
  useEffect(() => {
    if (chapter !== SHOWCASE_CHAPTER || !isAutoplay) return;
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (mq.matches) return;
    const id = window.setInterval(() => setPicked((p) => (p + 1) % SHOWCASE.length), AUTOPLAY_MS);
    const onChange = () => {
      if (mq.matches) window.clearInterval(id);
    };
    mq.addEventListener("change", onChange);
    return () => {
      window.clearInterval(id);
      mq.removeEventListener("change", onChange);
    };
  }, [chapter, isAutoplay]);

  const sceneIndex = Math.max(0, ALL_SCENES.findIndex((s) => s.file === sceneFile));
  const scene = ALL_SCENES[sceneIndex];
  const sector = SECTOR_OF_FILE.find(([prefix]) => sceneFile.startsWith(prefix))?.[1] ?? "restoran";
  const go = (i: number) => {
    const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    document.getElementById(CHAPTER_IDS[i])?.scrollIntoView({ behavior: reduce ? "auto" : "smooth" });
  };
  const pick = (i: number) => {
    setIsAutoplay(false);
    setPicked(i);
  };

  return (
    <div className="relative z-10 -mt-16">
      <CineStage onChapter={handleChapter} onScene={handleScene} />

      <div className="frame" aria-hidden="true" style={{ opacity: inPlain ? 0 : undefined, transition: "opacity 0.3s" }}>
        <div className="frame-read" />
      </div>
      <p className="caption" data-testid="caption" style={{ opacity: chapter <= SHOWCASE_CHAPTER ? 1 : 0 }}>
        <span className="num">{String(sceneIndex + 1).padStart(2, "0")}</span>
        <span>
          {h.sceneLabel} · <b>{h.showcase.sectors[sector]}</b> · {h.transitions[scene.transition]}
        </span>
      </p>
      <nav
        className="chapter-index"
        aria-label={t.nav.menu}
        style={{ opacity: inPlain ? 0 : undefined, pointerEvents: inPlain ? "none" : undefined, transition: "opacity 0.3s" }}
      >
        {h.chapters.map((label, i) => (
          <button
            key={CHAPTER_IDS[i]}
            type="button"
            onClick={() => go(i)}
            aria-current={i === chapter ? "true" : "false"}
          >
            <span>{label}</span>
            <i />
          </button>
        ))}
      </nav>

      {/* 1. Opening */}
      <Chapter index={0} scene={CHAPTER_SCENES.hero.file} className="items-end pt-32 pb-28 sm:pb-32">
        <p className={eyebrowCls}>{h.eyebrow}</p>
        <h1
          data-words
          className="mt-5 max-w-4xl text-[clamp(2.7rem,7.4vw,6.4rem)] leading-[0.96] font-semibold text-[var(--ink)]"
        >
          <Words text={h.title} />
        </h1>
        <p className={leadCls} style={delay(0.55)}>
          {h.subtitle}
        </p>
        <div className="rise mt-9 flex flex-wrap items-center gap-3" style={delay(0.7)}>
          <a
            href="#vitrin"
            onClick={(e) => {
              e.preventDefault();
              go(SHOWCASE_CHAPTER);
            }}
            className="inline-flex min-h-12 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white"
          >
            {h.primary}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </a>
          <Link
            href="/contact"
            className="inline-flex min-h-12 items-center rounded-full border border-white/25 bg-black/10 px-6 text-sm font-semibold text-[var(--ink)] backdrop-blur-md transition-colors hover:border-[var(--accent)]"
          >
            {h.secondary}
          </Link>
        </div>
        <div className="rise mt-5" style={delay(0.85)}>
          <Link
            href="/hizmetler/fabrika-b2b"
            className="inline-flex min-h-11 max-w-full items-center gap-2.5 rounded-full border border-[var(--accent)]/45 bg-[#191310]/80 px-4 py-2 text-xs font-medium text-[var(--ink)] backdrop-blur-md transition-colors hover:border-[var(--accent)] hover:bg-[#221914] sm:text-sm"
          >
            <span className="shrink-0 rounded-full bg-[var(--accent)] px-2 py-0.5 font-mono text-[10px] font-bold tracking-wider text-[var(--deep)] uppercase">
              {locale === "en" ? "New" : "Yeni"}
            </span>
            <span className="min-w-0 leading-snug">
              {locale === "en"
                ? "24/7 Factory & Wholesale WhatsApp Sales Demo"
                : "Fabrika & Toptan 7/24 WhatsApp Satış Demosunu Dene"}
            </span>
            <ArrowRight className="h-3.5 w-3.5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
          </Link>
        </div>
      </Chapter>

      {/* 2. Showcase: every sector enters with its own motion */}
      <Chapter index={1} scene={SHOWCASE[picked].scene.file} className="py-20 pb-28 sm:py-24">
        <div className="max-w-xl">
          <p className={eyebrowCls}>{h.showcase.eyebrow}</p>
          <h2 data-words className={h2Cls}>
            <Words text={h.showcase.title} />
          </h2>
          <p className={leadCls} style={delay(0.4)}>
            {h.showcase.lead}
          </p>
          <div className="rise mt-6" style={delay(0.5)} role="group" aria-label={h.showcase.eyebrow}>
            {SHOWCASE.map(({ key, scene: s }, i) => (
              <button
                key={key}
                type="button"
                className="pick"
                aria-pressed={i === picked}
                onClick={() => pick(i)}
              >
                <span className="n">{String(i + 1).padStart(2, "0")}</span>
                <span className="name">{h.showcase.sectors[key]}</span>
                <span className="how">{h.transitions[s.transition]}</span>
              </button>
            ))}
          </div>
          <div className="rise mt-6 flex flex-wrap items-center gap-3" style={delay(0.55)}>
            <a
              href={`/ornekler/${SHOWCASE[picked].demo}`}
              className="inline-flex min-h-12 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white"
            >
              {t.examples.openShowcase}: {h.showcase.sectors[SHOWCASE[picked].key]}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </a>
            <button
              type="button"
              onClick={() => setIsAutoplay((v) => !v)}
              className="inline-flex min-h-12 items-center gap-2 rounded-full border border-white/20 px-4 text-xs font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)]"
            >
              {isAutoplay ? <Pause className="h-3.5 w-3.5" aria-hidden="true" /> : <Play className="h-3.5 w-3.5" aria-hidden="true" />}
              {isAutoplay ? h.showcase.pause : h.showcase.play}
            </button>
          </div>
          <p className="rise mt-4 max-w-md text-xs leading-relaxed text-[var(--ink-faint)]" style={delay(0.6)}>
            {h.showcase.note}
          </p>
        </div>
      </Chapter>

      {/* 3. Services */}
      <Chapter index={2} scene={CHAPTER_SCENES.services.file} isDim>
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div>
            <p className={eyebrowCls}>{t.services.eyebrow}</p>
            <h2 data-words className={h2Cls}>
              <Words text={h.servicesTitle} />
            </h2>
            <p className={leadCls} style={delay(0.4)}>
              {t.services.lead}
            </p>
          </div>
          <Link
            href="/services"
            className="rise inline-flex min-h-11 shrink-0 items-center gap-1.5 text-sm font-semibold text-[var(--accent)] hover:text-[var(--ink)]"
          >
            {t.services.all}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
        <div className="mt-10">
          <ServiceGrid keys={CORE_KEYS} />
        </div>
      </Chapter>

      {/* 4. AI Company OS */}
      <Chapter index={3} scene={CHAPTER_SCENES.os.file} isDim>
        <div className="flex flex-wrap items-center gap-3">
          <p className={eyebrowCls}>{t.os.eyebrow}</p>
          <span className="rise">
            <StatusBadge status="development" />
          </span>
        </div>
        <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
          <div className="max-w-2xl">
            <h2 data-words className={h2Cls}>
              <Words text={h.osTitle} />
            </h2>
            <p className={leadCls} style={delay(0.4)}>
              {t.os.lead}
            </p>
          </div>
          <Link
            href="/ai-company-os"
            className="rise inline-flex min-h-12 shrink-0 items-center gap-2 self-start rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white lg:self-end"
          >
            {t.os.cta}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </div>
        <ol className="mt-10 grid gap-px overflow-hidden rounded-2xl border border-white/10 bg-white/10 sm:grid-cols-2 lg:grid-cols-4">
          {DEPT_KEYS.map((key, i) => (
            <li
              key={key}
              className={`rise bg-[#15110f]/85 p-5 backdrop-blur-md ${i === 0 ? "sm:col-span-2" : ""}`}
              style={delay(0.2 + i * 0.05)}
            >
              <span className="text-[11px] tracking-[0.14em] text-[var(--ink-faint)] tabular-nums">
                {String(i + 1).padStart(2, "0")}
              </span>
              <h3 className="mt-2 text-base font-semibold text-[var(--ink)]">{t.os.departments[key].name}</h3>
              <p className="mt-1.5 text-sm leading-relaxed text-[var(--ink-soft)]">{t.os.departments[key].desc}</p>
            </li>
          ))}
        </ol>
      </Chapter>

      {/* 5. Process */}
      <Chapter index={4} scene={CHAPTER_SCENES.process.file} isDim>
        <p className={eyebrowCls}>{t.how.eyebrow}</p>
        <h2 data-words className={`${h2Cls} max-w-3xl`}>
          <Words text={h.processTitle} />
        </h2>
        <div className="mt-12" data-steps>
          <div className="steps-line" />
          <ol className="grid gap-8 pt-8 sm:grid-cols-2 lg:grid-cols-4">
            {t.how.steps.map((step, i) => (
              <li key={step.title} className="rise" style={delay(0.15 + i * 0.1)}>
                <span className="font-serif text-4xl text-[var(--accent)]">0{i + 1}</span>
                <h3 className="mt-3 text-lg font-semibold text-[var(--ink)]">{step.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">{step.desc}</p>
              </li>
            ))}
          </ol>
        </div>
        <p className="rise mt-12 flex max-w-3xl items-start gap-2.5 text-sm leading-relaxed text-[var(--ink-soft)]">
          <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
          {t.integrations.disclaimer}
        </p>
      </Chapter>

      {/* 6. FAQ and contact */}
      <Chapter index={5} scene={CHAPTER_SCENES.contact.file} isDim className="pb-32">
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <p className={eyebrowCls}>{t.contact.eyebrow}</p>
            <h2 data-words className={h2Cls}>
              <Words text={h.contactTitle} />
            </h2>
            <p className={leadCls} style={delay(0.4)}>
              {t.contact.lead}
            </p>
            <div className="rise mt-10" style={delay(0.5)}>
              <p className="text-[11px] font-semibold tracking-[0.18em] text-[var(--ink-faint)] uppercase">
                {t.faq.title}
              </p>
              <div className="mt-4">
                <FaqAccordion />
              </div>
            </div>
          </div>
          <div className="rise lg:col-span-7" style={delay(0.3)}>
            <ContactForm />
          </div>
        </div>
      </Chapter>

      {/* After the cinematic story: plain sections on a solid ground, so they never fight the stage */}
      <div id="home-plain" className="relative bg-[var(--deep)]">
        {/* What we can build */}
        <section aria-labelledby="home-build" className="mx-auto max-w-6xl px-5 py-20 sm:px-10 sm:py-24 lg:px-16">
          <p className={eyebrowCls.replace("rise ", "")}>{pickText(HOME_BUILD.eyebrow, locale)}</p>
          <h2 id="home-build" className={`${h2Cls} max-w-3xl`}>
            {pickText(HOME_BUILD.title, locale)}
          </h2>
          <p className={leadCls.replace("rise ", "")}>{pickText(HOME_BUILD.lead, locale)}</p>
          <ul className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {FEATURED_KEYS.map((key) => {
              const item = t.services.items[key];
              const slug = KEY_TO_SLUG[key];
              return (
                <li key={key}>
                  <Link
                    href={`/hizmetler/${slug}`}
                    className="group flex h-full flex-col justify-between rounded-2xl border border-white/10 bg-[#14110f]/80 p-5 transition-colors hover:border-[var(--accent)]/45"
                  >
                    <span>
                      <span className="block text-base font-semibold text-[var(--ink)]">{item.title}</span>
                      <span className="mt-2 block text-sm leading-relaxed text-[var(--ink-soft)]">{item.desc}</span>
                    </span>
                    <span className="mt-4 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--accent)]">
                      {pickText(HOME_BUILD.open, locale)}
                      <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" aria-hidden="true" />
                    </span>
                  </Link>
                </li>
              );
            })}
          </ul>
          <Link
            href="/services"
            className="mt-8 inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-[var(--accent)] hover:text-[var(--ink)]"
          >
            {pickText(HOME_BUILD.all, locale)}
            <ArrowRight className="h-4 w-4" aria-hidden="true" />
          </Link>
        </section>

        {/* Proof: only facts verifiable in the repository */}
        <section aria-labelledby="home-proof" className="border-t border-white/10 bg-[var(--deep-2)]">
          <div className="mx-auto max-w-6xl px-5 py-20 sm:px-10 sm:py-24 lg:px-16">
            <p className={eyebrowCls.replace("rise ", "")}>{pickText(HOME_PROOF.eyebrow, locale)}</p>
            <h2 id="home-proof" className={`${h2Cls} max-w-3xl`}>
              {pickText(HOME_PROOF.title, locale)}
            </h2>
            <p className={leadCls.replace("rise ", "")}>{pickText(HOME_PROOF.lead, locale)}</p>
            <div className="mt-10 grid gap-4 lg:grid-cols-3">
              {[
                [HOME_PROOF.rolesTitle, HOME_PROOF.rolesText],
                [HOME_PROOF.gatesTitle, HOME_PROOF.gatesText],
                [HOME_PROOF.sendTitle, HOME_PROOF.sendText],
              ].map(([title, text]) => (
                <div key={title.tr} className="rounded-2xl border border-white/10 bg-white/[0.03] p-6">
                  <h3 className="text-lg font-semibold text-[var(--ink)]">{pickText(title, locale)}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">{pickText(text, locale)}</p>
                </div>
              ))}
            </div>
            <ul className="mt-6 flex flex-wrap gap-2" aria-label={pickText(HOME_PROOF.rolesTitle, locale)}>
              {OS_ROLES.map((role) => (
                <li
                  key={role.tr}
                  className="rounded-full border border-white/12 bg-white/[0.03] px-3 py-1 text-xs text-[var(--ink-soft)]"
                >
                  {pickText(role, locale)}
                </li>
              ))}
            </ul>
            <p className="mt-6 flex max-w-3xl items-start gap-2.5 text-sm leading-relaxed text-[var(--ink-soft)]">
              <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
              {pickText(HOME_PROOF.status, locale)}
            </p>
            <Link
              href="/ai-company-os"
              className="mt-6 inline-flex min-h-12 items-center gap-2 rounded-full border border-white/25 px-6 text-sm font-semibold text-[var(--ink)] transition-colors hover:border-[var(--accent)]"
            >
              {pickText(HOME_PROOF.cta, locale)}
              <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          </div>
        </section>


        {/* Strong CTA */}
        <section aria-labelledby="home-cta" className="px-5 pb-24 sm:px-10 lg:px-16">
          <div className="mx-auto max-w-6xl rounded-3xl border border-[var(--accent)]/45 bg-[#1a1512] p-8 sm:p-12">
            <h2 id="home-cta" className="max-w-3xl text-[clamp(1.8rem,3.8vw,3rem)] leading-[1.06] font-semibold text-[var(--ink)]">
              {pickText(HOME_CTA.title, locale)}
            </h2>
            <p className="mt-4 max-w-2xl text-base leading-relaxed text-[var(--ink-soft)]">{pickText(HOME_CTA.lead, locale)}</p>
            <div className="mt-8 flex flex-wrap items-center gap-3">
              <Link
                href="/bul"
                className="inline-flex min-h-12 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white"
              >
                {pickText(HOME_CTA.primary, locale)}
                <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
              <WhatsAppButton
                plan="home-audit"
                label={pickText(HOME_CTA.audit, locale)}
                message={pickText(HOME_CTA.waMessage, locale)}
              />
            </div>
            {PRICING_PUBLIC && (
              <p className="mt-4 text-xs text-[var(--ink-faint)]">
                {pickText(HOME_CTA.auditNote, locale)}: {formatTry(AUDIT_OFFER.price, locale)} ₺ · {pickText(HOME_CTA.vat, locale)}
              </p>
            )}
          </div>
        </section>
        <div className="mx-auto max-w-6xl px-5 pb-12 sm:px-10 lg:px-16">
          <p className="text-[11px] leading-relaxed text-[var(--ink-faint)]">
            {h.credits}:{" "}
            {usedCredits.map((c, i) => (
              <span key={c.file}>
                {i > 0 && " · "}
                <a href={c.source} target="_blank" rel="noopener noreferrer" className="underline-offset-2 hover:underline">
                  {c.photographer}
                </a>
              </span>
            ))}{" "}
            (Pexels)
          </p>
        </div>
      </div>
    </div>
  );
}
