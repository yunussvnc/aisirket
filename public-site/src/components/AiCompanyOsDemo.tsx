"use client";

import { useEffect, useState, type FormEvent } from "react";
import {
  BarChart3,
  Briefcase,
  Code2,
  Cpu,
  Headphones,
  Info,
  Megaphone,
  RotateCcw,
  Send,
  Settings2,
  Sparkles,
  type LucideIcon,
} from "lucide-react";
import { motion } from "motion/react";
import { useLanguage } from "@/i18n/language-context";

type DeptKey = "ceo" | "sales" | "marketing" | "support" | "dev" | "finance" | "ops";

const DEPTS: { key: DeptKey; icon: LucideIcon; color: string }[] = [
  { key: "ceo", icon: Cpu, color: "from-violet-500/25 to-blue-500/20 text-violet-200" },
  { key: "sales", icon: Briefcase, color: "from-sky-500/25 to-blue-500/20 text-sky-200" },
  { key: "marketing", icon: Megaphone, color: "from-fuchsia-500/20 to-violet-500/20 text-fuchsia-200" },
  { key: "support", icon: Headphones, color: "from-teal-500/25 to-cyan-500/20 text-teal-200" },
  { key: "dev", icon: Code2, color: "from-indigo-500/25 to-blue-500/20 text-indigo-200" },
  { key: "finance", icon: BarChart3, color: "from-emerald-500/20 to-teal-500/20 text-emerald-200" },
  { key: "ops", icon: Settings2, color: "from-cyan-500/25 to-sky-500/20 text-cyan-200" },
];

interface ChatMsg {
  from: "customer" | "system" | "ai";
  text: string;
}

export function AiCompanyOsDemo() {
  const { locale, t } = useLanguage();
  const [selected, setSelected] = useState<DeptKey>("ceo");
  const [visibleCount, setVisibleCount] = useState(1);
  const [extraMessages, setExtraMessages] = useState<ChatMsg[]>([]);
  const [input, setInput] = useState("");
  const [runId, setRunId] = useState(0);

  const baseConvo = t.osPage.conversation as readonly ChatMsg[];

  useEffect(() => {
    const timers: ReturnType<typeof setTimeout>[] = [];
    for (let i = 2; i <= baseConvo.length; i++) {
      timers.push(
        setTimeout(() => {
          setVisibleCount(i);
          if (i === 2) setSelected("ops");
        }, (i - 1) * 950)
      );
    }
    return () => timers.forEach(clearTimeout);
  }, [runId, baseConvo.length]);

  function handleReplay() {
    setVisibleCount(1);
    setExtraMessages([]);
    setSelected("ceo");
    setRunId((n) => n + 1);
  }

  function handleSend(e: FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text) return;
    setInput("");

    const lower = text.toLowerCase();
    let dept: DeptKey = "support";
    if (lower.includes("fiyat") || lower.includes("teklif") || lower.includes("price") || lower.includes("quote")) {
      dept = "sales";
    } else if (lower.includes("randevu") || lower.includes("saat") || lower.includes("book") || lower.includes("appointment")) {
      dept = "ops";
    } else if (lower.includes("fatura") || lower.includes("rapor") || lower.includes("invoice") || lower.includes("finance")) {
      dept = "finance";
    }

    setSelected(dept);
    const deptName = t.os.departments[dept].name;
    const reply =
      locale === "tr"
        ? `[Simülasyon · ${deptName}] Mesajınız alındı. Bu yanıt gerçek bir API çağrısı değildir; canlı sistemde ilgili departman ajanı kurallarınıza göre taslak oluşturup onayınıza sunar.`
        : `[Simulation · ${deptName}] Message received. This reply is not a live API call; in production the relevant department agent drafts a response according to your rules for your team's review.`;

    setExtraMessages((prev) => [
      ...prev,
      { from: "customer", text },
      { from: "system", text: `${t.osPage.routed}: ${deptName}` },
      { from: "ai", text: reply },
    ]);
  }

  const activeDept = t.os.departments[selected];
  const activeTasks = t.osPage.tasks[selected];
  const shownMessages: ChatMsg[] = [
    ...baseConvo.slice(0, visibleCount),
    ...extraMessages,
  ];
  const isTyping = visibleCount < baseConvo.length;

  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center gap-3 rounded-2xl border border-amber-400/30 bg-amber-500/10 px-4 py-3 text-xs text-amber-100 sm:text-sm">
        <Info className="h-4 w-4 shrink-0 text-amber-300" aria-hidden="true" />
        <span className="font-semibold uppercase tracking-wide text-amber-200">
          {t.osPage.simulationBadge}:
        </span>
        <span className="text-amber-100/90">{t.osPage.simulationNote}</span>
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Department Dashboard */}
        <div className="editorial-panel flex flex-col rounded-2xl p-5 lg:col-span-7">
          <div className="flex items-center justify-between border-b border-white/10 pb-4">
            <div className="flex items-center gap-2">
              <Sparkles className="h-4 w-4 text-teal-300" aria-hidden="true" />
              <h2 className="text-base font-semibold text-white">
                {t.osPage.dashboard}
              </h2>
            </div>
            <span className="rounded-full border border-violet-400/30 bg-violet-500/15 px-2.5 py-0.5 text-[11px] font-semibold text-violet-200">
              {t.osPage.simulationBadge}
            </span>
          </div>

          <p className="mt-3 text-xs text-slate-400">{t.osPage.selectDept}</p>

          <div
            className="mt-3 grid grid-cols-2 gap-2.5 sm:grid-cols-3"
            role="tablist"
            aria-label={t.osPage.dashboard}
          >
            {DEPTS.map(({ key, icon: Icon, color }) => {
              const isSelected = selected === key;
              return (
                <button
                  key={key}
                  type="button"
                  role="tab"
                  aria-selected={isSelected}
                  aria-controls={`dept-panel-${key}`}
                  onClick={() => setSelected(key)}
                  className={`flex items-center gap-2.5 rounded-xl border p-3 text-left text-xs font-semibold transition-all ${
                    isSelected
                      ? "border-[var(--accent)]/50 bg-white/[0.08] text-[var(--ink)]"
                      : "border-white/10 bg-[#15110f]/70 text-slate-300 hover:border-white/25 hover:text-white"
                  }`}
                >
                  <span
                    className={`inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br ${color}`}
                    aria-hidden="true"
                  >
                    <Icon className="h-4 w-4" />
                  </span>
                  <span className="truncate">{t.os.departments[key].name}</span>
                </button>
              );
            })}
          </div>

          <motion.div
            key={selected}
            id={`dept-panel-${selected}`}
            role="tabpanel"
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.22 }}
            className="mt-5 flex-1 rounded-xl border border-white/10 bg-[#100d0b]/80 p-4"
          >
            <div className="flex items-center justify-between gap-2">
              <h3 className="text-base font-semibold text-white">
                {activeDept.name}
              </h3>
              <span className="font-mono text-[11px] text-teal-300">
                agent/{selected}
              </span>
            </div>
            <p className="mt-1.5 text-sm leading-relaxed text-slate-300">
              {activeDept.desc}
            </p>
            <div className="mt-4">
              <p className="text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
                {t.osPage.activeTasks}
              </p>
              <ul className="mt-2 space-y-2">
                {activeTasks.map((task) => (
                  <li
                    key={task}
                    className="flex items-center gap-2 rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-xs text-slate-200"
                  >
                    <span className="h-1.5 w-1.5 rounded-full bg-teal-400" aria-hidden="true" />
                    {task}
                  </li>
                ))}
              </ul>
            </div>
          </motion.div>
        </div>

        {/* Simulated Messaging Screen */}
        <div className="editorial-panel flex flex-col rounded-2xl p-5 lg:col-span-5">
          <div className="flex items-center justify-between gap-2 border-b border-white/10 pb-4">
            <div>
              <h2 className="text-base font-semibold text-white">
                {t.osPage.chatTitle}
              </h2>
              <p className="text-xs text-slate-400">{t.osPage.chatChannel}</p>
            </div>
            <button
              type="button"
              onClick={handleReplay}
              className="inline-flex items-center gap-1.5 rounded-lg border border-white/15 bg-white/5 px-2.5 py-1.5 text-xs font-medium text-slate-200 hover:border-teal-400/40 hover:text-white"
            >
              <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
              {t.osPage.replay}
            </button>
          </div>

          <div
            className="mt-4 flex-1 space-y-3 overflow-y-auto pr-1"
            style={{ minHeight: 280, maxHeight: 360 }}
            aria-live="polite"
          >
            {shownMessages.map((msg, i) => {
              if (msg.from === "system") {
                return (
                  <div key={i} className="text-center">
                    <span className="inline-block rounded-full border border-sky-400/25 bg-sky-500/10 px-3 py-1 font-mono text-[11px] text-sky-200">
                      {msg.text}
                    </span>
                  </div>
                );
              }
              const isCustomer = msg.from === "customer";
              return (
                <div
                  key={i}
                  className={`flex ${isCustomer ? "justify-end" : "justify-start"}`}
                >
                  <div
                    className={`max-w-[85%] rounded-2xl px-3.5 py-2.5 text-xs leading-relaxed sm:text-sm ${
                      isCustomer
                        ? "rounded-br-sm bg-[var(--ink)] text-[var(--deep)]"
                        : "rounded-bl-sm border border-white/10 bg-[#221a16] text-slate-100"
                    }`}
                  >
                    {msg.text}
                  </div>
                </div>
              );
            })}
            {isTyping && (
              <p className="text-xs italic text-teal-300">{t.osPage.typing}</p>
            )}
          </div>

          <form onSubmit={handleSend} className="mt-4 flex gap-2 border-t border-white/10 pt-3">
            <label htmlFor="sim-input" className="sr-only">
              {t.osPage.chatTitle}
            </label>
            <input
              id="sim-input"
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              maxLength={240}
              placeholder={
                locale === "tr"
                  ? "Örnek mesaj yazın (ör. fiyat veya randevu)…"
                  : "Type a sample message (e.g. price or appointment)…"
              }
              className="flex-1 rounded-xl border border-white/15 bg-[#100d0b]/90 px-3 py-2 text-xs text-white placeholder-slate-500 focus:border-teal-400 focus:outline-none sm:text-sm"
            />
            <button
              type="submit"
              aria-label={t.contact.form.submit}
              className="inline-flex items-center justify-center rounded-full bg-[var(--ink)] px-3.5 py-2 text-[var(--deep)] hover:opacity-95"
            >
              <Send className="h-4 w-4" aria-hidden="true" />
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
