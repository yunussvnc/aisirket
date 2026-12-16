"use client";

import Link from "next/link";
import {
  ArrowUpRight,
  Bot,
  CalendarClock,
  Code,
  Factory,
  FlaskConical,
  Globe,
  LayoutDashboard,
  Megaphone,
  MessageSquare,
  MessageCircle,
  Network,
  Palette,
  PenLine,
  PhoneCall,
  Radar,
  Share2,
  Users,
  Workflow,
  type LucideIcon,
} from "lucide-react";
import { serviceStatus } from "@/config/site";
import { KEY_TO_SLUG, SERVICE_GROUPS, type ServiceKey } from "@/content/service-catalog";
import { useLanguage } from "@/i18n/language-context";
import { Reveal } from "./Reveal";
import { StatusBadge } from "./StatusBadge";

const SERVICE_META: {
  key: ServiceKey;
  icon: LucideIcon;
  accent: string;
}[] = [
  { key: "factory", icon: Factory, accent: "from-[var(--accent)]/25 to-[var(--accent-2)]/15 text-[var(--accent)]" },
  { key: "web", icon: Globe, accent: "from-[var(--accent)]/25 to-[var(--accent-2)]/15 text-[var(--accent)]" },
  { key: "whatsapp", icon: MessageCircle, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "instagram", icon: MessageSquare, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "appointments", icon: CalendarClock, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "crm", icon: Users, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "social", icon: Share2, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "process", icon: Workflow, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "agents", icon: Bot, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "callcenter", icon: PhoneCall, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "leadfinder", icon: Radar, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "ads", icon: Megaphone, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "content", icon: PenLine, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "devagent", icon: Code, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "brand", icon: Palette, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "rnd", icon: FlaskConical, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "erp", icon: LayoutDashboard, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
  { key: "team", icon: Network, accent: "from-white/10 to-white/5 text-[var(--ink-soft)]" },
];

interface ServiceGridProps {
  /** Hizmetleri 4 gruba ayırıp başlıklarla gösterir. */
  grouped?: boolean;
  /** Yalnızca bu anahtarları (verilen sırayla) gösterir. */
  keys?: ServiceKey[];
}

export function ServiceGrid({ grouped = false, keys }: ServiceGridProps) {
  const { locale, t } = useLanguage();
  const demoLinkLabel = locale === "en" ? "Explore demo" : "Demoyu incele";

  const renderCard = (key: ServiceKey, idx: number) => {
    const meta = SERVICE_META.find((m) => m.key === key);
    if (!meta) return null;
    const { icon: Icon, accent } = meta;
    const demoSlug = KEY_TO_SLUG[key];
    const item = t.services.items[key];
    const status = serviceStatus[key] ?? "development";
    const isActive = status === "available";
    const cardBody = (
      <article
        className={`flex h-full flex-col justify-between rounded-2xl border p-6 transition-colors ${
          isActive
            ? "border-[var(--accent)]/45 bg-[#191411]/90 shadow-[0_12px_36px_rgba(240,165,122,0.08)]"
            : "border-white/10 bg-[#14110f]/80 group-hover:border-[var(--accent)]/45 hover:border-white/20"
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
          <h3 className="mt-4 text-lg font-semibold text-[var(--ink)]">{item.title}</h3>
          <p className="mt-2 text-sm leading-relaxed text-[var(--ink-soft)]">{item.desc}</p>
        </div>
        {demoSlug && (
          <span className="mt-5 inline-flex items-center gap-1.5 text-xs font-semibold text-[var(--accent)]">
            <span>{demoLinkLabel}</span>
            <ArrowUpRight
              className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5"
              aria-hidden="true"
            />
          </span>
        )}
      </article>
    );

    return (
      <Reveal key={key} delay={Math.min(idx * 0.04, 0.25)}>
        {demoSlug ? (
          <Link href={`/hizmetler/${demoSlug}`} className="group block h-full focus-visible:rounded-2xl">
            {cardBody}
          </Link>
        ) : (
          cardBody
        )}
      </Reveal>
    );
  };

  const gridCls = "grid gap-5 sm:grid-cols-2 lg:grid-cols-3";

  if (grouped) {
    return (
      <div className="space-y-14">
        {SERVICE_GROUPS.map((group) => (
          <section key={group.id} aria-labelledby={`svc-group-${group.id}`}>
            <h2 id={`svc-group-${group.id}`} className="text-xl font-semibold text-[var(--ink)] sm:text-2xl">
              {group.title[locale]}
            </h2>
            <p className="mt-1.5 max-w-2xl text-sm leading-relaxed text-[var(--ink-soft)]">{group.lead[locale]}</p>
            <div className={`mt-5 ${gridCls}`}>{group.keys.map((key, idx) => renderCard(key, idx))}</div>
          </section>
        ))}
      </div>
    );
  }

  const list = keys ?? SERVICE_META.map((m) => m.key);
  return <div className={gridCls}>{list.map((key, idx) => renderCard(key, idx))}</div>;
}
