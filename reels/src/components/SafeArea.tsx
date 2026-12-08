import React from "react";
import { AbsoluteFill, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONTS, SAFE, trUpper } from "../theme";

interface SafeAreaProps {
  children: React.ReactNode;
  showDisclaimer?: boolean;
}

/**
 * Full-bleed warm editorial backdrop + strict Instagram Reels safe-area container.
 * All text and key visuals render inside x:[64..940] (<=960), y:[260..1480] (<=1500).
 */
export const SafeArea: React.FC<SafeAreaProps> = ({ children, showDisclaimer = true }) => {
  const frame = useCurrentFrame();
  const { durationInFrames } = useVideoConfig();
  const progress = interpolate(frame, [0, Math.max(1, durationInFrames - 1)], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill
      lang="tr"
      style={{
        background: `radial-gradient(circle at 22% 14%, ${COLORS.deepGlow} 0%, ${COLORS.deep} 54%, #080706 100%)`,
        color: COLORS.ink,
        fontFamily: FONTS.sans,
      }}
    >
      {/* Subtle architectural hairlines (pear.no reference, purely decorative) */}
      <div
        style={{
          position: "absolute",
          left: 36,
          top: 0,
          bottom: 0,
          width: 1,
          backgroundColor: COLORS.borderSubtle,
        }}
      />
      <div
        style={{
          position: "absolute",
          left: 36,
          top: SAFE.top,
          width: 2,
          height: SAFE.height * progress,
          backgroundColor: COLORS.accent,
        }}
      />

      {/* Strict safe-area content box: x:[64..940], y:[260..1480] */}
      <div
        data-safe-box="true"
        style={{
          position: "absolute",
          left: SAFE.left,
          top: SAFE.top,
          width: SAFE.width,
          height: SAFE.height,
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          boxSizing: "border-box",
        }}
      >
        <div style={{ flex: 1, display: "flex", flexDirection: "column", minHeight: 0 }}>
          {children}
        </div>

        {showDisclaimer ? (
          <div
            data-safe-text="disclaimer"
            style={{
              height: 40,
              flexShrink: 0,
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
              borderTop: `1px solid ${COLORS.borderSubtle}`,
              paddingTop: 10,
              fontSize: 20,
              letterSpacing: "0.08em",
              color: COLORS.inkFaint,
            }}
          >
            <span>{trUpper("Örnek tasarım / simülasyon")}</span>
            <span style={{ color: COLORS.accent }}>butikai.online</span>
          </div>
        ) : null}
      </div>
    </AbsoluteFill>
  );
};
