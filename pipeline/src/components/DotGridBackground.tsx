import React from 'react';
import { AbsoluteFill, useCurrentFrame } from 'remotion';
import { COLORS } from '../theme';

export const DotGridBackground: React.FC = () => {
  const frame = useCurrentFrame();
  const driftX = (frame * 0.35) % 48;
  const driftY = (frame * 0.25) % 48;

  return (
    <AbsoluteFill
      style={{
        backgroundColor: COLORS.bg,
        overflow: 'hidden',
      }}
    >
      {/* Subtle radial glow pockets */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background:
            'radial-gradient(circle at 22% 18%, rgba(34, 211, 238, 0.14) 0%, transparent 42%), radial-gradient(circle at 78% 72%, rgba(16, 185, 129, 0.10) 0%, transparent 44%), radial-gradient(circle at 82% 24%, rgba(244, 63, 94, 0.08) 0%, transparent 36%)',
        }}
      />

      {/* Animated dot grid */}
      <div
        style={{
          position: 'absolute',
          inset: -60,
          backgroundImage: 'radial-gradient(rgba(148, 163, 184, 0.22) 1.5px, transparent 1.5px)',
          backgroundSize: '48px 48px',
          backgroundPosition: `${driftX}px ${driftY}px`,
        }}
      />

      {/* Edge vignette for focus inside center 60% */}
      <div
        style={{
          position: 'absolute',
          inset: 0,
          background:
            'radial-gradient(ellipse at center, transparent 48%, rgba(5, 8, 15, 0.72) 100%)',
        }}
      />
    </AbsoluteFill>
  );
};
