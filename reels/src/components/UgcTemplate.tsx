import React from "react";
import {
  AbsoluteFill,
  Audio,
  Easing,
  Img,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { COLORS, FONTS, SAFE, ensureFontsLoaded, trUpper } from "../theme";
import { EndCard } from "./EndCard";
import { PhoneFrame } from "./PhoneFrame";

export interface UgcBeat {
  /** Second inside the current scene when this caption line appears */
  atSec: number;
  /** Turkish caption line (supports *accent* markers) */
  text: string;
}

export interface UgcSceneSpec {
  /** Duration in seconds */
  durationSec: number;
  /** "presenter" = full-bleed creator shot, "demo" = blurred backdrop + phone demo */
  kind: "presenter" | "demo";
  /** Timed caption lines carry the whole message (no voiceover) */
  beats: UgcBeat[];
  /** Small category pill on demo scenes */
  kicker?: string;
  /** Captured clip filename in reels/public/captures/ (demo scenes) */
  clip?: string;
  /** Start offset in seconds inside the clip */
  startFromSec?: number;
}

export interface UgcSpec {
  id: string;
  slug: string;
  /** Label shown above presenter captions and on demo scenes */
  kicker: string;
  /** Presenter still under reels/public/ugc/ (AI-generated, simulation only) */
  presenterImage: string;
  /** Timed caption lines for the opening hook */
  hookBeats: UgcBeat[];
  hookDurationSec: number;
  scenes: UgcSceneSpec[];
  endDurationSec: number;
  /** Royalty-free instrumental bed under reels/public/music/ */
  musicFile: string;
  /** Offset in seconds inside the music bed (adds variety between ads) */
  musicStartSec: number;
  /** Frame index (at 30fps) best suited for the 1080x1920 cover image */
  coverFrame: number;
}

const FOOTER_TOP = SAFE.top + SAFE.height - 70;
const CAPTION_BOTTOM = 1920 - 1372;

/** Render "plain *accent* plain" with Cormorant italic accent words (UGC scale). */
function renderAccentText(text: string, accentSize = "1.07em") {
  return text.split("*").map((part, idx) =>
    idx % 2 === 1 ? (
      <em
        key={idx}
        style={{
          fontFamily: FONTS.serif,
          fontStyle: "italic",
          fontWeight: 500,
          color: COLORS.accent,
          fontSize: accentSize,
          letterSpacing: "-0.01em",
        }}
      >
        {part}
      </em>
    ) : (
      <span key={idx}>{part}</span>
    ),
  );
}

const LabelPill: React.FC<{ text: string }> = ({ text }) => (
  <div
    style={{
      display: "inline-flex",
      alignItems: "center",
      padding: "8px 18px",
      borderRadius: 999,
      border: `1px solid rgba(240, 165, 122, 0.42)`,
      backgroundColor: "rgba(13, 11, 10, 0.62)",
      fontSize: 20,
      fontWeight: 600,
      letterSpacing: "0.11em",
      color: COLORS.accent,
    }}
  >
    {trUpper(text)}
  </div>
);

/** Pick the active caption beat inside a sequence and animate its entrance. */
const BeatCaption: React.FC<{
  beats: UgcBeat[];
  variant: "hero" | "scene";
  kicker?: string;
  immediate?: boolean;
}> = ({ beats, variant, kicker, immediate = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const elapsed = frame / fps;
  let index = 0;
  for (let i = 0; i < beats.length; i += 1) {
    if (elapsed + 0.001 >= beats[i].atSec) index = i;
  }
  const since = Math.max(0, frame - Math.round(beats[index].atSec * fps));
  const isFirst = immediate && index === 0;
  const enterFrames = isFirst ? 4 : Math.round(0.16 * fps);
  const opacity = interpolate(since, [0, enterFrames], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });
  const translateY = interpolate(since, [0, enterFrames], [isFirst ? 8 : 18, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
    easing: Easing.bezier(0.2, 0.7, 0.1, 1),
  });
  const hero = variant === "hero";

  return (
    <div style={{ opacity, transform: `translateY(${translateY}px)` }}>
      {kicker ? (
        <div style={{ marginBottom: hero ? 18 : 12 }}>
          <LabelPill text={kicker} />
        </div>
      ) : null}
      <div
        data-safe-text="ugc-caption"
        style={{
          fontFamily: FONTS.display,
          fontWeight: 600,
          fontSize: hero ? 78 : 64,
          lineHeight: hero ? 1.04 : 1.08,
          letterSpacing: "-0.03em",
          color: COLORS.ink,
          maxWidth: SAFE.width,
          textWrap: "balance",
          textShadow: "0 6px 30px rgba(0,0,0,0.55), 0 2px 6px rgba(0,0,0,0.45)",
        }}
      >
        {renderAccentText(beats[index].text)}
      </div>
    </div>
  );
};

/**
 * Full-bleed creator-style shot with subtle handheld drift. The still is an
 * AI-generated illustration; the persistent footer marks it as a simulation.
 */
const PresenterShot: React.FC<{
  image: string;
  kicker: string;
  beats: UgcBeat[];
  durationInFrames: number;
  immediate?: boolean;
}> = ({ image, kicker, beats, durationInFrames, immediate = false }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const progress = frame / Math.max(1, durationInFrames);
  const scale = interpolate(progress, [0, 1], [1.07, 1.02]);
  const driftY = Math.sin(frame / 24) * 6;
  const driftX = Math.cos(frame / 31) * 4;
  const outFade = Math.round(0.22 * fps);
  const outStart = Math.max(0, durationInFrames - outFade);
  const sceneOpacity = interpolate(frame, [outStart, durationInFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <AbsoluteFill style={{ opacity: sceneOpacity, overflow: "hidden" }}>
      <Img
        src={staticFile(`ugc/${image}`)}
        style={{
          position: "absolute",
          left: "-3%",
          top: "-3%",
          width: "106%",
          height: "106%",
          objectFit: "cover",
          objectPosition: "50% 24%",
          transform: `translate(${driftX}px, ${driftY}px) scale(${scale})`,
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "linear-gradient(180deg, rgba(10,8,7,0.62) 0%, rgba(10,8,7,0.10) 22%, rgba(10,8,7,0.0) 44%, rgba(10,8,7,0.72) 70%, rgba(10,8,7,0.95) 100%)",
        }}
      />
      <AbsoluteFill
        style={{
          background:
            "radial-gradient(ellipse at 50% 38%, rgba(240,165,122,0.10) 0%, rgba(13,11,10,0) 58%)",
        }}
      />
      <div
        style={{
          position: "absolute",
          left: SAFE.left,
          width: SAFE.width,
          bottom: CAPTION_BOTTOM,
        }}
      >
        <BeatCaption beats={beats} variant="hero" kicker={kicker} immediate={immediate} />
      </div>
    </AbsoluteFill>
  );
};

/** Blurred creator backdrop + timed caption + live phone demo. */
const DemoShot: React.FC<{
  kicker?: string;
  beats: UgcBeat[];
  clip: string;
  startFromSec: number;
  durationInFrames: number;
}> = ({ kicker, beats, clip, startFromSec, durationInFrames }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const outFade = Math.round(0.22 * fps);
  const outStart = Math.max(0, durationInFrames - outFade);
  const opacity = interpolate(frame, [outStart, durationInFrames], [1, 0], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  return (
    <div
      style={{
        position: "absolute",
        left: SAFE.left,
        top: SAFE.top,
        width: SAFE.width,
        height: FOOTER_TOP - SAFE.top - 14,
        display: "flex",
        flexDirection: "column",
        gap: 16,
        opacity,
      }}
    >
      <div
        style={{
          flexShrink: 0,
          minHeight: 186,
          maxHeight: 200,
          display: "flex",
          alignItems: "flex-end",
        }}
      >
        <BeatCaption beats={beats} variant="scene" kicker={kicker} />
      </div>
      <PhoneFrame clip={clip} startFromSec={startFromSec} height={905} />
    </div>
  );
};

/** Persistent honest label: simulation, AI visuals, not a customer testimonial. */
const UgcChrome: React.FC = () => {
  return (
    <div
      data-safe-text="ugc-disclaimer"
      style={{
        position: "absolute",
        left: SAFE.left,
        top: FOOTER_TOP,
        width: SAFE.width,
        borderTop: `1px solid ${COLORS.borderSubtle}`,
        paddingTop: 9,
        display: "flex",
        flexDirection: "column",
        gap: 3,
        fontSize: 18,
        lineHeight: 1.2,
        letterSpacing: "0.05em",
        color: COLORS.inkFaint,
      }}
    >
      <span>{trUpper("Örnek tanıtım · Yapay zekâ görseli · Seslendirme yok")}</span>
      <span style={{ display: "flex", justifyContent: "space-between" }}>
        <span>{trUpper("Gerçek müşteri yorumu değildir")}</span>
        <span style={{ color: COLORS.accent }}>butikai.online</span>
      </span>
    </div>
  );
};

export const UgcTemplate: React.FC<{ spec: UgcSpec }> = ({ spec }) => {
  ensureFontsLoaded();
  const { fps } = useVideoConfig();

  const hookFrames = Math.round(spec.hookDurationSec * fps);
  const endFrames = Math.round(spec.endDurationSec * fps);

  let cursor = hookFrames;
  const scheduledScenes = spec.scenes.map((scene) => {
    const from = cursor;
    const durationInFrames = Math.round(scene.durationSec * fps);
    cursor += durationInFrames;
    return { ...scene, from, durationInFrames };
  });
  const endFrom = cursor;

  return (
    <AbsoluteFill
      lang="tr"
      style={{
        backgroundColor: COLORS.deep,
        color: COLORS.ink,
        fontFamily: FONTS.sans,
      }}
    >
      {/* No voiceover: a quiet, license-free instrumental bed carries the audio */}
      <Audio
        src={staticFile(`music/${spec.musicFile}`)}
        startFrom={Math.round(spec.musicStartSec * fps)}
        volume={0.42}
      />

      {/* Persistent blurred creator backdrop for demo + end scenes */}
      <AbsoluteFill>
        <Img
          src={staticFile(`ugc/${spec.presenterImage}`)}
          style={{
            width: "100%",
            height: "100%",
            objectFit: "cover",
            objectPosition: "50% 26%",
            filter: "blur(30px) brightness(0.4) saturate(0.85)",
            transform: "scale(1.14)",
          }}
        />
        <AbsoluteFill
          style={{
            background:
              "linear-gradient(180deg, rgba(13,11,10,0.74) 0%, rgba(13,11,10,0.56) 42%, rgba(13,11,10,0.92) 100%)",
          }}
        />
      </AbsoluteFill>

      <Sequence durationInFrames={hookFrames}>
        <PresenterShot
          image={spec.presenterImage}
          kicker={spec.kicker}
          beats={spec.hookBeats}
          durationInFrames={hookFrames}
          immediate
        />
      </Sequence>

      {scheduledScenes.map((scene, idx) => (
        <Sequence
          key={`${spec.id}-scene-${idx}`}
          from={scene.from}
          durationInFrames={scene.durationInFrames}
        >
          {scene.kind === "presenter" ? (
            <PresenterShot
              image={spec.presenterImage}
              kicker={spec.kicker}
              beats={scene.beats}
              durationInFrames={scene.durationInFrames}
            />
          ) : (
            <DemoShot
              kicker={scene.kicker}
              beats={scene.beats}
              clip={scene.clip ?? "home-ornekler.mp4"}
              startFromSec={scene.startFromSec ?? 0}
              durationInFrames={scene.durationInFrames}
            />
          )}
        </Sequence>
      ))}

      <Sequence from={endFrom} durationInFrames={endFrames}>
        <div
          style={{
            position: "absolute",
            left: SAFE.left,
            top: SAFE.top,
            width: SAFE.width,
            height: FOOTER_TOP - SAFE.top - 14,
            display: "flex",
            flexDirection: "column",
          }}
        >
          <EndCard />
        </div>
      </Sequence>

      <UgcChrome />
    </AbsoluteFill>
  );
};
