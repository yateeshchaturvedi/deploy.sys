import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS, SAFE_ZONE } from '../theme';
import type { SceneComponentProps } from './SceneRouter';

export const KineticHookScene: React.FC<SceneComponentProps> = ({ reel, scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();

  const punch = spring({
    frame,
    fps,
    config: { damping: 12, stiffness: 240, mass: 0.7 },
  });
  const subFade = interpolate(frame, [8, 22], [0, 1], { extrapolateRight: 'clamp' });
  const scale = interpolate(punch, [0, 1], [1.28, 1]);
  const badgeColor =
    reel.format_archetype === 'outage_story' || reel.format_archetype === 'interview_quiz'
      ? COLORS.coral
      : COLORS.cyan;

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
      }}
    >
      {/* Alert / hook chip */}
      <div
        style={{
          padding: '10px 24px',
          borderRadius: 999,
          backgroundColor: badgeColor === COLORS.coral ? COLORS.coralDim : COLORS.cyanDim,
          border: `2px solid ${badgeColor}`,
          color: badgeColor,
          fontFamily: FONTS.mono,
          fontSize: 24,
          fontWeight: 800,
          letterSpacing: '0.1em',
          textTransform: 'uppercase',
          transform: `scale(${punch})`,
        }}
      >
        {scene.on_screen_text || reel.hook_0_3s?.on_screen || 'PRODUCTION ALERT'}
      </div>

      {/* Main kinetic headline with spring zoom */}
      <div
        style={{
          transform: `scale(${scale})`,
          opacity: interpolate(frame, [0, 5], [0, 1], { extrapolateRight: 'clamp' }),
          display: 'flex',
          flexDirection: 'column',
          gap: 12,
        }}
      >
        <div
          style={{
            fontSize: 82,
            fontWeight: 900,
            lineHeight: 1.0,
            letterSpacing: '-0.03em',
            color: COLORS.textPrimary,
            textTransform: 'uppercase',
          }}
        >
          {reel.headline_top}
        </div>
        <div
          style={{
            fontSize: 84,
            fontWeight: 900,
            lineHeight: 1.0,
            letterSpacing: '-0.03em',
            textTransform: 'uppercase',
            color: COLORS.bg,
            background: `linear-gradient(135deg, ${COLORS.cyan}, ${COLORS.emerald})`,
            padding: '10px 26px',
            borderRadius: 18,
            boxShadow: `0 18px 48px rgba(34, 211, 238, 0.35)`,
            display: 'inline-block',
            alignSelf: 'center',
          }}
        >
          {reel.headline_accent}
        </div>
      </div>

      {/* High-curiosity subtitle */}
      <div
        style={{
          maxWidth: 820,
          fontSize: 32,
          fontWeight: 500,
          lineHeight: 1.35,
          color: COLORS.textSecondary,
          opacity: subFade,
          transform: `translateY(${(1 - subFade) * 16}px)`,
        }}
      >
        {reel.subtitle}
      </div>
    </div>
  );
};
