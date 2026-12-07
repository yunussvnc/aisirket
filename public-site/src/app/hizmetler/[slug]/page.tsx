import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { DemoShell } from "@/components/demo/DemoShell";
import { getServiceDemo, SERVICE_DEMO_SLUGS } from "@/content/demos";

export function generateStaticParams() {
  return SERVICE_DEMO_SLUGS.map((slug) => ({ slug }));
}

export async function generateMetadata({
  params,
}: PageProps<"/hizmetler/[slug]">): Promise<Metadata> {
  const { slug } = await params;
  const demo = getServiceDemo(slug);
  if (!demo) {
    return { title: "Sayfa Bulunamadı" };
  }
  return {
    title: `${demo.title.tr} — Örnek Demo`,
    description: demo.shortDescription.tr,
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
