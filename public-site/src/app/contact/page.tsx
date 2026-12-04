import type { Metadata } from "next";
import { ContactPageClient } from "@/components/ContactPageClient";

export const metadata: Metadata = {
  title: "İletişim",
  description:
    "ButikAI ile yapay zekâ otomasyon, web geliştirme ve AI Şirket OS hakkında iletişime geçin.",
};

export default function ContactPage() {
  return <ContactPageClient />;
}
