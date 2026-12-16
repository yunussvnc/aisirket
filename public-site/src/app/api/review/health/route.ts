import { connection, NextResponse } from "next/server";
import { publicHealth } from "@/lib/review-ai";

/** GET /api/review/health — aktif sağlayıcı ve anahtarların var/yok durumu (anahtar değeri dönmez). */
export async function GET() {
  await connection();
  return NextResponse.json(publicHealth(), {
    headers: { "Cache-Control": "no-store", "X-Robots-Tag": "noindex" },
  });
}
