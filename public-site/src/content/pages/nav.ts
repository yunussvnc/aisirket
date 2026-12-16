import type { LocalizedText } from "@/config/pricing";

/** Yeni sayfaların gezinti etiketleri (sözlük dosyasına dokunmadan). */
export const EXTRA_NAV: Record<"surec" | "sss" | "sektorler", { href: string; label: LocalizedText }> = {
  surec: { href: "/surec", label: { tr: "Süreç", en: "Process" } },
  sss: { href: "/sss", label: { tr: "SSS", en: "FAQ" } },
  sektorler: { href: "/sektorler", label: { tr: "Sektörler", en: "Sectors" } },
};
