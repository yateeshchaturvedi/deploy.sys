import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS, SAFE_ZONE } from '../theme';
import type { SceneComponentProps } from './SceneRouter';

interface DiffLine {
  kind: 'remove' | 'add' | 'ctx';
  text: string;
}

function deriveDiffLines(command: string, points: string[]): DiffLine[] {
  const cleanCmd = (command || '').split('#')[0].trim();
  const arrowParts = cleanCmd.split(/->|→/).map((s) => s.trim()).filter(Boolean);
  if (arrowParts.length >= 2) {
    return [
      { kind: 'ctx', text: '# production config diff' },
      { kind: 'remove', text: `- ${arrowParts[0]}` },
      { kind: 'add', text: `+ ${arrowParts[arrowParts.length - 1]}` },
      { kind: 'ctx', text: `# verify: ${points[2] || points[0] || 'healthy'}` },
    ];
  }
  return [
    { kind: 'ctx', text: '# before (fragile default)' },
    { kind: 'remove', text: `- # unguarded: ${points[0] || 'legacy setting'}` },
    { kind: 'add', text: `+ ${cleanCmd || 'hardened: true'}` },
    { kind: 'add', text: `+ # ${points[1] || 'verified in prod'}` },
  ];
}

export const CodeDiffScene: React.FC<SceneComponentProps> = ({ reel, scene }) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16, stiffness: 210 } });
  const lines = deriveDiffLines(reel.command, reel.points);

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
        gap: 26,
      }}
    >
      <div
        style={{
          fontSize: 42,
          fontWeight: 900,
          textAlign: 'center',
          color: COLORS.textPrimary,
          textTransform: 'uppercase',
          letterSpacing: '-0.02em',
          opacity: enter,
        }}
      >
        {scene.on_screen_text}
      </div>

      <div
        style={{
          width: '100%',
          maxWidth: 860,
          borderRadius: 22,
          overflow: 'hidden',
          backgroundColor: '#0D1117',
          border: `1.5px solid ${COLORS.borderBright}`,
          boxShadow: '0 24px 60px rgba(0, 0, 0, 0.58)',
          transform: `scale(${0.94 + 0.06 * enter})`,
        }}
      >
        <div
          style={{
            padding: '14px 24px',
            backgroundColor: '#161B22',
            borderBottom: `1px solid ${COLORS.border}`,
            display: 'flex',
            justifyContent: 'space-between',
            fontFamily: FONTS.mono,
            fontSize: 20,
            color: COLORS.textMuted,
          }}
        >
          <span>patch.diff</span>
          <span style={{ color: COLORS.emerald }}>+FIX APPLIED</span>
        </div>

        <div style={{ padding: '24px 0', display: 'flex', flexDirection: 'column', gap: 6 }}>
          {lines.map((line, i) => {
            const reveal = interpolate(
              frame,
              [i * Math.floor(durationInFrames / 6), i * Math.floor(durationInFrames / 6) + 14],
              [0, 1],
              { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' },
            );
            const bg =
              line.kind === 'remove'
                ? 'rgba(244, 63, 94, 0.16)'
                : line.kind === 'add'
                  ? 'rgba(16, 185, 129, 0.16)'
                  : 'transparent';
            const fg =
              line.kind === 'remove'
                ? '#FDA4AF'
                : line.kind === 'add'
                  ? '#6EE7B7'
                  : COLORS.textMuted;
            const borderLeft =
              line.kind === 'remove'
                ? COLORS.coral
                : line.kind === 'add'
                  ? COLORS.emerald
                  : 'transparent';

            return (
              <div
                key={i}
                style={{
                  opacity: reveal,
                  transform: `translateX(${(1 - reveal) * -20}px)`,
                  padding: '18px 26px',
                  backgroundColor: bg,
                  borderLeft: `5px solid ${borderLeft}`,
                  fontFamily: FONTS.mono,
                  fontSize: 25,
                  lineHeight: 1.45,
                  color: fg,
                  wordBreak: 'break-word',
                }}
              >
                {line.text}
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
};
