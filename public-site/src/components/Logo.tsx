import Link from "next/link";

interface LogoProps {
  size?: "sm" | "md";
}

export function Logo({ size = "md" }: LogoProps) {
  const iconSize = size === "sm" ? 28 : 34;
  return (
    <Link
      href="/"
      className="group inline-flex items-center gap-2.5 focus-visible:rounded-lg"
      aria-label="ButikAI"
    >
      <span
        className="relative flex items-center justify-center rounded-xl border border-white/15 bg-gradient-to-br from-violet-600/30 via-blue-600/20 to-teal-400/25 shadow-[0_0_24px_rgba(59,130,246,0.28)] transition-transform duration-300 group-hover:scale-105"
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
            <linearGradient id="orkiva-g" x1="2" y1="2" x2="22" y2="22" gradientUnits="userSpaceOnUse">
              <stop stopColor="#2DD4BF" />
              <stop offset="0.5" stopColor="#3B82F6" />
              <stop offset="1" stopColor="#A855F7" />
            </linearGradient>
          </defs>
          <circle cx="12" cy="12" r="8.5" stroke="url(#orkiva-g)" strokeWidth="2.2" />
          <path
            d="M12 6.2L16.8 12L12 17.8L7.2 12L12 6.2Z"
            fill="url(#orkiva-g)"
            fillOpacity="0.88"
          />
          <circle cx="12" cy="12" r="2.1" fill="#030712" />
        </svg>
      </span>
      <span className="font-display text-lg font-bold tracking-tight text-slate-50">
        Butik
        <span className="bg-gradient-to-r from-teal-300 via-sky-400 to-violet-400 bg-clip-text text-transparent">
          AI
        </span>
      </span>
    </Link>
  );
}
