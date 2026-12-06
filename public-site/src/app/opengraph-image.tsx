import { ImageResponse } from "next/og";

export const alt = "ButikAI — Web & AI Çözümleri";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

export default function OpenGraphImage() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          padding: "72px",
          background:
            "radial-gradient(circle at 20% 0%, #2a1d16 0%, #0d0b0a 58%, #090807 100%)",
          color: "#f4efe8",
          fontFamily: "sans-serif",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: "18px" }}>
          <div
            style={{
              width: "52px",
              height: "52px",
              borderRadius: "14px",
              background: "linear-gradient(135deg, #f0a57a, #d79f93, #b9776d)",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              fontSize: "26px",
              fontWeight: 800,
              color: "#0d0b0a",
            }}
          >
            B
          </div>
          <div style={{ fontSize: "34px", fontWeight: 700, letterSpacing: "-0.02em" }}>
            ButikAI
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: "20px", maxWidth: "960px" }}>
          <div
            style={{
              fontSize: "58px",
              fontWeight: 800,
              lineHeight: 1.08,
              letterSpacing: "-0.03em",
            }}
          >
            İşletmenizin Geleceğini Yapay Zekâ ile İnşa Edin.
          </div>
          <div style={{ fontSize: "26px", color: "#a9a095", lineHeight: 1.4 }}>
            AI Şirket OS · Müşteri İletişimi · Dijital Otomasyon
          </div>
        </div>

        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            fontSize: "20px",
            color: "#f0a57a",
          }}
        >
          <span>Türkiye merkezli bağımsız yapay zekâ girişimi</span>
          <span>@butikai.app</span>
        </div>
      </div>
    ),
    { ...size }
  );
}
