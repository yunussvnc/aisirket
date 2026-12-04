import type { Metadata } from "next";
import { HomeClient } from "@/components/HomeClient";

export const metadata: Metadata = {
  title: "ButikAI — İşletmenizin Geleceğini Yapay Zekâ ile İnşa Edin",
  description:
    "ButikAI, işletmeler için yapay zekâ destekli müşteri iletişimi, dijital otomasyon ve AI Şirket OS yönetim sistemleri geliştirir.",
};

export default function HomePage() {
  return <HomeClient />;
}
