import type { Metadata, Viewport } from "next";
import { siteConfig } from "@/config/site";
import { AmbientBackground } from "@/components/AmbientBackground";
import { Footer } from "@/components/Footer";
import { Header } from "@/components/Header";
import { Providers } from "@/components/Providers";
import "./globals.css";

export const viewport: Viewport = {
  themeColor: "#030712",
  width: "device-width",
  initialScale: 1,
};

export const metadata: Metadata = {
  metadataBase: new URL(siteConfig.url),
  title: {
    default: "ButikAI — Yapay Zekâ ve Dijital Otomasyon",
    template: "%s | ButikAI",
  },
  description:
    "ButikAI, işletmeler için yapay zekâ destekli müşteri iletişimi, dijital otomasyon ve AI Şirket OS yönetim sistemleri geliştirir.",
  applicationName: siteConfig.name,
  keywords: [
    "ButikAI",
    "AI Şirket OS",
    "yapay zekâ otomasyon",
    "WhatsApp AI müşteri temsilcisi",
    "Instagram DM otomasyonu",
    "AI Company OS",
  ],
  openGraph: {
    type: "website",
    locale: "tr_TR",
    alternateLocale: "en_US",
    url: siteConfig.url,
    siteName: siteConfig.name,
    title: "ButikAI — İşletmenizin Geleceğini Yapay Zekâ ile İnşa Edin",
    description:
      "Türkiye merkezli bağımsız yapay zekâ ve dijital otomasyon girişimi.",
  },
  twitter: {
    card: "summary_large_image",
    title: "ButikAI — Yapay Zekâ ve Dijital Otomasyon",
    description:
      "İşletmeler için yapay zekâ destekli müşteri iletişimi, dijital otomasyon ve akıllı yönetim sistemleri.",
  },
  robots: {
    index: true,
    follow: true,
  },
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html lang="tr" className="h-full antialiased">
      <body className="flex min-h-full flex-col text-slate-100 selection:bg-teal-400/30 selection:text-teal-100">
        <Providers>
          <AmbientBackground />
          <Header />
          <main id="main-content" className="flex-1">
            {children}
          </main>
          <Footer />
        </Providers>
      </body>
    </html>
  );
}
