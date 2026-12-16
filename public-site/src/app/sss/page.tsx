import type { Metadata } from "next";
import { SssClient } from "@/components/SssClient";
import { SSS_META } from "@/content/pages/sss";

export const metadata: Metadata = SSS_META;

export default function FaqPage() {
  return <SssClient />;
}
