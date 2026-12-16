import type { MetadataRoute } from "next";
import { readFileSync } from "node:fs";
import path from "node:path";
import { PRICING_PUBLIC } from "@/config/pricing";
import { EXAMPLES_SHOWCASE } from "@/config/scenes";
import { siteConfig } from "@/config/site";
import { SERVICE_DEMO_SLUGS } from "@/content/demos/types";

const ROUTES = [
  "",
  "/about",
  "/services",
  "/fiyatlar",
  "/surec",
  "/sss",
  "/sektorler",
  "/bul",
  "/yorum-asistani",
  "/ornekler",
  "/ai-company-os",
  "/contact",
  "/privacy-policy",
  "/terms-of-service",
  "/data-deletion",
] as const;

/** Yorum Asistanı SEO sayfaları build sırasında scripts/generate-seo.js ile üretilir. */
function reviewSeoEntries(): MetadataRoute.Sitemap {
  try {
    const file = path.join(process.cwd(), "public", "seo", "yorum-asistani", "index.json");
    const parsed = JSON.parse(readFileSync(file, "utf8")) as {
      pages?: { url?: string }[];
    };
    return (parsed.pages ?? [])
      .filter((page): page is { url: string } => typeof page.url === "string")
      .map((page) => ({
        url: page.url,
        lastModified: siteConfig.legalLastUpdated,
        changeFrequency: "monthly" as const,
        priority: 0.6,
      }));
  } catch {
    return [];
  }
}

export default function sitemap(): MetadataRoute.Sitemap {
  const baseEntries: MetadataRoute.Sitemap = ROUTES.filter((route) => PRICING_PUBLIC || route !== "/fiyatlar").map((route) => ({
    url: `${siteConfig.url}${route}`,
    lastModified: siteConfig.legalLastUpdated,
    changeFrequency: route === "" ? "weekly" : "monthly",
    priority:
      route === ""
        ? 1
        : route === "/ai-company-os" ||
            route === "/services" ||
            route === "/ornekler" ||
            route === "/fiyatlar" ||
            route === "/yorum-asistani"
          ? 0.9
          : 0.7,
  }));

  const sectorEntries: MetadataRoute.Sitemap = EXAMPLES_SHOWCASE.map(({ demo }) => ({
    url: `${siteConfig.url}/ornekler/${demo}`,
    lastModified: siteConfig.legalLastUpdated,
    changeFrequency: "monthly",
    priority: 0.85,
  }));

  const demoEntries: MetadataRoute.Sitemap = SERVICE_DEMO_SLUGS.map((slug) => ({
    url: `${siteConfig.url}/hizmetler/${slug}`,
    lastModified: siteConfig.legalLastUpdated,
    changeFrequency: "monthly",
    priority: 0.85,
  }));

  return [...baseEntries, ...sectorEntries, ...demoEntries, ...reviewSeoEntries()];
}
