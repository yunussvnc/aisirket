import type { MetadataRoute } from "next";
import { siteConfig } from "@/config/site";

const ROUTES = [
  "",
  "/about",
  "/services",
  "/ornekler",
  "/ai-company-os",
  "/contact",
  "/privacy-policy",
  "/terms-of-service",
  "/data-deletion",
] as const;

export default function sitemap(): MetadataRoute.Sitemap {
  return ROUTES.map((route) => ({
    url: `${siteConfig.url}${route}`,
    lastModified: siteConfig.legalLastUpdated,
    changeFrequency: route === "" ? "weekly" : "monthly",
    priority: route === "" ? 1 : route === "/ai-company-os" || route === "/services" || route === "/ornekler" ? 0.9 : 0.7,
  }));
}
