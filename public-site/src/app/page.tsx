import type { Metadata } from "next";
import { HomeClient } from "@/components/HomeClient";

export const metadata: Metadata = {
  title: {
    absolute: "ButikAI — Her İşletmenin Kendi Sahnesi Olsun",
  },
  description:
    "Kafe, klinik, otel ya da atölye: işletmenize özel hareketli, mobil uyumlu web siteleri ve yapay zekâ otomasyonları.",
};

export default function HomePage() {
  return <HomeClient />;
}
