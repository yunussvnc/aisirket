"use client";

import type { ReactNode } from "react";
import { RotateCcw } from "lucide-react";

interface PhoneFrameProps {
  title: string;
  subtitle: string;
  resetLabel: string;
  onReset?: () => void;
  children: ReactNode;
}

export function PhoneFrame({
  title,
  subtitle,
  resetLabel,
  onReset,
  children,
}: PhoneFrameProps) {
  return (
    <div className="editorial-panel flex w-full flex-col overflow-hidden rounded-[28px] border border-white/15 bg-[#120f0d]/95 shadow-[0_24px_60px_-24px_rgba(0,0,0,0.8)]">
      <div className="flex items-center justify-center pt-3 pb-1" aria-hidden="true">
        <span className="h-1 w-14 rounded-full bg-white/15" />
      </div>

      <div className="flex items-center justify-between gap-3 border-b border-white/10 px-4 py-3 sm:px-5">
        <div className="min-w-0">
          <p className="truncate font-display text-sm font-semibold text-[var(--ink)]">
            {title}
          </p>
          <p className="truncate text-[11px] tracking-[0.06em] text-[var(--ink-faint)]">
            {subtitle}
          </p>
        </div>
        {onReset && (
          <button
            type="button"
            onClick={onReset}
            className="inline-flex min-h-9 shrink-0 items-center gap-1.5 rounded-full border border-white/15 bg-white/[0.04] px-3 text-xs font-medium text-[var(--ink-soft)] transition-colors hover:border-[var(--accent)]/50 hover:text-[var(--ink)]"
          >
            <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{resetLabel}</span>
          </button>
        )}
      </div>

      <div className="flex flex-1 flex-col">{children}</div>
    </div>
  );
}
