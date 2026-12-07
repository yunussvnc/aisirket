import { NextResponse, type NextRequest } from "next/server";
import { SERVICE_DEMO_SLUGS } from "@/content/demos/types";

const KNOWN_SLUGS = new Set<string>(SERVICE_DEMO_SLUGS);

/**
 * With Cache Components enabled, dynamic route segments stream with HTTP 200
 * before page-level `notFound()` runs. Reject unknown `/hizmetler/*` slugs here
 * so crawlers and clients receive a genuine HTTP 404 status.
 */
export function proxy(request: NextRequest) {
  const rest = request.nextUrl.pathname
    .replace(/^\/hizmetler\/?/, "")
    .replace(/\/$/, "");
  if (!rest || !KNOWN_SLUGS.has(rest)) {
    return NextResponse.rewrite(new URL("/_not-found", request.url), {
      status: 404,
    });
  }
  return NextResponse.next();
}

export const config = {
  matcher: "/hizmetler/:path*",
};
