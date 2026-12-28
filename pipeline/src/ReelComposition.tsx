import React from 'react';
import {
  AbsoluteFill,
  Audio,
  Sequence,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import { DotGridBackground } from './components/DotGridBackground';
import { SceneRouter } from './components/SceneRouter';
import { WordCaptions } from './components/WordCaptions';
import { COLORS, FONTS, SAFE_ZONE } from './theme';
import type { ReelCompositionProps } from './types';

export const ReelComposition: React.FC<ReelCompositionProps> = ({
  reel,
  words,
  scaledScenes,
  durationInSeconds,
  audioFileName,
  vhsVideoFileName,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const activeScenes = scaledScenes && scaledScenes.length > 0 ? scaledScenes : reel.scenes;
  const progress = Math.min(1, Math.max(0, frame / Math.max(1, durationInFrames - 1)));
  const totalSec = durationInSeconds || reel.target_duration_sec || 35;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.bg,
        fontFamily: FONTS.sans,
        color: COLORS.textPrimary,
        overflow: 'hidden',
      }}
    >
      <DotGridBackground />

      {audioFileName ? <Audio src={staticFile(audioFileName)} /> : null}

      {/* Top safe-zone persistent brand badge + pillar pill */}
      <div
        style={{
          position: 'absolute',
          top: 128,
          left: SAFE_ZONE.leftPx,
          right: SAFE_ZONE.rightPx,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          zIndex: 20,
        }}
      >
        <div
          style={{
            display: 'inline-flex',
            alignItems: 'center',
            gap: 12,
            padding: '10px 22px',
            borderRadius: 999,
            backgroundColor: COLORS.cyanDim,
            border: `1.5px solid ${COLORS.cyan}`,
            fontFamily: FONTS.mono,
            fontWeight: 700,
            fontSize: 22,
            letterSpacing: '0.06em',
            color: COLORS.cyan,
          }}
        >
          <span
            style={{
              width: 10,
              height: 10,
              borderRadius: '50%',
              backgroundColor: COLORS.emerald,
              boxShadow: `0 0 10px ${COLORS.emerald}`,
            }}
          />
          @deploy.sys
        </div>

        <div
          style={{
            padding: '10px 18px',
            borderRadius: 999,
            backgroundColor: 'rgba(17, 24, 39, 0.85)',
            border: `1.5px solid ${COLORS.borderBright}`,
            fontFamily: FONTS.mono,
            fontWeight: 600,
            fontSize: 18,
            letterSpacing: '0.08em',
            color: COLORS.textSecondary,
          }}
        >
          {reel.pillar}
        </div>
      </div>

      {/* Slim top retention progress bar */}
      <div
        style={{
          position: 'absolute',
          top: 96,
          left: SAFE_ZONE.leftPx,
          right: SAFE_ZONE.rightPx,
          height: 5,
          borderRadius: 999,
          backgroundColor: 'rgba(51, 65, 85, 0.5)',
          overflow: 'hidden',
          zIndex: 20,
        }}
      >
        <div
          style={{
            width: `${progress * 100}%`,
            height: '100%',
            background: `linear-gradient(90deg, ${COLORS.cyan}, ${COLORS.emerald})`,
          }}
        />
      </div>

      {/* Main modular scenes mapped to visual_type */}
      {(() => {
        let terminalOrdinal = 0;
        return activeScenes.map((scene, idx) => {
          const fromFrame = Math.max(0, Math.round(scene.start_sec * fps));
          const endFrame =
            idx === activeScenes.length - 1
              ? durationInFrames
              : Math.round(scene.end_sec * fps);
          const sceneDuration = Math.max(1, endFrame - fromFrame);
          const currentTerminalOrdinal =
            scene.visual_type === 'terminal_demo' ? terminalOrdinal++ : 0;
          return (
            <Sequence
              key={`${scene.visual_type}-${idx}`}
              from={fromFrame}
              durationInFrames={sceneDuration}
            >
              <SceneRouter
                reel={reel}
                scene={scene}
                sceneIndex={idx}
                totalScenes={activeScenes.length}
                terminalOrdinal={currentTerminalOrdinal}
                vhsVideoFileName={vhsVideoFileName}
              />
            </Sequence>
          );
        });
      })()}

      {/* Synchronized word-by-word captions strictly inside Instagram 9:16 safe zone */}
      <WordCaptions words={words} totalDurationSec={totalSec} />
    </AbsoluteFill>
  );
};
