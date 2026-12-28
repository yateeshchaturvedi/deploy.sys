import React from 'react';
import { interpolate, spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS, SAFE_ZONE } from '../theme';
import type { SceneComponentProps } from './SceneRouter';

function extractNodes(command: string, fallbackLabel: string): string[] {
  const cleaned = (command || '').split('#')[0].trim();
  const arrowParts = cleaned
    .split(/->|→|\|/)
    .map((s) => s.trim())
    .filter(Boolean);
  if (arrowParts.length >= 2) {
    return arrowParts.slice(0, 3).map((s) => (s.length > 26 ? `${s.slice(0, 25)}…` : s));
  }
  return ['CLIENT', fallbackLabel.slice(0, 24).toUpperCase(), 'BACKEND'];
}

export const DiagramAnimationScene: React.FC<SceneComponentProps> = ({
  reel,
  scene,
  sceneIndex,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const progress = Math.min(1, frame / Math.max(1, durationInFrames - 1));
  const enter = spring({ frame, fps, config: { damping: 15, stiffness: 200 } });

  const isErrorScene =
    scene.sfx === 'error_buzz' ||
    scene.sfx === 'glitch_hit' ||
    /\b(502|503|504|5xx|403|drop|fail|crash|panic|full|exhaust|loop|dead|blind|lockout|stall)\b/i.test(
      `${scene.on_screen_text} ${scene.visual_direction}`,
    );

  const isSuccessScene = scene.sfx === 'success_chime' || !isErrorScene;
  const accent = isErrorScene ? COLORS.coral : isSuccessScene ? COLORS.emerald : COLORS.cyan;
  const badgeText = isErrorScene ? '502 BAD GATEWAY / DROP' : '200 OK / HEALTHY';
  const nodes = extractNodes(reel.command, scene.on_screen_text || reel.pillar);

  // Moving packet dots traveling down two vertical SVG links
  const packet1Y = interpolate((progress * 1.4) % 1, [0, 1], [132, 232]);
  const packet2Y = interpolate(((progress * 1.4) + 0.5) % 1, [0, 1], [336, 436]);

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
        gap: 24,
      }}
    >
      {/* Scene header */}
      <div
        style={{
          fontSize: 42,
          fontWeight: 900,
          textAlign: 'center',
          letterSpacing: '-0.02em',
          color: COLORS.textPrimary,
          textTransform: 'uppercase',
          opacity: enter,
          transform: `translateY(${(1 - enter) * 18}px)`,
        }}
      >
        {scene.on_screen_text}
      </div>

      {/* Animated SVG packet flow diagram */}
      <div
        style={{
          width: '100%',
          maxWidth: 840,
          padding: '28px 24px',
          borderRadius: 24,
          backgroundColor: 'rgba(17, 24, 39, 0.9)',
          border: `1.5px solid ${COLORS.borderBright}`,
          boxShadow: '0 24px 60px rgba(0, 0, 0, 0.5)',
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          gap: 16,
          transform: `scale(${0.94 + 0.06 * enter})`,
        }}
      >
        <div
          style={{
            alignSelf: 'flex-end',
            padding: '8px 18px',
            borderRadius: 999,
            backgroundColor: isErrorScene ? COLORS.coralDim : COLORS.emeraldDim,
            border: `1.5px solid ${accent}`,
            color: accent,
            fontFamily: FONTS.mono,
            fontWeight: 700,
            fontSize: 20,
          }}
        >
          {badgeText}
        </div>

        <svg width="720" height="540" viewBox="0 0 720 540" style={{ overflow: 'visible' }}>
          <defs>
            <marker
              id={`arrow-${sceneIndex}`}
              markerWidth="10"
              markerHeight="10"
              refX="8"
              refY="5"
              orient="auto"
            >
              <path d="M0,0 L10,5 L0,10 Z" fill={accent} />
            </marker>
            <filter id={`glow-${sceneIndex}`} x="-50%" y="-50%" width="200%" height="200%">
              <feGaussianBlur stdDeviation="5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* Connecting animated arrows */}
          <line
            x1="360"
            y1="118"
            x2="360"
            y2="232"
            stroke={COLORS.borderBright}
            strokeWidth="4"
            strokeDasharray="10 8"
            markerEnd={`url(#arrow-${sceneIndex})`}
          />
          <line
            x1="360"
            y1="322"
            x2="360"
            y2="436"
            stroke={accent}
            strokeWidth="4"
            strokeDasharray={isErrorScene ? '8 10' : 'none'}
            markerEnd={`url(#arrow-${sceneIndex})`}
          />

          {/* Glowing traveling packet dots */}
          <circle
            cx="360"
            cy={packet1Y}
            r="11"
            fill={COLORS.cyan}
            filter={`url(#glow-${sceneIndex})`}
          />
          <circle
            cx="360"
            cy={isErrorScene && progress > 0.55 ? 360 : packet2Y}
            r="11"
            fill={accent}
            filter={`url(#glow-${sceneIndex})`}
          />

          {/* Architecture Node Boxes */}
          {[
            { y: 26, label: nodes[0] || 'CLIENT', border: COLORS.cyan, tag: 'SOURCE' },
            { y: 230, label: nodes[1] || 'KERNEL / PROXY', border: accent, tag: isErrorScene ? 'BOTTLENECK' : 'ACTIVE' },
            { y: 434, label: nodes[2] || 'BACKEND', border: isErrorScene ? COLORS.amber : COLORS.emerald, tag: isErrorScene ? 'STARVED' : 'TARGET' },
          ].map((box, i) => (
            <g key={i}>
              <rect
                x="110"
                y={box.y}
                width="500"
                height="90"
                rx="18"
                fill="#0F172A"
                stroke={box.border}
                strokeWidth="2.5"
              />
              <text
                x="140"
                y={box.y + 34}
                fill={box.border}
                fontSize="16"
                fontFamily={FONTS.mono}
                fontWeight="700"
                letterSpacing="2"
              >
                {box.tag}
              </text>
              <text
                x="140"
                y={box.y + 68}
                fill={COLORS.textPrimary}
                fontSize="28"
                fontFamily={FONTS.mono}
                fontWeight="700"
              >
                {box.label}
              </text>
            </g>
          ))}
        </svg>

        {/* Visual director beat summary strip */}
        <div
          style={{
            width: '100%',
            padding: '12px 18px',
            borderRadius: 12,
            backgroundColor: 'rgba(11, 15, 25, 0.72)',
            fontFamily: FONTS.mono,
            fontSize: 20,
            color: COLORS.textSecondary,
            textAlign: 'center',
          }}
        >
          {reel.points[sceneIndex % Math.max(1, reel.points.length)] || reel.subtitle}
        </div>
      </div>
    </div>
  );
};
