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
  { key: "whatsapp", icon: MessageCircle, accent: "from-teal-400/20 to-emerald-500/10 text-teal-300" },
  { key: "instagram", icon: MessageSquare, accent: "from-violet-500/20 to-fuchsia-500/10 text-violet-300" },
  { key: "callcenter", icon: PhoneCall, accent: "from-sky-500/20 to-blue-500/10 text-sky-300" },
  { key: "crm", icon: Users, accent: "from-blue-500/20 to-indigo-500/10 text-blue-300" },
  { key: "appointments", icon: CalendarClock, accent: "from-teal-400/20 to-cyan-500/10 text-cyan-300" },
  { key: "web", icon: Globe, accent: "from-cyan-400/25 to-blue-500/15 text-teal-200" },
  { key: "social", icon: Share2, accent: "from-purple-500/20 to-violet-500/10 text-purple-300" },
  { key: "process", icon: Workflow, accent: "from-blue-500/20 to-teal-400/10 text-sky-300" },
  { key: "agents", icon: Bot, accent: "from-violet-500/20 to-blue-500/15 text-violet-200" },
];

export function ServiceGrid() {
  const { t } = useLanguage();

  return (
    <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
      {SERVICE_META.map(({ key, icon: Icon, accent }, idx) => {
        const item = t.services.items[key];
        const status = serviceStatus[key] ?? "development";
        return (
          <Reveal key={key} delay={Math.min(idx * 0.04, 0.25)}>
            <article className="glass-card glass-card-hover flex h-full flex-col justify-between rounded-2xl p-6">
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
                <h3 className="mt-4 text-lg font-semibold text-white">
                  {item.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-400">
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
