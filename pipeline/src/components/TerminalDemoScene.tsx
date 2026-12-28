import React from 'react';
import { OffthreadVideo, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig } from 'remotion';
import { COLORS, FONTS, SAFE_ZONE } from '../theme';
import type { SceneComponentProps } from './SceneRouter';

function highlightToken(line: string): React.ReactNode {
  const parts = line.split(/(\s+)/);
  return parts.map((part, idx) => {
    if (part.startsWith('--') || part.startsWith('-')) {
      return (
        <span key={idx} style={{ color: COLORS.amber }}>
          {part}
        </span>
      );
    }
    if (
      /^(kubectl|docker|terraform|tofu|aws|ss|tcpdump|journalctl|openssl|trivy|cosign|nft|dig|helm|git|gitleaks|etcdctl|etcdutl|strace|iostat|pidstat|ionice|numactl|perf|taskset|bpftrace|nvidia-smi|pvresize|lvextend|xfs_growfs|curl|jq|psql|systemctl|systemd-cgtop)$/.test(
        part,
      )
    ) {
      return (
        <span key={idx} style={{ color: COLORS.cyan, fontWeight: 700 }}>
          {part}
        </span>
      );
    }
    return <span key={idx}>{part}</span>;
  });
}

export const TerminalDemoScene: React.FC<SceneComponentProps> = ({
  reel,
  scene,
  terminalOrdinal = 0,
  vhsVideoFileName,
}) => {
  const frame = useCurrentFrame();
  const { fps, durationInFrames } = useVideoConfig();
  const enter = spring({ frame, fps, config: { damping: 16, stiffness: 220 } });

  const commands =
    reel.terminal_vhs_commands && reel.terminal_vhs_commands.length > 0
      ? reel.terminal_vhs_commands
      : [{ cmd: reel.command.split('#')[0].trim(), output: reel.points[0] || 'OK' }];

  // Play terminal_vhs_commands strictly in order across sequential terminal_demo scenes
  const entry = commands[terminalOrdinal % commands.length];
  const typingEndFrame = Math.max(12, Math.floor(durationInFrames * 0.55));
  const typedCount = Math.floor(
    interpolate(frame, [4, typingEndFrame], [0, entry.cmd.length], {
      extrapolateLeft: 'clamp',
      extrapolateRight: 'clamp',
    }),
  );
  const typedCmd = entry.cmd.slice(0, typedCount);
  const showCursor = Math.floor(frame / 18) % 2 === 0 || typedCount < entry.cmd.length;
  const outputLines = entry.output.split('\n').filter((l) => l.trim().length > 0);
  const outputProgress = interpolate(
    frame,
    [typingEndFrame + 2, durationInFrames - 10],
    [0, outputLines.length],
    { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' },
  );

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
      <div
        style={{
          fontSize: 40,
          fontWeight: 900,
          color: COLORS.textPrimary,
          textTransform: 'uppercase',
          letterSpacing: '-0.02em',
          textAlign: 'center',
          opacity: enter,
        }}
      >
        {scene.on_screen_text}
      </div>

      {/* macOS-style dark terminal window */}
      <div
        style={{
          width: '100%',
          maxWidth: 860,
          borderRadius: 22,
          overflow: 'hidden',
          backgroundColor: '#0D1117',
          border: `1.5px solid ${COLORS.borderBright}`,
          boxShadow: '0 28px 64px rgba(0, 0, 0, 0.65)',
          transform: `translateY(${(1 - enter) * 24}px) scale(${0.95 + 0.05 * enter})`,
        }}
      >
        {/* Title bar */}
        <div
          style={{
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            padding: '16px 22px',
            backgroundColor: '#161B22',
            borderBottom: `1px solid ${COLORS.border}`,
          }}
        >
          <span style={{ width: 14, height: 14, borderRadius: '50%', backgroundColor: '#FF5F56' }} />
          <span style={{ width: 14, height: 14, borderRadius: '50%', backgroundColor: '#FFBD2E' }} />
          <span style={{ width: 14, height: 14, borderRadius: '50%', backgroundColor: '#27C93F' }} />
          <span
            style={{
              marginLeft: 14,
              fontFamily: FONTS.mono,
              fontSize: 19,
              color: COLORS.textMuted,
            }}
          >
            ops@prod-cluster:~ — bash
          </span>
        </div>

        {/* Body: optional VHS MP4 or simulated typing terminal */}
        {vhsVideoFileName ? (
          <OffthreadVideo
            src={staticFile(vhsVideoFileName)}
            style={{ width: '100%', height: 520, objectFit: 'cover' }}
          />
        ) : (
          <div
            style={{
              padding: '32px 28px',
              minHeight: 420,
              fontFamily: FONTS.mono,
              fontSize: 28,
              lineHeight: 1.55,
              display: 'flex',
              flexDirection: 'column',
              gap: 20,
              color: COLORS.textPrimary,
            }}
          >
            <div style={{ wordBreak: 'break-word' }}>
              <span style={{ color: COLORS.emerald, fontWeight: 800 }}>❯ </span>
              {highlightToken(typedCmd)}
              {showCursor ? (
                <span
                  style={{
                    display: 'inline-block',
                    width: 14,
                    height: 30,
                    backgroundColor: COLORS.cyan,
                    marginLeft: 4,
                    verticalAlign: 'middle',
                  }}
                />
              ) : null}
            </div>

            {outputLines.length > 0 && frame > typingEndFrame ? (
              <div
                style={{
                  borderLeft: `3px solid ${
                    /error|fail|deny|denied|panic|oom|crash|refused|critical|vulnerable|bad/i.test(
                      entry.output,
                    )
                      ? COLORS.coral
                      : COLORS.emerald
                  }`,
                  paddingLeft: 18,
                  display: 'flex',
                  flexDirection: 'column',
                  gap: 6,
                  fontSize: 24,
                  color: COLORS.textSecondary,
                }}
              >
                {outputLines.map((line, i) => {
                  if (i > outputProgress) return null;
                  const lineIsErr = /error|fail|deny|denied|panic|critical|0\/0|false|drop/i.test(
                    line,
                  );
                  return (
                    <div
                      key={i}
                      style={{
                        color: lineIsErr ? '#FDA4AF' : '#A7F3D0',
                        whiteSpace: 'pre-wrap',
                        wordBreak: 'break-word',
                      }}
                    >
                      {line}
                    </div>
                  );
                })}
              </div>
            ) : null}
          </div>
        )}
      </div>
    </div>
  );
};
