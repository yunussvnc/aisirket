import type { Metadata } from "next";
import { BulClient } from "@/components/BulClient";

export const metadata: Metadata = {
  title: "Bana uygun demo",
  description:
    "Beş soruda size uygun hizmet demosunu bulun. Cevaplar tarayıcıda değerlendirilir, sunucuya gönderilmez.",
};

export default function BulPage() {
  return <BulClient />;
}
