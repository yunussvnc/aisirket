import { aiAjanlarDemo } from "./ai-ajanlar";
import { cagriMerkeziDemo } from "./cagri-merkezi";
import { crmDemo } from "./crm";
import { instagramDmDemo } from "./instagram-dm";
import { isSurecleriDemo } from "./is-surecleri";
import { randevuDemo } from "./randevu";
import { sosyalMedyaDemo } from "./sosyal-medya";
import {
  SERVICE_DEMO_SLUGS,
  type ServiceDemoScenario,
  type ServiceDemoSlug,
} from "./types";
import { whatsappTemsilciDemo } from "./whatsapp-temsilci";

export { SERVICE_DEMO_SLUGS };
export type { ServiceDemoScenario, ServiceDemoSlug };

export const SERVICE_DEMOS: Record<ServiceDemoSlug, ServiceDemoScenario> = {
  "whatsapp-temsilci": whatsappTemsilciDemo,
  "instagram-dm": instagramDmDemo,
  randevu: randevuDemo,
  crm: crmDemo,
  "sosyal-medya": sosyalMedyaDemo,
  "is-surecleri": isSurecleriDemo,
  "ai-ajanlar": aiAjanlarDemo,
  "cagri-merkezi": cagriMerkeziDemo,
};

export function isServiceDemoSlug(value: string): value is ServiceDemoSlug {
  return (SERVICE_DEMO_SLUGS as readonly string[]).includes(value);
}

export function getServiceDemo(slug: string): ServiceDemoScenario | null {
  if (!isServiceDemoSlug(slug)) return null;
  return SERVICE_DEMOS[slug];
}
