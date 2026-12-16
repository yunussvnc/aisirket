import type { Metadata } from "next";
import { ReviewAssistantClient } from "@/components/ReviewAssistantClient";
import { REVIEW_FAQ, REVIEW_PLANS } from "@/config/review-assistant";
import { siteConfig } from "@/config/site";

const PAGE_PATH = "/yorum-asistani";
const PAGE_TITLE = "Yorum Asistanı — Yorumlara marka sesinizle cevap taslakları";
const PAGE_DESCRIPTION =
  "Google, Instagram, WhatsApp ve mağaza yorumlarını tek kutuda toplayın. ButikAI Yorum Asistanı her yorum için markanızın sesiyle 40–90 kelimelik nazik cevap taslağı üretir; yorumlarınız saklanmaz.";

export const metadata: Metadata = {
  title: PAGE_TITLE,
  description: PAGE_DESCRIPTION,
  alternates: { canonical: `${siteConfig.url}${PAGE_PATH}` },
  keywords: [
    "yorum asistanı",
    "Google yorumlarına cevap",
    "Instagram yorumlarına cevap",
    "müşteri yorumu cevaplama",
    "yapay zekâ yorum cevabı",
    "ButikAI",
  ],
  openGraph: {
    type: "website",
    locale: "tr_TR",
    url: `${siteConfig.url}${PAGE_PATH}`,
    siteName: siteConfig.name,
    title: PAGE_TITLE,
    description: PAGE_DESCRIPTION,
    images: [{ url: "https://butikai.online/opengraph-image", width: 1200, height: 630 }],
  },
  twitter: {
    card: "summary_large_image",
    title: PAGE_TITLE,
    description: PAGE_DESCRIPTION,
  },
};

function JsonLd({ data }: { data: Record<string, unknown> }) {
  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(data).replace(/</g, "\\u003c") }}
    />
  );
}

export default function ReviewAssistantPage() {
  const software = {
    "@context": "https://schema.org",
    "@type": "SoftwareApplication",
    name: "ButikAI Yorum Asistanı",
    applicationCategory: "BusinessApplication",
    operatingSystem: "Web",
    url: `${siteConfig.url}${PAGE_PATH}`,
    inLanguage: "tr-TR",
    description: PAGE_DESCRIPTION,
    featureList: [
      "Google, Instagram, WhatsApp ve mağaza yorumlarını tek kutuda toplama",
      "Marka sesine göre 40–90 kelimelik cevap taslağı",
      "Yorumun diliyle aynı dilde yanıt",
      "Yorum metinlerini saklamama",
    ],
    offers: REVIEW_PLANS.map((plan) => ({
      "@type": "Offer",
      name: plan.name,
      price: String(plan.price),
      priceCurrency: "TRY",
      description: plan.replies,
      url: `${siteConfig.url}${PAGE_PATH}#fiyatlar`,
    })),
    publisher: {
      "@type": "Organization",
      name: siteConfig.name,
      url: siteConfig.url,
    },
  };
  const faq = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: REVIEW_FAQ.map((item) => ({
      "@type": "Question",
      name: item.q,
      acceptedAnswer: { "@type": "Answer", text: item.a },
    })),
  };

  return (
    <>
      <JsonLd data={software} />
      <JsonLd data={faq} />
      <ReviewAssistantClient />
    </>
  );
}
