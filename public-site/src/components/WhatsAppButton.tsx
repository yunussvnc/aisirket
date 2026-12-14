"use client";

import { MessageCircle } from "lucide-react";
import { usePathname } from "next/navigation";
import { useLanguage } from "@/i18n/language-context";
import { whatsappHref } from "@/lib/whatsapp";
import { track } from "@/lib/track-client";

type Variant = "solid" | "outline" | "inline" | "icon";

interface Props {
  message: string;
  label?: string;
  variant?: Variant;
  className?: string;
  /** Hangi paketten tıklandı (ölçüm için). */
  plan?: string;
}

const BASE =
  "inline-flex items-center justify-center gap-2 transition-colors focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--accent)]";

const VARIANTS: Record<Variant, string> = {
  solid:
    "rounded-full bg-[#1f9d63] px-5 py-3 text-sm font-semibold text-white hover:bg-[#25b573]",
  outline:
    "rounded-full border border-white/20 bg-white/5 px-5 py-3 text-sm font-semibold text-slate-100 hover:border-white/35 hover:bg-white/10",
  inline: "text-sm font-semibold text-[#3ddc8f] underline underline-offset-4 hover:text-[#6bf0ab]",
  icon: "h-9 w-9 rounded-lg border border-white/15 bg-white/5 text-slate-100 hover:border-white/30 hover:bg-white/10",
};

export function WhatsAppButton({ message, label, variant = "solid", className = "", plan }: Props) {
  const { t } = useLanguage();
  const pathname = usePathname();
  const href = whatsappHref(message);
  if (!href) return null;

  const text = label ?? t.contact.whatsappCta;

  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      onClick={() => track({ t: "wa", p: pathname ?? undefined, plan })}
      className={`${BASE} ${VARIANTS[variant]} ${className}`}
      aria-label={variant === "icon" ? text : undefined}
      title={variant === "icon" ? text : undefined}
    >
      <MessageCircle className="h-4 w-4 shrink-0" aria-hidden="true" />
      {variant !== "icon" && <span>{text}</span>}
    </a>
  );
}
