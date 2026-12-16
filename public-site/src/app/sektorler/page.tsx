import type { Metadata } from "next";
import { SektorlerClient } from "@/components/SektorlerClient";
import { SEKTORLER_META } from "@/content/pages/sektorler";

export const metadata: Metadata = SEKTORLER_META;

export default function SectorsPage() {
  return <SektorlerClient />;
}
