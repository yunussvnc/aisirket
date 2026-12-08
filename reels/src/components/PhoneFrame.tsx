import React from "react";
import {
  Easing,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { COLORS } from "../theme";

interface PhoneFrameProps {
  /** File name under reels/public/captures/ */
  clip: string;
  /** Optional start offset in seconds within the captured clip */
  startFromSec?: number;
  /** Optional playback speed multiplier */
  playbackRate?: number;
  /** Outer height in px (defaults to 900 for hero, 940 for demo scenes) */
  height?: number;
  /** Keep frame 0 immediately visible */
  immediate?: boolean;
}

/**
 * Large, high-legibility editorial phone frame (640px wide, safely inside 876px SafeArea).
 * Speaker bar sits inside the top bezel strip above the screen so mobile site navbars
 * are 100% unobstructed.
 */
export const PhoneFrame: React.FC<PhoneFrameProps> = ({
  clip,
  startFromSec = 0,
  playbackRate = 1,
  height = 930,
  immediate = false,
}) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const enter = immediate ? 6 : Math.round(0.45 * fps);

  return (
    <div
      style={{
        display: "flex",
        justifyContent: "center",
        alignItems: "flex-start",
        flex: 1,
        minHeight: 0,
        opacity: immediate
          ? 1
          : interpolate(frame, [0, enter], [0, 1], {
              extrapolateLeft: "clamp",
              extrapolateRight: "clamp",
              easing: Easing.bezier(0.2, 0.7, 0.1, 1),
            }),
        translate: `0px ${interpolate(frame, [0, enter], [immediate ? 10 : 28, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.2, 0.7, 0.1, 1),
        })}px`,
      }}
    >
      <div
        data-phone-frame="true"
        style={{
          position: "relative",
          width: 520,
          height,
          borderRadius: 46,
          padding: "0 12px 12px 12px",
          backgroundColor: "#171311",
          border: `1.5px solid rgba(244, 239, 232, 0.26)`,
          boxShadow:
            "0 34px 90px rgba(0, 0, 0, 0.65), 0 0 0 1px rgba(240, 165, 122, 0.12)",
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
        }}
      >
        {/* Top bezel band with speaker pill — sits ABOVE the screen, zero overlap with site header */}
        <div
          style={{
            height: 30,
            flexShrink: 0,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <div
            style={{
              width: 92,
              height: 8,
              borderRadius: 999,
              backgroundColor: "rgba(244, 239, 232, 0.22)",
            }}
          />
        </div>

        {/* Inner screen mask — mobile site starts cleanly below bezel */}
        <div
          style={{
            position: "relative",
            width: "100%",
            flex: 1,
            minHeight: 0,
            borderRadius: 36,
            overflow: "hidden",
            backgroundColor: COLORS.deep,
          }}
        >
          <OffthreadVideo
            src={staticFile(`captures/${clip}`)}
            startFrom={Math.round(startFromSec * fps)}
            playbackRate={playbackRate}
            muted
            style={{
              width: "100%",
              height: "100%",
              objectFit: "contain",
              objectPosition: "top center",
              backgroundColor: COLORS.deep,
            }}
          />
        </div>
      </div>
    </div>
  );
};
