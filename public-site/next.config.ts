import type { NextConfig } from "next";

const securityHeaders = [
  { key: "X-Content-Type-Options", value: "nosniff" },
  { key: "X-Frame-Options", value: "DENY" },
  { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
  {
    key: "Permissions-Policy",
    value: "camera=(), microphone=(), geolocation=()",
  },
];

// Unlisted real-business salon proposals: must NEVER be indexed by search engines.
const UNLISTED_SALON_SLUGS = [
  "sibel-la",
  "kozyatagi-guzellik",
  "asia-kadikoy",
  "trend-beauty",
  "blue-white",
  "lavinia-beauty",
  "lune-acibadem",
  "elisa-world",
  "calista",
  "catmosfer",
];

const NOINDEX_HEADER = [{ key: "X-Robots-Tag", value: "noindex, nofollow, noarchive" }];

const nextConfig: NextConfig = {
  output: "standalone",
  poweredByHeader: false,
  cacheComponents: true,
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async headers() {
    return [
      {
        source: "/(.*)",
        headers: securityHeaders,
      },
      // Kilitli dahili trafik raporu: hiçbir koşulda indekslenmemeli.
      { source: "/trafik", headers: NOINDEX_HEADER },
      { source: "/trafik/:path*", headers: NOINDEX_HEADER },
      // Only the 10 unlisted real-salon proposals stay noindex; the 6 fictional sector demos are indexable.
      ...UNLISTED_SALON_SLUGS.flatMap((slug) => [
        { source: `/ornekler/${slug}`, headers: NOINDEX_HEADER },
        { source: `/ornekler/${slug}/:path*`, headers: NOINDEX_HEADER },
      ]),
    ];
  },
  // Static previews exported by scripts/export_examples.py live in public/ornekler/<slug>/index.html.
  async rewrites() {
    return [{ source: "/ornekler/:slug", destination: "/ornekler/:slug/index.html" }];
  },
};

export default nextConfig;
