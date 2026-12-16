/**
 * Central site configuration.
 * Update contact details here (or via NEXT_PUBLIC_* env vars) — every page reads from this file.
 * Do not put secrets in this file: it is bundled into the frontend.
 */
export const siteConfig = {
  name: "ButikAI",
  url: (process.env.NEXT_PUBLIC_SITE_URL ?? "https://butikai.online").replace(/\/$/, ""),
  /** Public contact e-mail. Leave empty until a real address is confirmed. */
  contactEmail: process.env.NEXT_PUBLIC_CONTACT_EMAIL ?? "yunusemree.sevinc@gmail.com",
  /** Official Instagram account. */
  instagramHandle: "@butikai.app",
  instagramUrl: "https://instagram.com/butikai.app",
  /**
   * WhatsApp hattı. Varsayılan olarak patronun yayınlanan numarası kullanılır;
   * `NEXT_PUBLIC_WHATSAPP_NUMBER` ile (uluslararası biçim, yalnız rakam) geçersiz kılınabilir.
   * Boş bırakılırsa sitedeki tıkla-yaz butonları görünmez ve iletişim sayfası
   * "hat yayınlanmadı" notunu gösterir.
   */
  whatsappNumber: process.env.NEXT_PUBLIC_WHATSAPP_NUMBER ?? "905454690647",
  location: { tr: "Türkiye", en: "Türkiye" },
  legalLastUpdated: "2026-12-04",
} as const;

export type ServiceStatus = "available" | "demo" | "development" | "soon";

/** Service availability. Change a status here when a service goes live. */
export const serviceStatus: Record<string, ServiceStatus> = {
  factory: "demo",
  whatsapp: "demo",
  instagram: "demo",
  callcenter: "demo",
  crm: "demo",
  appointments: "demo",
  web: "available",
  social: "demo",
  process: "demo",
  agents: "demo",
  leadfinder: "demo",
  ads: "demo",
  content: "demo",
  devagent: "demo",
  brand: "demo",
  rnd: "demo",
  erp: "demo",
  team: "demo",
};

export const navRoutes = [
  { href: "/", key: "home" },
  { href: "/services", key: "services" },
  { href: "/fiyatlar", key: "pricing" },
  { href: "/ornekler", key: "examples" },
  { href: "/ai-company-os", key: "os" },
  { href: "/about", key: "about" },
  { href: "/contact", key: "contact" },
] as const;
