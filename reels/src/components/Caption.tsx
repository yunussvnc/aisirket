import React from "react";
import { Easing, interpolate, useCurrentFrame, useVideoConfig } from "remotion";
import { COLORS, FONTS, trUpper } from "../theme";

interface CaptionProps {
  kicker?: string;
  text: string;
  size?: "hero" | "scene";
  align?: "left" | "center";
  /** Keep frame 0 immediately readable (no dark/blank opening frame) */
  immediate?: boolean;
}

/** Render "plain *accent* plain" with Cormorant italic accent words. */
function renderAccentText(text: string) {
  return text.split("*").map((part, idx) =>
    idx % 2 === 1 ? (
      <em
        key={idx}
        style={{
          fontFamily: FONTS.serif,
          fontStyle: "italic",
          fontWeight: 500,
          color: COLORS.accent,
          fontSize: "1.06em",
        }}
      >
        {part}
      </em>
    ) : (
      <span key={idx}>{part}</span>
    ),
  );
}

export const Caption: React.FC<CaptionProps> = ({
  kicker,
  text,
  size = "scene",
  align = "left",
  immediate = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enterFrames = immediate ? 6 : Math.round(0.4 * fps);

  return (
    <div
      data-safe-text="caption"
      style={{
        textAlign: align,
        opacity: immediate
          ? 1
          : interpolate(frame, [0, enterFrames], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.2, 0.7, 0.1, 1),
            }),
        translate: `0px ${interpolate(frame, [0, enterFrames], [immediate ? 8 : 22, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.2, 0.7, 0.1, 1),
        })}px`,
      }}
    >
      {kicker ? (
        <div
          data-safe-text="kicker"
          style={{
            display: "inline-block",
            padding: "7px 16px",
            borderRadius: 999,
            border: `1px solid ${COLORS.line}`,
            backgroundColor: COLORS.surfaceGlass,
            fontSize: 21,
            fontWeight: 600,
            letterSpacing: "0.12em",
            color: COLORS.accent,
            marginBottom: size === "hero" ? 14 : 12,
          }}
        >
          {trUpper(kicker)}
        </div>
      ) : null}
      <div
        data-safe-text="headline"
        style={{
          fontFamily: FONTS.display,
          fontWeight: 600,
          fontSize: size === "hero" ? 88 : 64,
          lineHeight: size === "hero" ? 1.04 : 1.08,
          letterSpacing: "-0.028em",
          color: COLORS.ink,
          maxWidth: 876,
          textWrap: "balance",
          margin: align === "center" ? "0 auto" : undefined,
        }}
      >
        {renderAccentText(text)}
      </div>
    </div>
  );
};
