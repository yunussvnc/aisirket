"use client";

import type { ServiceStatus } from "@/config/site";
import { useLanguage } from "@/i18n/language-context";

const styles: Record<ServiceStatus, string> = {
  available: "border-emerald-400/50 bg-emerald-500/15 text-emerald-200",
  demo: "border-[var(--accent)]/50 bg-[var(--accent)]/12 text-[var(--accent)]",
  development: "border-white/15 bg-white/[0.04] text-[var(--ink-soft)]",
  soon: "border-white/10 bg-white/[0.03] text-[var(--ink-faint)]",
};

const dots: Record<ServiceStatus, string> = {
  available: "bg-emerald-400 shadow-[0_0_8px_rgba(52,211,153,0.8)]",
  demo: "bg-[var(--accent)]",
  development: "bg-[var(--accent-2)]/70",
  soon: "bg-white/35",
};

export function StatusBadge({ status }: { status: ServiceStatus }) {
  const { t } = useLanguage();
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold tracking-wide ${styles[status]}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${dots[status]}`} aria-hidden="true" />
      {t.status[status]}
    </span>
  );
}
