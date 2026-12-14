import { siteConfig } from "@/config/site";

/**
 * WhatsApp tıkla-yaz bağlantısı üretir.
 * Numara tanımlı değilse `null` döner; çağıran taraf forma yönlendirmelidir.
 */
export function whatsappHref(message: string): string | null {
  const digits = siteConfig.whatsappNumber.replace(/\D/g, "");
  if (digits.length < 10) return null;
  const text = message.trim();
  return `https://wa.me/${digits}${text ? `?text=${encodeURIComponent(text)}` : ""}`;
}

/** Numara yayında mı? */
export const hasWhatsApp = () => siteConfig.whatsappNumber.replace(/\D/g, "").length >= 10;
