import type { Metadata } from "next";
import { ServicesClient } from "@/components/ServicesClient";

export const metadata: Metadata = {
  title: "Hizmetlerimiz",
  description:
    "WhatsApp AI müşteri temsilcisi, Instagram DM otomasyonu, CRM, randevu otomasyonu, web geliştirme ve işletmelere özel yapay zekâ ajanları.",
};

export default function ServicesPage() {
  return <ServicesClient />;
}
