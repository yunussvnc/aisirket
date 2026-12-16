import type { Metadata } from "next";
import { BulClient } from "@/components/BulClient";

export const metadata: Metadata = {
  title: "İşinizi ölçün",
  description:
    "Beş soruda size uygun hizmet demosunu bulun. Cevaplar tarayıcıda değerlendirilir, sunucuya gönderilmez. Measure your business: five questions, answered in your browser.",
};

export default function BulPage() {
  return <BulClient />;
}
