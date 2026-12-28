import React, { useMemo } from 'react';
import { spring, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS, SAFE_ZONE } from '../theme';
import type { WordTimestamp } from '../types';

interface WordCaptionsProps {
  words: WordTimestamp[];
  totalDurationSec: number;
}

const CHUNK_SIZE = 4;

interface CaptionChunk {
  words: WordTimestamp[];
  start_sec: number;
  end_sec: number;
}

function buildChunks(words: WordTimestamp[]): CaptionChunk[] {
  const chunks: CaptionChunk[] = [];
  for (let i = 0; i < words.length; i += CHUNK_SIZE) {
    const slice = words.slice(i, i + CHUNK_SIZE);
    if (!slice.length) continue;
    chunks.push({
      words: slice,
      start_sec: slice[0].start_sec,
      end_sec: slice[slice.length - 1].end_sec,
    });
  }
  return chunks;
}

export const WordCaptions: React.FC<WordCaptionsProps> = ({ words }) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const currentSec = frame / fps;

  const chunks = useMemo(() => buildChunks(words || []), [words]);
  if (!chunks.length) return null;

  // Keep chunk visible slightly past its last word until the next chunk starts
  const activeChunk = chunks.find((c, idx) => {
    const nextStart = idx < chunks.length - 1 ? chunks[idx + 1].start_sec : c.end_sec + 0.5;
    return currentSec >= c.start_sec - 0.08 && currentSec < nextStart;
  });

  if (!activeChunk) return null;

  const pop = spring({
    frame: Math.max(0, Math.round((currentSec - activeChunk.start_sec) * fps)),
    fps,
    config: { damping: 16, stiffness: 260, mass: 0.7 },
  });

  return (
    <div
      style={{
        position: 'absolute',
        // Strictly inside Instagram 9:16 safe zone: y=15%..72%, right=120px padding
        top: SAFE_ZONE.topPx,
        bottom: SAFE_ZONE.bottomPx,
        left: SAFE_ZONE.leftPx,
        right: SAFE_ZONE.rightPx,
        display: 'flex',
        flexDirection: 'column',
        justifyContent: 'flex-end',
        alignItems: 'center',
        pointerEvents: 'none',
        zIndex: 30,
      }}
    >
      <div
        style={{
          display: 'flex',
          flexWrap: 'wrap',
          justifyContent: 'center',
          alignItems: 'center',
          gap: '10px 14px',
          padding: '16px 26px',
          borderRadius: 20,
          backgroundColor: 'rgba(11, 15, 25, 0.86)',
          border: `1.5px solid rgba(51, 65, 85, 0.75)`,
          boxShadow: '0 14px 40px rgba(0, 0, 0, 0.55)',
          transform: `translateY(${(1 - pop) * 14}px) scale(${0.96 + 0.04 * pop})`,
          maxWidth: '100%',
        }}
      >
        {activeChunk.words.map((w, idx) => {
          const isActive = currentSec >= w.start_sec - 0.04 && currentSec <= w.end_sec + 0.08;
          const isPast = currentSec > w.end_sec + 0.08;
          return (
            <span
              key={`${w.word}-${w.start_ms}-${idx}`}
              style={{
                fontFamily: FONTS.sans,
                fontWeight: 900,
                fontSize: 44,
                lineHeight: 1.15,
                letterSpacing: '-0.02em',
                textTransform: 'uppercase',
                color: isActive ? COLORS.cyan : isPast ? COLORS.textPrimary : COLORS.textSecondary,
                backgroundColor: isActive ? 'rgba(34, 211, 238, 0.16)' : 'transparent',
                padding: isActive ? '2px 10px' : '2px 4px',
                borderRadius: 10,
                textShadow: isActive
                  ? '0 0 18px rgba(34, 211, 238, 0.55)'
                  : '0 2px 8px rgba(0, 0, 0, 0.75)',
                transform: isActive ? 'scale(1.06)' : 'scale(1)',
                display: 'inline-block',
              }}
            >
              {w.word}
            </span>
          );
        })}
      </div>
    </div>
  );
};
