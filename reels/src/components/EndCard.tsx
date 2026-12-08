import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONTS, trUpper } from "../theme";

export const EndCard: React.FC = () => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = Math.round(0.5 * fps);

  return (
    <div
      data-safe-text="endcard"
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        justifyContent: "center",
        alignItems: "flex-start",
        gap: 32,
        opacity: interpolate(frame, [0, enter], [0, 1], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.2, 0.7, 0.1, 1),
        }),
        translate: `0px ${interpolate(frame, [0, enter], [24, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.2, 0.7, 0.1, 1),
        })}px`,
      }}
    >
      <div
        data-safe-text="endcard-eyebrow"
        style={{
          fontSize: 22,
          fontWeight: 600,
          letterSpacing: "0.16em",
          color: COLORS.accent,
        }}
      >
        {trUpper("Dijital Vitrin & Talep Akışı")}
      </div>

      <div
        data-safe-text="endcard-brand"
        style={{
          fontFamily: FONTS.display,
          fontSize: 112,
          fontWeight: 600,
          lineHeight: 0.96,
          letterSpacing: "-0.04em",
          color: COLORS.ink,
        }}
      >
        Butik
        <em
          style={{
            fontFamily: FONTS.serif,
            fontStyle: "italic",
            fontWeight: 500,
            color: COLORS.accent,
            marginLeft: 10,
          }}
        >
          AI
        </em>
      </div>

      <div
        data-safe-text="endcard-domain"
        style={{
          fontFamily: FONTS.sans,
          fontSize: 42,
          fontWeight: 500,
          letterSpacing: "0.02em",
          color: COLORS.inkSoft,
        }}
      >
        butikai.online
      </div>

      <div
        data-safe-text="endcard-cta"
        style={{
          marginTop: 12,
          padding: "28px 34px",
          borderRadius: 24,
          border: `1.5px solid rgba(240, 165, 122, 0.45)`,
          backgroundColor: COLORS.surfaceGlass,
          maxWidth: 820,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.display,
            fontSize: 42,
            fontWeight: 500,
            lineHeight: 1.28,
            color: COLORS.ink,
          }}
        >
          Örnek sitenizi görmek için DM&apos;den{" "}
          <span style={{ color: COLORS.accent, fontWeight: 600 }}>&apos;DEMO&apos;</span> yazın.
        </div>
      </div>
    </div>
  );
};
