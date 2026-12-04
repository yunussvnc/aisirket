"use client";

import type { ServiceStatus } from "@/config/site";
import { useLanguage } from "@/i18n/language-context";

const styles: Record<ServiceStatus, string> = {
  available: "border-teal-400/35 bg-teal-400/12 text-teal-200",
  development: "border-violet-400/35 bg-violet-500/15 text-violet-200",
  soon: "border-sky-400/30 bg-sky-500/12 text-sky-200",
};

const dots: Record<ServiceStatus, string> = {
  available: "bg-teal-400",
  development: "bg-violet-400",
  soon: "bg-sky-400",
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
