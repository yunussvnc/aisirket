import React from "react";
import {
  Audio,
  Easing,
  Sequence,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import { ensureFontsLoaded } from "../theme";
import { Caption } from "./Caption";
import { EndCard } from "./EndCard";
import { PhoneFrame } from "./PhoneFrame";
import { SafeArea } from "./SafeArea";

export interface DemoSceneSpec {
  /** Duration in seconds */
  durationSec: number;
  /** Short Turkish headline (supports *accent* markers, max 2 lines at 64px) */
  caption: string;
  /** Optional small category pill */
  kicker?: string;
  /** Captured clip filename in reels/public/captures/ */
  clip: string;
  /** Optional start offset in seconds inside the clip */
  startFromSec?: number;
}

export interface ReelSpec {
  id: string;
  slug: string;
  kicker: string;
  hook: string;
  hookDurationSec: number;
  scenes: DemoSceneSpec[];
  endDurationSec: number;
  /** Frame index (at 30fps) best suited for the 1080x1920 cover image */
  coverFrame: number;
}

const SceneFadeWrapper: React.FC<{
  durationInFrames: number;
  children: React.ReactNode;
}> = ({ durationInFrames, children }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const fadeOut = Math.round(0.3 * fps);
  const outStart = Math.max(0, durationInFrames - fadeOut);

  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        gap: 18,
        minHeight: 0,
        opacity: interpolate(frame, [outStart, durationInFrames], [1, 0], {
          extrapolateLeft: "clamp",
          extrapolateRight: "clamp",
          easing: Easing.bezier(0.4, 0, 0.2, 1),
        }),
      }}
    >
      {children}
    </div>
  );
};

export const ReelTemplate: React.FC<{ spec: ReelSpec }> = ({ spec }) => {
  ensureFontsLoaded();
  const { fps } = useVideoConfig();

  const hookFrames = Math.round(spec.hookDurationSec * fps);
  const endFrames = Math.round(spec.endDurationSec * fps);
  const openingClip = spec.scenes[0]?.clip ?? "home-ornekler.mp4";

  let cursor = hookFrames;
  const scheduledScenes = spec.scenes.map((scene) => {
    const from = cursor;
    const durationInFrames = Math.round(scene.durationSec * fps);
    cursor += durationInFrames;
    return { ...scene, from, durationInFrames };
  });
  const endFrom = cursor;

  return (
    <SafeArea>
      {/* Synced Turkish neural voiceover track (reels/public/audio/<slug>.mp3) */}
      <Audio src={staticFile(`audio/${spec.slug}.mp3`)} />

      {/* Scene 0: Opening hook + live phone visible from frame 0 (also used as cover) */}
      <Sequence durationInFrames={hookFrames}>
        <SceneFadeWrapper durationInFrames={hookFrames}>
          <div style={{ flexShrink: 0, maxHeight: 256 }}>
            <Caption kicker={spec.kicker} text={spec.hook} size="hero" immediate />
          </div>
          <PhoneFrame clip={openingClip} startFromSec={0} height={884} immediate />
        </SceneFadeWrapper>
      </Sequence>

      {/* Demo walkthrough scenes inside large 640px editorial phone frame */}
      {scheduledScenes.map((scene, idx) => (
        <Sequence
          key={`${spec.id}-scene-${idx}`}
          from={scene.from}
          durationInFrames={scene.durationInFrames}
        >
          <SceneFadeWrapper durationInFrames={scene.durationInFrames}>
            <div style={{ flexShrink: 0, minHeight: 196, maxHeight: 210, display: "flex", alignItems: "flex-end" }}>
              <Caption kicker={scene.kicker} text={scene.caption} size="scene" />
            </div>
            <PhoneFrame clip={scene.clip} startFromSec={scene.startFromSec ?? 0} height={930} />
          </SceneFadeWrapper>
        </Sequence>
      ))}

      {/* Closing card */}
      <Sequence from={endFrom} durationInFrames={endFrames}>
        <EndCard />
      </Sequence>
    </SafeArea>
  );
};
