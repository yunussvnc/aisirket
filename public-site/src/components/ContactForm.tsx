"use client";

import { useState, useSyncExternalStore, type FormEvent } from "react";
import Link from "next/link";
import { AlertCircle, CheckCircle2, Mail, Send } from "lucide-react";
import { siteConfig } from "@/config/site";
import { PLANS } from "@/config/pricing";
import { getServiceDemo } from "@/content/demos";
import { useLanguage } from "@/i18n/language-context";

const DEMO_LABELS: Record<string, { tr: string; en: string }> = {
  "sektor-kafe": { tr: "Tane Kahve (Kafe)", en: "Tane Kahve (Café)" },
  "sektor-restoran": { tr: "Lodos Mutfak (Restoran)", en: "Lodos Mutfak (Restaurant)" },
  "sektor-butik-otel": { tr: "Kıyı Evleri (Butik otel)", en: "Kıyı Evleri (Boutique hotel)" },
  "sektor-pilates": { tr: "Denge Stüdyo (Pilates)", en: "Denge Studio (Pilates)" },
  "sektor-dis-klinigi": { tr: "Kuzey Diş (Diş kliniği)", en: "Kuzey Dental (Dental clinic)" },
  "sektor-mimarlik": { tr: "Çizgi & Taş (Mimarlık)", en: "Çizgi & Taş (Architecture)" },
  "sektor-kuafor-guzellik": { tr: "İpek & Dal (Kuaför ve güzellik)", en: "İpek & Dal (Hair & beauty salon)" },
  "sektor-veteriner": { tr: "Çayır Pati (Veteriner kliniği)", en: "Çayır Pati (Veterinary clinic)" },
  "sektor-klinik": { tr: "Sakin İz (Genel klinik)", en: "Sakin İz (General clinic)" },
};

interface FieldErrors {
  name?: string;
  email?: string;
  message?: string;
  consent?: string;
}

const subscribeNoop = () => () => {};
const getDemoParam = () => new URLSearchParams(window.location.search).get("demo") ?? "";
const getPlanParam = () => new URLSearchParams(window.location.search).get("plan") ?? "";
const getServerDemoParam = () => "";

export function ContactForm() {
  const { t, locale } = useLanguage();
  const demoSlug = useSyncExternalStore(subscribeNoop, getDemoParam, getServerDemoParam);
  const planSlug = useSyncExternalStore(subscribeNoop, getPlanParam, getServerDemoParam);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [company, setCompany] = useState("");
  const [topic, setTopic] = useState("");
  const [message, setMessage] = useState("");
  const [messageEdited, setMessageEdited] = useState(false);
  const [consent, setConsent] = useState(false);
  const [website, setWebsite] = useState(""); // honeypot
  const [fieldErrors, setFieldErrors] = useState<FieldErrors>({});
  const [status, setStatus] = useState<"idle" | "sending" | "success" | "error">("idle");
  const [serverError, setServerError] = useState<string | null>(null);

  const sectorDemo = demoSlug ? DEMO_LABELS[demoSlug] : undefined;
  const serviceDemo = demoSlug.startsWith("hizmet-")
    ? getServiceDemo(demoSlug.slice("hizmet-".length))
    : null;
  const webTopic = t.contact.form.topics.find((x) => /web/i.test(x)) || t.contact.form.topics[0];
  const serviceTopic = serviceDemo ? serviceDemo.title[locale] : undefined;
  const topicOptions =
    serviceTopic && !t.contact.form.topics.includes(serviceTopic)
      ? [serviceTopic, ...t.contact.form.topics]
      : t.contact.form.topics;
  const selectedTopic =
    topic || serviceTopic || (sectorDemo ? webTopic : t.contact.form.topics[0]);
  const selectedPlan = planSlug ? PLANS.find((plan) => plan.id === planSlug) : undefined;
  const planMessage = selectedPlan
    ? locale === "en"
      ? `Hello, I would like to know more about the ${selectedPlan.name.en} package. My business: `
      : `Merhaba, ${selectedPlan.name.tr} paketi hakkında bilgi almak istiyorum. İşletmem: `
    : "";
  const defaultDemoMessage = serviceDemo
    ? locale === "en"
      ? `Hello, I explored the ${serviceDemo.title.en} demo. I would like to discuss it for our business.`
      : `Merhaba, ${serviceDemo.title.tr} demosunu inceledim. İşletmemiz için konuşmak isterim.`
    : sectorDemo
      ? locale === "en"
        ? `Hello, I explored the ${sectorDemo.en} demo and would like to discuss a similar website for our business.`
        : `Merhaba, ${sectorDemo.tr} örnek tasarımını inceledim. İşletmemiz için benzer bir web sitesi hakkında görüşmek istiyorum.`
      : planMessage;
  const effectiveMessage = messageEdited ? message : message || defaultDemoMessage;

  function validate(): FieldErrors {
    const errs: FieldErrors = {};
    if (name.trim().length < 2) errs.name = t.contact.form.field.name;
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      errs.email = t.contact.form.field.email;
    }
    if (effectiveMessage.trim().length < 20) errs.message = t.contact.form.field.message;
    if (!consent) errs.consent = t.contact.form.field.consent;
    return errs;
  }

  async function onSubmit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (status === "sending") return;
    setServerError(null);

    const errs = validate();
    setFieldErrors(errs);
    if (Object.keys(errs).length > 0) {
      setStatus("error");
      setServerError(t.contact.form.errors.validation);
      return;
    }

    setStatus("sending");
    try {
      const res = await fetch("/api/contact", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          name: name.trim(),
          email: email.trim(),
          company: company.trim(),
          topic: selectedTopic,
          message: effectiveMessage.trim(),
          consent,
          website,
        }),
      });

      const data = (await res.json().catch(() => ({}))) as {
        ok?: boolean;
        code?: string;
      };

      if (res.ok && data.ok) {
        setStatus("success");
        setName("");
        setEmail("");
        setCompany("");
        setMessage("");
        setMessageEdited(true);
        setConsent(false);
        return;
      }

      setStatus("error");
      if (data.code === "NOT_CONFIGURED") {
        setServerError(t.contact.form.errors.notConfigured);
      } else if (res.status === 429 || data.code === "RATE_LIMITED") {
        setServerError(t.contact.form.errors.rateLimited);
      } else if (res.status === 400 || data.code === "VALIDATION_ERROR") {
        setServerError(t.contact.form.errors.validation);
      } else {
        setServerError(t.contact.form.errors.generic);
      }
    } catch {
      setStatus("error");
      setServerError(t.contact.form.errors.generic);
    }
  }

  return (
    <form
      onSubmit={onSubmit}
      noValidate
      className="editorial-panel space-y-5 rounded-2xl p-6 sm:p-8"
    >
      {/* Honeypot field — hidden from humans */}
      <div className="hidden" aria-hidden="true">
        <label htmlFor="butikai-website">Website</label>
        <input
          id="butikai-website"
          name="website"
          type="text"
          tabIndex={-1}
          autoComplete="off"
          value={website}
          onChange={(e) => setWebsite(e.target.value)}
        />
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="c-name" className="block text-xs font-semibold text-slate-300">
            {t.contact.form.name} *
          </label>
          <input
            id="c-name"
            autoComplete="name"
            name="name"
            type="text"
            required
            maxLength={100}
            value={name}
            onChange={(e) => setName(e.target.value)}
            aria-invalid={Boolean(fieldErrors.name)}
            className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#100d0b]/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-teal-400 focus:outline-none"
          />
          {fieldErrors.name && (
            <p className="mt-1 text-xs text-rose-400">{fieldErrors.name}</p>
          )}
        </div>

        <div>
          <label htmlFor="c-email" className="block text-xs font-semibold text-slate-300">
            {t.contact.form.email} *
          </label>
          <input
            id="c-email"
            autoComplete="email"
            name="email"
            type="email"
            required
            maxLength={160}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            aria-invalid={Boolean(fieldErrors.email)}
            className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#100d0b]/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-teal-400 focus:outline-none"
          />
          {fieldErrors.email && (
            <p className="mt-1 text-xs text-rose-400">{fieldErrors.email}</p>
          )}
        </div>
      </div>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <label htmlFor="c-company" className="block text-xs font-semibold text-slate-300">
            {t.contact.form.company}
          </label>
          <input
            id="c-company"
            autoComplete="organization"
            name="company"
            type="text"
            maxLength={120}
            value={company}
            onChange={(e) => setCompany(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#100d0b]/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-teal-400 focus:outline-none"
          />
        </div>

        <div>
          <label htmlFor="c-topic" className="block text-xs font-semibold text-slate-300">
            {t.contact.form.topic}
          </label>
          <select
            id="c-topic"
            name="topic"
            value={selectedTopic}
            onChange={(e) => setTopic(e.target.value)}
            className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#100d0b] px-3.5 py-2.5 text-sm text-white focus:border-teal-400 focus:outline-none"
          >
            {topicOptions.map((opt) => (
              <option key={opt} value={opt}>
                {opt}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <label htmlFor="c-message" className="block text-xs font-semibold text-slate-300">
          {t.contact.form.message} *
        </label>
        <textarea
          id="c-message"
          name="message"
          rows={4}
          required
          maxLength={2000}
          value={effectiveMessage}
          onChange={(e) => {
            setMessageEdited(true);
            setMessage(e.target.value);
          }}
          aria-invalid={Boolean(fieldErrors.message)}
          className="mt-1.5 w-full rounded-xl border border-white/15 bg-[#100d0b]/80 px-3.5 py-2.5 text-sm text-white placeholder-slate-500 focus:border-teal-400 focus:outline-none"
        />
        {fieldErrors.message && (
          <p className="mt-1 text-xs text-rose-400">{fieldErrors.message}</p>
        )}
      </div>

      <div>
        <label className="flex items-start gap-2.5 text-xs leading-relaxed text-slate-300">
          <input
            type="checkbox"
            checked={consent}
            onChange={(e) => setConsent(e.target.checked)}
            className="mt-0.5 h-4 w-4 rounded border-white/25 bg-[#100d0b] accent-teal-400"
          />
          <span>
            {t.contact.form.consent}{" "}
            <Link href="/privacy-policy" className="text-teal-300 underline hover:text-teal-200">
              {t.contact.form.privacyLink}
            </Link>
          </span>
        </label>
        {fieldErrors.consent && (
          <p className="mt-1 text-xs text-rose-400">{fieldErrors.consent}</p>
        )}
      </div>

      {status === "success" && (
        <div
          role="status"
          className="flex items-start gap-2.5 rounded-xl border border-teal-400/35 bg-teal-500/12 p-3.5 text-sm text-teal-100"
        >
          <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-teal-300" aria-hidden="true" />
          <span>{t.contact.form.success}</span>
        </div>
      )}

      {status === "error" && serverError && (
        <div
          role="alert"
          className="space-y-1.5 rounded-xl border border-rose-400/35 bg-rose-500/12 p-3.5 text-sm text-rose-100"
        >
          <div className="flex items-start gap-2.5">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-300" aria-hidden="true" />
            <span>{serverError}</span>
          </div>
          {siteConfig.contactEmail && (
            <p className="pl-6 text-xs text-rose-200">
              {t.contact.form.errors.fallback}{" "}
              <a
                href={`mailto:${siteConfig.contactEmail}`}
                className="inline-flex items-center gap-1 font-semibold underline"
              >
                <Mail className="h-3.5 w-3.5" aria-hidden="true" />
                {siteConfig.contactEmail}
              </a>
            </p>
          )}
        </div>
      )}

      <button
        type="submit"
        disabled={status === "sending"}
        className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-[var(--ink)] px-5 py-3 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white disabled:opacity-60 sm:w-auto"
      >
        <Send className="h-4 w-4" aria-hidden="true" />
        {status === "sending" ? t.contact.form.sending : t.contact.form.submit}
      </button>
    </form>
  );
}
