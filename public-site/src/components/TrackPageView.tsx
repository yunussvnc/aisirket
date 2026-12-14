"use client";

import { useEffect } from "react";
import { usePathname } from "next/navigation";
import { track } from "@/lib/track-client";

/**
 * Sayfa görüntülemesini oturum başına bir kez kaydeder.
 * Gizli/teknik yolları (api, _next) saymaz.
 */
export function TrackPageView() {
  const pathname = usePathname();

  useEffect(() => {
    if (!pathname || pathname.startsWith("/api") || pathname.startsWith("/_next")) return;
    const key = `butikai-pv:${pathname}`;
    try {
      if (window.sessionStorage.getItem(key)) return;
      window.sessionStorage.setItem(key, "1");
    } catch {
      // Depolama kapalıysa yine de say; tekrar riski kabul edilebilir.
    }
    track({ t: "pv", p: pathname });
  }, [pathname]);

  return null;
}
