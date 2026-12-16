"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Check, Info } from "lucide-react";
import type {
  ChatMessage,
  ChatPreset,
  LeadCardData,
  ServiceDemoScenario,
  SummaryCardData,
} from "@/content/demos/types";
import { useLanguage } from "@/i18n/language-context";
import { ChatThread } from "./ChatThread";
import { LeadCard, SummaryCard } from "./LeadCard";
import { PhoneFrame } from "./PhoneFrame";
import { ScenarioPicker } from "./ScenarioPicker";
import { StageBoard } from "./StageBoard";
import { StepTimeline } from "./StepTimeline";

interface DemoShellProps {
  scenario: ServiceDemoScenario;
}

const UI_COPY = {
  tr: {
    notice: "Örnek simülasyondur; gerçek mesaj gönderilmez.",
    aiNotice:
      "Hazır sorular dışında yazdıklarınıza yapay zekâ kurgusal bilgilerle cevap verebilir. Yazdığınız metin cevap üretmek için yapay zekâ sağlayıcısına iletilir; lütfen kişisel bilgi yazmayın.",
    back: "Tüm hizmetler",
    benefitsTitle: "Bu çözüm ne kazandırır?",
    leadEyebrow: "Canlı oluşan kayıt",
    summaryEyebrow: "Özet kartı",
    presetsLabel: "Örnek adımlar",
    placeholder: "Örnek bir soru yazın…",
    send: "Gönder",
    reset: "Sıfırla",
    typing: "Yanıt hazırlanıyor…",
    fallbackIntro:
      "Bu bir örnek simülasyon olduğu için yazdığınızı anlayamadım; canlı kurulumda asistan işletmenize özel bilgilerle cevap verir.",
    fallbackTry: "Şunları deneyebilirsiniz:",
    handoffBadge: "Ekibe devredildi",
    ctaTitle: "Benzer bir akışı işletmenize kuralım.",
    ctaButton: "Bunu işletmenize kuralım",
  },
  en: {
    notice: "Sample simulation; no real messages are sent.",
    aiNotice:
      "Outside the sample prompts, an AI model may answer what you type using fictional information. Your text is sent to an AI provider to produce the reply; please do not enter personal data.",
    back: "All services",
    benefitsTitle: "What this brings to your business",
    leadEyebrow: "Live record",
    summaryEyebrow: "Summary card",
    presetsLabel: "Sample prompts",
    placeholder: "Type a sample question…",
    send: "Send",
    reset: "Reset",
    typing: "Preparing reply…",
    fallbackIntro:
      "This is a sample simulation, so I could not understand that; in a live setup the assistant answers with your business's own information.",
    fallbackTry: "You can try:",
    handoffBadge: "Handed over to team",
    ctaTitle: "Let's set up a similar flow for your business.",
    ctaButton: "Build this for your business",
  },
} as const;


/** Folds case and diacritics so "SIPARIS", "sipariş" and "SİPARİŞ" all match the same keyword. */
function normalizeForMatch(value: string): string {
  return value
    .replace(/İ/g, "i")
    .replace(/I/g, "i")
    .replace(/ı/g, "i")
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/ß/g, "ss");
}

/** Multi-word keywords match as phrases; single words match from a word start (handles Turkish suffixes, avoids "late" in "plate"). */
function keywordMatches(text: string, keyword: string): boolean {
  if (!keyword) return false;
  if (keyword.includes(" ")) return text.includes(keyword);
  let from = 0;
  for (;;) {
    const at = text.indexOf(keyword, from);
    if (at === -1) return false;
    if (at === 0 || !/[\p{L}\p{N}]/u.test(text[at - 1])) return true;
    from = at + 1;
  }
}

export function DemoShell({ scenario }: DemoShellProps) {
  const { locale } = useLanguage();
  const ui = UI_COPY[locale];

  const [messages, setMessages] = useState<ChatMessage[]>(
    () => scenario.chat?.initialMessages ?? []
  );
  const [isTyping, setIsTyping] = useState(false);
  const [lead, setLead] = useState<LeadCardData | undefined>(
    () => scenario.initialLead ?? scenario.board?.cards[0]?.lead
  );
  const [summary, setSummary] = useState<SummaryCardData | undefined>(
    () => scenario.initialSummary
  );
  const [usedPresetIds, setUsedPresetIds] = useState<string[]>([]);
  const [aiEnabled, setAiEnabled] = useState(false);
  const aiGenRef = useRef(0);
  const seqRef = useRef(1);
  const timersRef = useRef<number[]>([]);

  useEffect(() => {
    return () => {
      timersRef.current.forEach((id) => window.clearTimeout(id));
    };
  }, []);

  // Sunucuda yapay zekâ cevabı açıksa (DEMO_AI_ENABLED) serbest yazıya model cevap verir.
  useEffect(() => {
    if (scenario.pattern !== "chat") return;
    let cancelled = false;
    fetch("/api/demo-chat", { cache: "no-store" })
      .then((r) => (r.ok ? r.json() : null))
      .then((d: { enabled?: boolean } | null) => {
        if (!cancelled) setAiEnabled(Boolean(d?.enabled));
      })
      .catch(() => undefined);
    return () => {
      cancelled = true;
    };
  }, [scenario.pattern]);

  function clearTimers() {
    timersRef.current.forEach((id) => window.clearTimeout(id));
    timersRef.current = [];
  }

  function nextId(prefix: string) {
    seqRef.current += 1;
    return `${prefix}-${seqRef.current}`;
  }

  function queueReplies(
    userMsg: ChatMessage,
    replies: ChatMessage[],
    leadUpdate?: LeadCardData,
    summaryUpdate?: SummaryCardData
  ) {
    clearTimers();
    setMessages((prev) => [...prev, userMsg]);

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (reduced) {
      setMessages((prev) => [
        ...prev,
        ...replies.map((r) => ({ ...r, id: nextId(r.id) })),
      ]);
      if (leadUpdate) setLead(leadUpdate);
      if (summaryUpdate) setSummary(summaryUpdate);
      return;
    }

    setIsTyping(true);
    replies.forEach((reply, idx) => {
      const id = window.setTimeout(() => {
        setMessages((prev) => [...prev, { ...reply, id: nextId(reply.id) }]);
        if (idx === replies.length - 1) {
          setIsTyping(false);
          if (leadUpdate) setLead(leadUpdate);
          if (summaryUpdate) setSummary(summaryUpdate);
        }
      }, 420 * (idx + 1));
      timersRef.current.push(id);
    });
  }

  function handleSelectPreset(preset: ChatPreset) {
    setUsedPresetIds((prev) => (prev.includes(preset.id) ? prev : [...prev, preset.id]));
    const userMsg: ChatMessage = {
      id: nextId("usr"),
      sender: "customer",
      text: preset.userText,
    };
    queueReplies(userMsg, preset.replies, preset.leadUpdate, preset.summaryUpdate);
  }

  function handleSendFreeText(rawText: string) {
    if (!scenario.chat) return;
    const lower = normalizeForMatch(rawText);
    const matched = scenario.chat.keywordRules.find((rule) =>
      rule.keywords.some((kw) => keywordMatches(lower, normalizeForMatch(kw)))
    );
    const userMsg: ChatMessage = {
      id: nextId("usr"),
      sender: "customer",
      text: { tr: rawText, en: rawText },
    };

    if (matched) {
      queueReplies(
        userMsg,
        matched.replies,
        matched.leadUpdate,
        matched.summaryUpdate
      );
      return;
    }

    // Kısa/genel yedek cevaplar yerine, demonun simülasyon olduğunu söyleyen ve
    // henüz denenmemiş örnek adımlara yönlendiren yönlendirici bir cevap kullan.
    const custom = scenario.chat.fallbackReply[locale];
    const unused = scenario.chat.presets.filter((p) => !usedPresetIds.includes(p.id));
    const picks = (unused.length > 0 ? unused : scenario.chat.presets)
      .slice(0, 2)
      .map((p) => `«${p.label[locale]}»`);
    const hint =
      picks.length > 0 ? `${ui.fallbackTry} ${picks.join(locale === "tr" ? " veya " : " or ")}.` : "";
    const fallbackText =
      custom.length > 60 ? custom : `${ui.fallbackIntro} ${hint}`.trim();
    const fallbackMsg = (): ChatMessage => ({
      id: nextId("fb"),
      sender: "assistant",
      text: { tr: fallbackText, en: fallbackText },
    });

    if (!aiEnabled) {
      queueReplies(userMsg, [fallbackMsg()]);
      return;
    }

    // Yapay zekâ cevabı: geçmişten son birkaç konuşma + yeni mesaj gönderilir.
    clearTimers();
    const gen = ++aiGenRef.current;
    const history = messages
      .filter((m) => m.sender !== "system")
      .slice(-6)
      .map((m) => ({
        role: m.sender === "customer" ? ("user" as const) : ("assistant" as const),
        text: m.text[locale].slice(0, 700),
      }));
    while (history.length > 0 && history[0].role !== "user") history.shift();
    const turns = [...history, { role: "user" as const, text: rawText }];
    setMessages((prev) => [...prev, userMsg]);
    setIsTyping(true);
    fetch("/api/demo-chat", {
      method: "POST",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({ slug: scenario.slug, locale, turns }),
    })
      .then((r) => (r.ok ? r.json() : null))
      .then((d: { ok?: boolean; reply?: string } | null) => {
        if (aiGenRef.current !== gen) return;
        setIsTyping(false);
        if (d?.ok && d.reply) {
          const reply = d.reply;
          setMessages((prev) => [
            ...prev,
            { id: nextId("ai"), sender: "assistant", ai: true, text: { tr: reply, en: reply } },
          ]);
        } else {
          setMessages((prev) => [...prev, fallbackMsg()]);
        }
      })
      .catch(() => {
        if (aiGenRef.current !== gen) return;
        setIsTyping(false);
        setMessages((prev) => [...prev, fallbackMsg()]);
      });
  }

  function handleResetChat() {
    clearTimers();
    aiGenRef.current += 1;
    setIsTyping(false);
    setMessages(scenario.chat?.initialMessages ?? []);
    setUsedPresetIds([]);
    setLead(scenario.initialLead);
    setSummary(scenario.initialSummary);
  }

  return (
    <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6 sm:py-16">
      <div
        role="note"
        className="mb-8 flex items-center gap-2.5 rounded-2xl border border-[var(--accent)]/30 bg-[#191310] px-4 py-3 text-xs text-[var(--ink-soft)] sm:text-sm"
      >
        <Info className="h-4 w-4 shrink-0 text-[var(--accent)]" aria-hidden="true" />
        <span>
          {ui.notice}
          {aiEnabled ? ` ${ui.aiNotice}` : ""}
        </span>
      </div>

      <Link
        href="/services"
        className="inline-flex min-h-10 items-center gap-1.5 text-xs font-semibold tracking-[0.12em] text-[var(--ink-soft)] uppercase transition-colors hover:text-[var(--accent)]"
      >
        <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
        <span>{ui.back}</span>
      </Link>

      <header className="mt-4 max-w-3xl">
        <p className="font-mono text-[11px] font-semibold tracking-[0.16em] text-[var(--accent)] uppercase">
          {scenario.brandName} · {scenario.brandSector[locale]}
        </p>
        <h1 className="mt-3 text-[clamp(2rem,4.6vw,3.6rem)] leading-[1.04] font-semibold text-[var(--ink)]">
          {scenario.title[locale]}
        </h1>
        <p className="mt-4 text-base leading-relaxed text-[var(--ink-soft)] sm:text-lg">
          {scenario.shortDescription[locale]}
        </p>
      </header>

      <div className="mt-10 grid gap-8 lg:grid-cols-12 lg:items-start">
        <div className="min-w-0 lg:col-span-7">
          {scenario.pattern === "chat" && scenario.chat && (
            <PhoneFrame
              title={scenario.chat.assistantName[locale]}
              subtitle={scenario.chat.channelLabel[locale]}
              resetLabel={ui.reset}
              onReset={handleResetChat}
            >
              <ChatThread
                messages={messages}
                locale={locale}
                isTyping={isTyping}
                typingLabel={ui.typing}
                handoffBadge={ui.handoffBadge}
                mode={scenario.chat.mode}
              />
              <ScenarioPicker
                presets={scenario.chat.presets}
                usedPresetIds={usedPresetIds}
                locale={locale}
                placeholder={
                  scenario.chat.inputPlaceholder?.[locale] ?? ui.placeholder
                }
                sendLabel={ui.send}
                presetsLabel={ui.presetsLabel}
                disabled={isTyping}
                onSelectPreset={handleSelectPreset}
                onSendFreeText={handleSendFreeText}
              />
            </PhoneFrame>
          )}

          {scenario.pattern === "steps" && scenario.steps && (
            <StepTimeline
              config={scenario.steps}
              locale={locale}
              onStepOutput={(upd) => {
                if (upd.lead) setLead(upd.lead);
                if (upd.summary) setSummary(upd.summary);
              }}
              onResetAll={() => {
                setLead(scenario.initialLead);
                setSummary(scenario.initialSummary);
              }}
            />
          )}

          {scenario.pattern === "board" && scenario.board && (
            <StageBoard
              config={scenario.board}
              locale={locale}
              onSelectLead={(nextLead) => setLead(nextLead)}
            />
          )}
        </div>

        <aside className="min-w-0 space-y-5 lg:col-span-5">
          {lead && (
            <LeadCard lead={lead} locale={locale} eyebrow={ui.leadEyebrow} />
          )}

          {summary && (
            <SummaryCard
              summary={summary}
              locale={locale}
              defaultEyebrow={ui.summaryEyebrow}
            />
          )}

          <section className="editorial-panel rounded-2xl p-6">
            <h2 className="font-mono text-[11px] font-semibold tracking-[0.16em] text-[var(--accent)] uppercase">
              {ui.benefitsTitle}
            </h2>
            <ul className="mt-4 space-y-3 text-sm leading-relaxed text-[var(--ink-soft)]">
              {scenario.benefits.map((benefit) => (
                <li key={benefit.tr} className="flex items-start gap-2.5">
                  <Check
                    className="mt-0.5 h-4 w-4 shrink-0 text-[var(--accent)]"
                    aria-hidden="true"
                  />
                  <span>{benefit[locale]}</span>
                </li>
              ))}
            </ul>
          </section>
        </aside>
      </div>

      <section className="editorial-panel mt-14 flex flex-col items-start justify-between gap-6 rounded-2xl p-6 sm:flex-row sm:items-center sm:p-8">
        <div>
          <p className="font-mono text-[11px] font-semibold tracking-[0.16em] text-[var(--accent)] uppercase">
            ButikAI
          </p>
          <h2 className="mt-2 font-display text-2xl font-semibold text-[var(--ink)]">
            {ui.ctaTitle}
          </h2>
        </div>
        <Link
          href={`/contact?demo=hizmet-${scenario.slug}`}
          className="inline-flex min-h-12 shrink-0 items-center gap-2 rounded-full bg-[var(--ink)] px-6 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white"
        >
          <span>{ui.ctaButton}</span>
          <ArrowRight className="h-4 w-4" aria-hidden="true" />
        </Link>
      </section>
    </div>
  );
}
