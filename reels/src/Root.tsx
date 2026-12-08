import React from "react";
import { Composition } from "remotion";
import { ReelTemplate } from "./components/ReelTemplate";
import { REELS, totalFramesOf } from "./data/reelsData";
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
    </>
  );
};
