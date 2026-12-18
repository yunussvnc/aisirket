import { NextResponse } from "next/server";
import { z } from "zod";
import { METRIC_DEVICES, METRIC_SOURCES, recordEvent } from "@/lib/metrics";

const schema = z.object({
  t: z.enum(["pv", "cta", "wa", "lead"]),
  p: z.string().max(200).optional(),
  plan: z.string().max(40).optional(),
  s: z.string().max(64).optional(),
  ref: z.enum(METRIC_SOURCES).optional(),
  dev: z.enum(METRIC_DEVICES).optional(),
});

export async function POST(request: Request) {
  try {
    if (!request.headers.get("content-type")?.startsWith("application/json")) {
      return new NextResponse(null, { status: 415 });
    }
    const parsed = schema.safeParse(await request.json());
    if (!parsed.success) return new NextResponse(null, { status: 400 });

    await recordEvent({ ...parsed.data, ts: new Date().toISOString() });
    return new NextResponse(null, { status: 204 });
  } catch {
    // Ölçüm uç noktası asla 500 döndürmesin; istemci akışı etkilenmesin.
    return new NextResponse(null, { status: 204 });
  }
}
