import type { Metadata } from "next";
import { AiOsPageClient } from "@/components/AiOsPageClient";

export const metadata: Metadata = {
  title: "AI Şirket OS",
  description:
    "İşletmenizin departmanlarını yapay zekâ ajanlarıyla koordine eden AI Şirket OS ürün tanıtımı ve etkileşimli simülasyon demosu.",
};

export default function AiCompanyOsPage() {
  return <AiOsPageClient />;
}
