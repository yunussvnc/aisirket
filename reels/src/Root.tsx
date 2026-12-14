import React from "react";
import { Composition } from "remotion";
import { ReelTemplate } from "./components/ReelTemplate";
import { UgcTemplate } from "./components/UgcTemplate";
import { REELS, totalFramesOf } from "./data/reelsData";
import { UGC_REELS, ugcTotalFramesOf } from "./data/ugcData";
import { VIDEO_FPS, VIDEO_HEIGHT, VIDEO_WIDTH } from "./theme";

export const RemotionRoot: React.FC = () => {
  return (
    <>
      {REELS.map((spec) => (
        <Composition
          key={spec.id}
          id={spec.id}
          component={ReelTemplate}
          defaultProps={{ spec }}
          durationInFrames={totalFramesOf(spec)}
          fps={VIDEO_FPS}
          width={VIDEO_WIDTH}
          height={VIDEO_HEIGHT}
        />
      ))}
      {UGC_REELS.map((spec) => (
        <Composition
          key={spec.id}
          id={spec.id}
          component={UgcTemplate}
          defaultProps={{ spec }}
          durationInFrames={ugcTotalFramesOf(spec)}
          fps={VIDEO_FPS}
          width={VIDEO_WIDTH}
          height={VIDEO_HEIGHT}
        />
      ))}
    </>
  );
};
