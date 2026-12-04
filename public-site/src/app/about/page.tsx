import type { Metadata } from "next";
import { AboutClient } from "@/components/AboutClient";

export const metadata: Metadata = {
  title: "Hakkımızda",
  description:
    "ButikAI, Türkiye merkezli bağımsız yapay zekâ, yazılım geliştirme ve dijital otomasyon girişimidir.",
};

export default function AboutPage() {
  return <AboutClient />;
}
