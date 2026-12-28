import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS, SAFE_ZONE } from '../theme';
import type { SceneComponentProps } from './SceneRouter';

export const CtaLoopScene: React.FC<SceneComponentProps> = ({ reel, scene }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();

  const enter = spring({ frame, fps, config: { damping: 14, stiffness: 220 } });
  // Final 18 frames accelerate subtly toward frame 0's zoom scale for a tight loop cut
  const loopOut = interpolate(frame, [Math.max(0, durationInFrames - 18), durationInFrames], [1, 1.09], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  return (
    <div
      style={{
        position: 'absolute',
        top: SAFE_ZONE.topPx,
        bottom: SAFE_ZONE.bottomPx + 150,
        left: SAFE_ZONE.leftPx,
        right: SAFE_ZONE.rightPx,
        display: 'flex',
        flexDirection: 'column',
        alignItems: 'center',
        justifyContent: 'center',
        textAlign: 'center',
        gap: 28,
        transform: `scale(${(0.92 + 0.08 * enter) * loopOut})`,
      }}
    >
      <div
        style={{
          padding: '22px 44px',
          borderRadius: 28,
          backgroundColor: 'rgba(17, 24, 39, 0.92)',
          border: `2.5px solid ${COLORS.cyan}`,
          boxShadow: '0 24px 64px rgba(34, 211, 238, 0.25)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 18,
          maxWidth: 820,
        }}
      >
        <div
          style={{
            fontFamily: FONTS.mono,
            fontSize: 44,
            fontWeight: 900,
            color: COLORS.cyan,
            letterSpacing: '0.04em',
          }}
        >
          @deploy.sys
        </div>

        <div
          style={{
            fontSize: 52,
            fontWeight: 900,
            lineHeight: 1.08,
            color: COLORS.textPrimary,
            textTransform: 'uppercase',
            letterSpacing: '-0.02em',
          }}
        >
          {scene.on_screen_text || 'SAVE & FOLLOW'}
        </div>

        <div
          style={{
            display: 'flex',
            gap: 16,
            flexWrap: 'wrap',
            justifyContent: 'center',
            marginTop: 8,
          }}
        >
          <span
            style={{
              padding: '12px 26px',
              borderRadius: 999,
              backgroundColor: COLORS.emeraldDim,
              border: `2px solid ${COLORS.emerald}`,
              color: COLORS.emerald,
              fontFamily: FONTS.mono,
              fontWeight: 800,
              fontSize: 22,
            }}
          >
            BOOKMARK
          </span>
          <span
            style={{
              padding: '12px 26px',
              borderRadius: 999,
              backgroundColor: COLORS.cyanDim,
              border: `2px solid ${COLORS.cyan}`,
              color: COLORS.cyan,
              fontFamily: FONTS.mono,
              fontWeight: 800,
              fontSize: 22,
            }}
          >
            COMMENT BELOW
          </span>
        </div>

        <div
          style={{
            fontSize: 22,
            color: COLORS.textSecondary,
            fontFamily: FONTS.mono,
            marginTop: 8,
          }}
        >
          {reel.command.slice(0, 56)}
        </div>
      </div>
    </div>
  );
};
