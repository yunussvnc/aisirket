import { useId } from "react";
import Link from "next/link";

interface LogoProps {
  size?: "sm" | "md";
}

export function Logo({ size = "md" }: LogoProps) {
  const iconSize = size === "sm" ? 28 : 34;
  const gradId = `butikai-g-${useId()}`;
  return (
    <Link
      href="/"
      className="group inline-flex items-center gap-2.5 focus-visible:rounded-lg"
      aria-label="ButikAI"
    >
      <span
        className="relative flex items-center justify-center rounded-xl border border-white/15 bg-white/5 transition-transform duration-300 group-hover:scale-105"
        style={{ width: iconSize, height: iconSize }}
        aria-hidden="true"
      >
        <svg
          width={iconSize - 10}
          height={iconSize - 10}
          viewBox="0 0 24 24"
          fill="none"
          xmlns="http://www.w3.org/2000/svg"
        >
          <defs>
            <linearGradient id={gradId} x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
              <stop stopColor="#F6BF9C" />
              <stop offset="0.5" stopColor="#F0A57A" />
              <stop offset="1" stopColor="#D79F93" />
            </linearGradient>
          </defs>
          <circle cx="12" cy="12" r="8.5" stroke={`url(#${gradId})`} strokeWidth="2.2" />
          <path
            d="M12 6.2L16.8 12L12 17.8L7.2 12L12 6.2Z"
            fill={`url(#${gradId})`}
            fillOpacity="0.88"
          />
          <circle cx="12" cy="12" r="2.1" fill="#0d0b0a" />
        </svg>
      </span>
      <span className="font-display text-lg font-bold tracking-tight text-slate-50">
        Butik
        <span className="ml-0.5 font-serif text-[1.2em] leading-none font-medium text-[var(--accent)]">AI</span>
      </span>
    </Link>
  );
}
