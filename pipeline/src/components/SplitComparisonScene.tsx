import React from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS, SAFE_ZONE } from '../theme';
import type { SceneComponentProps } from './SceneRouter';

export const SplitComparisonScene: React.FC<SceneComponentProps> = ({ reel, scene }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const topIn = spring({ frame, fps, config: { damping: 15, stiffness: 220 } });
  const bottomIn = spring({
    frame: Math.max(0, frame - 10),
    fps,
    config: { damping: 15, stiffness: 220 },
  });

  const parts = scene.on_screen_text.split(/\bvs\b|\|/i).map((s) => s.trim()).filter(Boolean);
  const badTitle = parts[0] || 'BEFORE / FRAGILE';
  const goodTitle = parts[1] || 'AFTER / PRODUCTION';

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
        alignItems: 'stretch',
        justifyContent: 'center',
        gap: 28,
      }}
    >
      {/* Top card: Failure / Old approach */}
      <div
        style={{
          padding: '36px 32px',
          borderRadius: 24,
          backgroundColor: 'rgba(244, 63, 94, 0.12)',
          border: `2px solid ${COLORS.coral}`,
          boxShadow: '0 20px 50px rgba(244, 63, 94, 0.18)',
          transform: `translateY(${(1 - topIn) * -32}px)`,
          opacity: topIn,
          display: 'flex',
          alignItems: 'flex-start',
          gap: 24,
        }}
      >
        <svg width="56" height="56" viewBox="0 0 56 56" style={{ flexShrink: 0 }}>
          <circle cx="28" cy="28" r="25" fill={COLORS.coralDim} stroke={COLORS.coral} strokeWidth="3" />
          <path d="M19 19 L37 37 M37 19 L19 37" stroke={COLORS.coral} strokeWidth="4.5" strokeLinecap="round" />
        </svg>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div style={{ fontFamily: FONTS.mono, fontSize: 20, fontWeight: 700, color: COLORS.coral }}>
            AVOID / FAILURE MODE
          </div>
          <div style={{ fontSize: 36, fontWeight: 800, color: COLORS.textPrimary, lineHeight: 1.2 }}>
            {badTitle}
          </div>
          <div style={{ fontSize: 24, color: COLORS.textSecondary, lineHeight: 1.35 }}>
            {reel.points[0] || reel.subtitle}
          </div>
        </div>
      </div>

      {/* VS divider */}
      <div
        style={{
          alignSelf: 'center',
          padding: '8px 24px',
          borderRadius: 999,
          backgroundColor: COLORS.surfaceElevated,
          border: `1.5px solid ${COLORS.borderBright}`,
          fontFamily: FONTS.mono,
          fontWeight: 800,
          fontSize: 22,
          color: COLORS.amber,
        }}
      >
        VS
      </div>

      {/* Bottom card: Production Fix */}
      <div
        style={{
          padding: '36px 32px',
          borderRadius: 24,
          backgroundColor: 'rgba(16, 185, 129, 0.12)',
          border: `2px solid ${COLORS.emerald}`,
          boxShadow: '0 20px 50px rgba(16, 185, 129, 0.18)',
          transform: `translateY(${(1 - bottomIn) * 32}px)`,
          opacity: bottomIn,
          display: 'flex',
          alignItems: 'flex-start',
          gap: 24,
        }}
      >
        <svg width="56" height="56" viewBox="0 0 56 56" style={{ flexShrink: 0 }}>
          <circle cx="28" cy="28" r="25" fill={COLORS.emeraldDim} stroke={COLORS.emerald} strokeWidth="3" />
          <path
            d="M17 29 L25 37 L40 20"
            fill="none"
            stroke={COLORS.emerald}
            strokeWidth="4.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
          <div style={{ fontFamily: FONTS.mono, fontSize: 20, fontWeight: 700, color: COLORS.emerald }}>
            USE / PRODUCTION GRADE
          </div>
          <div style={{ fontSize: 36, fontWeight: 800, color: COLORS.textPrimary, lineHeight: 1.2 }}>
            {goodTitle}
          </div>
          <div style={{ fontSize: 24, color: COLORS.textSecondary, lineHeight: 1.35 }}>
            {reel.points[1] || reel.points[2] || reel.command}
          </div>
        </div>
      </div>
    </div>
  );
};
