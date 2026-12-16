"use client";

import { useEffect, useRef } from "react";
import { UserCheck } from "lucide-react";
import type { ChatMessage } from "@/content/demos/types";

interface ChatThreadProps {
  messages: ChatMessage[];
  locale: "tr" | "en";
  isTyping: boolean;
  typingLabel: string;
  handoffBadge: string;
  mode?: "messaging" | "transcript";
}

export function ChatThread({
  messages,
  locale,
  isTyping,
  typingLabel,
  handoffBadge,
  mode = "messaging",
}: ChatThreadProps) {
  const endRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    endRef.current?.scrollIntoView({
      behavior: reduced ? "auto" : "smooth",
      block: "nearest",
    });
  }, [messages.length, isTyping]);

  return (
    <div
      role="log"
      aria-live="polite"
      aria-relevant="additions text"
      className="flex min-h-[280px] max-h-[420px] flex-1 flex-col gap-3 overflow-y-auto px-4 py-4 sm:px-5"
    >
      {messages.map((msg) => {
        if (msg.sender === "system") {
          return (
            <div key={msg.id} className="my-1 text-center">
              <span className="inline-block rounded-full border border-white/15 bg-white/[0.05] px-3 py-1 font-mono text-[11px] text-[var(--ink-soft)]">
                {msg.text[locale]}
              </span>
            </div>
          );
        }

        const isCustomer = msg.sender === "customer";
        return (
          <div
            key={msg.id}
            className={`flex flex-col gap-2 ${isCustomer ? "items-end" : "items-start"}`}
          >
            <div
              className={`min-w-0 max-w-[88%] rounded-2xl px-3.5 py-2.5 text-sm leading-relaxed ${
                isCustomer
                  ? "rounded-br-sm bg-[var(--ink)] text-[var(--deep)]"
                  : mode === "transcript"
                    ? "rounded-bl-sm border border-white/12 bg-[#1a1512] font-sans text-[var(--ink)]"
                    : "rounded-bl-sm border border-white/10 bg-[#1d1714] text-[var(--ink)]"
              }`}
            >
              <p className="whitespace-pre-line break-words [overflow-wrap:anywhere]">{msg.text[locale]}</p>
              {msg.ai && (
                <span className="mt-1 block font-mono text-[10px] tracking-[0.08em] text-[var(--accent)] uppercase">
                  {locale === "tr" ? "Yapay zekâ cevabı · kurgusal demo" : "AI reply · fictional demo"}
                </span>
              )}
              {msg.time && (
                <span
                  className={`mt-1 block text-right font-mono text-[10px] ${
                    isCustomer ? "text-[#0d0b0a]/60" : "text-[var(--ink-faint)]"
                  }`}
                >
                  {msg.time}
                </span>
              )}
            </div>

            {msg.handoff && (
              <div className="w-full max-w-[92%] rounded-2xl border border-[var(--accent)]/45 bg-[#1f1713] p-3.5 text-xs text-[var(--ink)]">
                <div className="flex items-center gap-2 text-[var(--accent)]">
                  <UserCheck className="h-4 w-4 shrink-0" aria-hidden="true" />
                  <span className="font-semibold tracking-[0.06em] uppercase">
                    {handoffBadge} · {msg.handoff.department[locale]}
                  </span>
                </div>
                <p className="mt-1.5 font-semibold text-[var(--ink)]">
                  {msg.handoff.title[locale]}
                </p>
                <p className="mt-1 text-[var(--ink-soft)]">
                  {msg.handoff.reason[locale]}
                </p>
                <p className="mt-1.5 border-t border-white/10 pt-1.5 text-[var(--ink-faint)]">
                  {msg.handoff.summary[locale]}
                </p>
              </div>
            )}
          </div>
        );
      })}

      {isTyping && (
        <div className="flex items-center gap-2 text-xs text-[var(--accent)]">
          <span className="inline-flex gap-1" aria-hidden="true">
            <span className="h-1.5 w-1.5 rounded-full bg-[var(--accent)] motion-safe:animate-pulse" />
            <span className="h-1.5 w-1.5 rounded-full bg-[var(--accent)] motion-safe:animate-pulse [animation-delay:150ms]" />
            <span className="h-1.5 w-1.5 rounded-full bg-[var(--accent)] motion-safe:animate-pulse [animation-delay:300ms]" />
          </span>
          <span>{typingLabel}</span>
        </div>
      )}

      <div ref={endRef} />
    </div>
  );
}
