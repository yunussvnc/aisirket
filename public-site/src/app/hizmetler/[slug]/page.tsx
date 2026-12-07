import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { DemoShell } from "@/components/demo/DemoShell";
import { siteConfig } from "@/config/site";
import { getServiceDemo, SERVICE_DEMO_SLUGS } from "@/content/demos";

const OG_IMAGE_URL = "https://butikai.online/opengraph-image";

export function generateStaticParams() {
  return SERVICE_DEMO_SLUGS.map((slug) => ({ slug }));
}

export async function generateMetadata({
  params,
}: PageProps<"/hizmetler/[slug]">): Promise<Metadata> {
  const { slug } = await params;
  const demo = getServiceDemo(slug);
  if (!demo) {
    return { title: "Sayfa Bulunamadı / Page Not Found" };
  }
  const title = `${demo.title.tr} (${demo.title.en})`;
  const description = `${demo.shortDescription.tr} — ${demo.shortDescription.en}`;
  const canonicalUrl = `${siteConfig.url}/hizmetler/${demo.slug}`;
  return {
    title: `${demo.title.tr} — Örnek Demo`,
    description,
    alternates: { canonical: canonicalUrl },
    openGraph: {
      type: "website",
      locale: "tr_TR",
      alternateLocale: "en_US",
      url: canonicalUrl,
      siteName: siteConfig.name,
      title,
      description,
      images: [
        {
          url: OG_IMAGE_URL,
          width: 1200,
          height: 630,
          alt: title,
        },
      ],
    },
    twitter: {
      card: "summary_large_image",
      title,
      description,
      images: [OG_IMAGE_URL],
    },
  };
}

export default async function ServiceDemoPage({
  params,
}: PageProps<"/hizmetler/[slug]">) {
  const { slug } = await params;
  const demo = getServiceDemo(slug);
  if (!demo) {
    notFound();
  }
  return <DemoShell scenario={demo} />;
}
