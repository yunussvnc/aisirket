import { NextResponse, type NextRequest } from "next/server";
import { PRICING_PUBLIC } from "@/config/pricing";
import { SERVICE_DEMO_SLUGS } from "@/content/demos/types";

const KNOWN_SLUGS = new Set<string>(SERVICE_DEMO_SLUGS);

/**
 * With Cache Components enabled, dynamic route segments stream with HTTP 200
 * before page-level `notFound()` runs. Reject unknown `/hizmetler/*` slugs and
 * unauthorised `/trafik` requests here so clients receive a genuine HTTP 404.
 */
export function proxy(request: NextRequest) {
  const { pathname } = request.nextUrl;

  if (pathname === "/fiyatlar" || pathname === "/fiyatlar/") {
    // Fiyatlar geçici olarak yayında değil: kalıcı sinyal vermemek için 307.
    if (PRICING_PUBLIC) return NextResponse.next();
    return NextResponse.redirect(new URL("/contact", request.url), 307);
  }

  if (pathname === "/trafik" || pathname.startsWith("/trafik/")) {
    const expected = process.env.METRICS_KEY?.trim();
    const provided = request.nextUrl.searchParams.get("key") ?? "";
    if (!expected || provided !== expected) {
      return NextResponse.rewrite(new URL("/_not-found", request.url), { status: 404 });
    }
    return NextResponse.next();
  }

  const rest = pathname.replace(/^\/hizmetler\/?/, "").replace(/\/$/, "");
  if (!rest) {
    // Bare /hizmetler has no index page of its own: send visitors to the services overview.
    return NextResponse.redirect(new URL("/services", request.url), 308);
  }
  if (!KNOWN_SLUGS.has(rest)) {
    return NextResponse.rewrite(new URL("/_not-found", request.url), {
      status: 404,
    });
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/fiyatlar", "/hizmetler/:path*", "/trafik", "/trafik/:path*"],
};
