import type { Metadata } from "next";
import { PricingClient } from "@/components/PricingClient";

export const metadata: Metadata = {
  title: "Fiyatlar",
  description:
    "ButikAI paketleri: Vitrin, Randevu ve Otomasyon. Kurulum ve aylık bakım fiyatları, teslim süreleri, kapsam ve ticari koşullar tek sayfada.",
};

export default function PricingPage() {
  return <PricingClient />;
}
