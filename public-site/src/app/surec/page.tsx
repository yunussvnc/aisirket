import type { Metadata } from "next";
import { SurecClient } from "@/components/SurecClient";
import { SUREC_META } from "@/content/pages/surec";

export const metadata: Metadata = SUREC_META;

export default function ProcessPage() {
  return <SurecClient />;
}
