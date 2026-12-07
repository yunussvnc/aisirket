"use client";

import {
  Bot,
  CalendarClock,
  Globe,
  MessageSquare,
  MessageCircle,
  PhoneCall,
  Share2,
  Users,
  Workflow,
  type LucideIcon,
} from "lucide-react";
import { serviceStatus } from "@/config/site";
import { useLanguage } from "@/i18n/language-context";
import { Reveal } from "./Reveal";
import { StatusBadge } from "./StatusBadge";

type ServiceKey =
  | "whatsapp"
  | "instagram"
  | "callcenter"
  | "crm"
  | "appointments"
  | "web"
  | "social"
  | "process"
  | "agents";

const SERVICE_META: { key: ServiceKey; icon: LucideIcon; accent: string }[] = [
  { key: "web", icon: Globe, accent: "from-[var(--accent)]/25 to-[var(--accent-2)]/15 text-[var(--accent)]" },
  { key: "whatsapp", icon: MessageCircle, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "instagram", icon: MessageSquare, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "appointments", icon: CalendarClock, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "crm", icon: Users, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "social", icon: Share2, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "process", icon: Workflow, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "agents", icon: Bot, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "callcenter", icon: PhoneCall, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
];

export function ServiceGrid() {
  const { t } = useLanguage();

  return (
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {SERVICE_META.map(({ key, icon: Icon, accent }, idx) => {
        const item = t.services.items[key];
        const status = serviceStatus[key] ?? "development";
        const isActive = status === "available";
        return (
          <Reveal key={key} delay={Math.min(idx * 0.04, 0.25)}>
            <article
              className={`flex h-full flex-col justify-between rounded-2xl border p-6 transition-colors ${
                isActive
                  ? "border-[var(--accent)]/45 bg-[#191411]/90 shadow-[0_12px_36px_rgba(240,165,122,0.08)]"
                  : "border-white/10 bg-[#14110f]/80 hover:border-white/20"
              }`}
            >
              <div>
                <div className="flex items-start justify-between gap-3">
                  <span
                    className={`inline-flex h-11 w-11 items-center justify-center rounded-xl border border-white/10 bg-gradient-to-br ${accent}`}
                    aria-hidden="true"
                  >
                    <Icon className="h-5 w-5" />
                  </span>
                  <StatusBadge status={status} />
                </div>
                <h3 className="mt-4 text-lg font-semibold text-[var(--ink)]">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">
                  {item.desc}
                </p>
              </div>
            </article>
          </Reveal>
        );
      })}
    </div>
  );
}
