import type { MetadataRoute } from "next";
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
  "/ornekler",
  "/ai-company-os",
  "/contact",
  "/privacy-policy",
  "/terms-of-service",
  "/data-deletion",
] as const;

export default function sitemap(): MetadataRoute.Sitemap {
  const baseEntries: MetadataRoute.Sitemap = ROUTES.map((route) => ({
    url: `${siteConfig.url}${route}`,
    lastModified: siteConfig.legalLastUpdated,
    changeFrequency: route === "" ? "weekly" : "monthly",
    priority:
      route === ""
        ? 1
        : route === "/ai-company-os" || route === "/services" || route === "/ornekler" || route === "/fiyatlar"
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

  return [...baseEntries, ...sectorEntries, ...demoEntries];
}
