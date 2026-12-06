import type { Metadata } from "next";
import { ExamplesClient } from "@/components/ExamplesClient";

export const metadata: Metadata = {
  title: "Örnek siteler",
  description:
    "Kafe, restoran, butik otel, pilates stüdyosu, diş kliniği ve mimarlık ofisi için hazırlanmış, her biri kendi hareketiyle çalışan canlı web sitesi demoları.",
};

export default function ExamplesPage() {
  return <ExamplesClient />;
}
