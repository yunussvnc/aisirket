"use client";

import { useEffect, useRef, useState } from "react";
import { CheckCircle2, Circle, Play, RotateCcw } from "lucide-react";
import type {
  LeadCardData,
  StepsScenarioConfig,
  SummaryCardData,
} from "@/content/demos/types";

interface StepTimelineProps {
  config: StepsScenarioConfig;
  locale: "tr" | "en";
  onStepOutput?: (update: {
    lead?: LeadCardData;
    summary?: SummaryCardData;
  }) => void;
  onResetAll?: () => void;
}

export function StepTimeline({
  config,
  locale,
  onStepOutput,
  onResetAll,
}: StepTimelineProps) {
  const [completedCount, setCompletedCount] = useState(0);
  const [running, setRunning] = useState(false);
  const timersRef = useRef<number[]>([]);
  const runRef = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    return () => {
      timersRef.current.forEach((id) => window.clearTimeout(id));
    };
  }, []);

  function clearTimers() {
    timersRef.current.forEach((id) => window.clearTimeout(id));
    timersRef.current = [];
  }

  function handleRun() {
    if (running) return;
    clearTimers();
    setCompletedCount(0);
    setRunning(true);

    const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const stepDelay = reduced ? 0 : 520;

    if (stepDelay === 0) {
      setCompletedCount(config.steps.length);
      setRunning(false);
      const lastLead = [...config.steps].reverse().find((s) => s.leadUpdate)?.leadUpdate;
      const lastSummary = [...config.steps].reverse().find((s) => s.summaryUpdate)?.summaryUpdate;
      if (lastLead || lastSummary) {
        onStepOutput?.({ lead: lastLead, summary: lastSummary });
      }
      return;
    }

    config.steps.forEach((step, idx) => {
      const id = window.setTimeout(() => {
        setCompletedCount(idx + 1);
        if (step.leadUpdate || step.summaryUpdate) {
          onStepOutput?.({ lead: step.leadUpdate, summary: step.summaryUpdate });
        }
        if (idx === config.steps.length - 1) {
          setRunning(false);
        }
      }, (idx + 1) * stepDelay);
      timersRef.current.push(id);
    });
  }

  function handleReset() {
    clearTimers();
    setRunning(false);
    setCompletedCount(0);
    onResetAll?.();
    window.setTimeout(() => runRef.current?.focus(), 0);
  }

  const resetText =
    config.resetLabel?.[locale] ?? (locale === "tr" ? "Sıfırla" : "Reset");

  return (
    <div className="editorial-panel rounded-2xl p-5 sm:p-6">
      {config.contextItems && config.contextItems.length > 0 && (
        <div className="mb-5 rounded-xl border border-white/10 bg-[#100d0b]/80 p-4">
          {config.contextTitle && (
            <p className="font-mono text-[10px] tracking-[0.15em] text-[var(--accent)] uppercase">
              {config.contextTitle[locale]}
            </p>
          )}
          <ul className="mt-2 space-y-1.5 text-xs leading-relaxed text-[var(--ink-soft)]">
            {config.contextItems.map((item) => (
              <li key={item.tr} className="flex items-start gap-2">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-[var(--accent)]" aria-hidden="true" />
                <span>{item[locale]}</span>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={handleRun}
          ref={runRef}
          aria-disabled={running}
          className="inline-flex min-h-11 items-center gap-2 rounded-full bg-[var(--ink)] px-5 text-sm font-semibold text-[var(--deep)] transition-colors hover:bg-white aria-disabled:cursor-not-allowed aria-disabled:opacity-55"
        >
          <Play className="h-4 w-4" aria-hidden="true" />
          <span>{config.runLabel[locale]}</span>
        </button>
        {(running || completedCount > 0) && (
          <button
            type="button"
            onClick={handleReset}
            className="inline-flex min-h-11 items-center gap-1.5 rounded-full border border-white/15 bg-white/[0.04] px-4 text-xs font-semibold text-[var(--ink-soft)] transition-colors hover:border-[var(--accent)]/50 hover:text-[var(--ink)]"
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{resetText}</span>
          </button>
        )}
      </div>

      <p className="sr-only" role="status" aria-live="polite">
        {completedCount > 0
          ? locale === "tr"
            ? `Adım ${completedCount}/${config.steps.length} tamamlandı.`
            : `Step ${completedCount} of ${config.steps.length} completed.`
          : ""}
      </p>
      <ol className="mt-6 space-y-4">
        {config.steps.map((step, idx) => {
          const isDone = idx < completedCount;
          const isCurrent = running && idx === completedCount;
          return (
            <li
              key={step.id}
              className={`rounded-xl border p-4 transition-colors ${
                isDone
                  ? "border-[var(--accent)]/40 bg-[#1a1411]"
                  : isCurrent
                    ? "border-white/25 bg-[#15110f]"
                    : "border-white/10 bg-[#100d0b]/70"
              }`}
            >
              <div className="flex items-start gap-3">
                <span className="mt-0.5 shrink-0" aria-hidden="true">
                  {isDone ? (
                    <CheckCircle2 className="h-5 w-5 text-[var(--accent)]" />
                  ) : (
                    <Circle
                      className={`h-5 w-5 ${
                        isCurrent
                          ? "text-[var(--ink)] motion-safe:animate-pulse"
                          : "text-white/25"
                      }`}
                    />
                  )}
                </span>
                <div className="min-w-0 flex-1">
                  <div className="flex items-baseline justify-between gap-2">
                    <h3 className="font-display text-sm font-semibold text-[var(--ink)] sm:text-base">
                      {step.title[locale]}
                    </h3>
                    <span className="font-mono text-[10px] text-[var(--ink-faint)] tabular-nums">
                      {String(idx + 1).padStart(2, "0")}
                    </span>
                  </div>
                  <p className="mt-1 text-xs leading-relaxed text-[var(--ink-soft)] sm:text-sm">
                    {step.detail[locale]}
                  </p>

                  {isDone && (
                    <div className="mt-3 rounded-lg border border-white/10 bg-[#0d0b0a] px-3.5 py-2.5 text-xs leading-relaxed text-[var(--ink)]">
                      {step.outputLabel && (
                        <p className="mb-1 font-mono text-[10px] tracking-[0.12em] text-[var(--accent)] uppercase">
                          {step.outputLabel[locale]}
                        </p>
                      )}
                      <p className="whitespace-pre-line">{step.output[locale]}</p>
                    </div>
                  )}
                </div>
              </div>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
