import React from 'react';
import { Composition } from 'remotion';
import { ReelComposition } from './ReelComposition';
import { CANVAS_HEIGHT, CANVAS_WIDTH, FPS } from './theme';
import type { ReelCompositionProps } from './types';

const SAMPLE_PROPS: ReelCompositionProps = {
  reel: {
    id: 'sample-preview',
    pillar: 'NETWORKING',
    headline_top: 'SILENT PACKET',
    headline_accent: 'DROPS EXPOSED',
    subtitle: 'How full SYN and accept queues kill traffic with zero errors',
    command: 'ss -lnt  # Recv-Q vs Send-Q',
    points: [
      'SYN queue holds half-open handshakes waiting for ACK',
      'Accept queue holds completed sockets waiting for accept()',
      'Overflow silently drops new SYNs before app logs anything',
    ],
    target_duration_sec: 12,
    hook_0_3s: {
      spoken: 'Your server dropped ten thousand connections with zero logs.',
      on_screen: '10K DROPS. ZERO LOGS.',
    },
    voiceover_script: 'Your server dropped ten thousand connections with zero logs.',
    scenes: [
      {
        start_sec: 0,
        end_sec: 3,
        visual_type: 'kinetic_hook',
        on_screen_text: '10K DROPS. ZERO LOGS.',
        visual_direction: 'Red counter climbs to 10,000 above empty app logs.',
        sfx: 'bass_drop',
      },
      {
        start_sec: 3,
        end_sec: 6,
        visual_type: 'diagram_animation',
        on_screen_text: 'TWO HIDDEN KERNEL QUEUES',
        visual_direction: 'Client sends SYN into Linux SYN queue then Accept queue.',
        sfx: 'whoosh',
      },
      {
        start_sec: 6,
        end_sec: 9,
        visual_type: 'terminal_demo',
        on_screen_text: 'CHECK ss -lnt NOW',
        visual_direction: 'Dark terminal highlights Recv-Q hitting Send-Q limit.',
        sfx: 'keystroke_burst',
      },
      {
        start_sec: 9,
        end_sec: 12,
        visual_type: 'cta_loop',
        on_screen_text: 'SAVE BEFORE NEXT SEV-1',
        visual_direction: 'End card snaps cleanly back into frame 0.',
        sfx: 'whoosh',
      },
    ],
    terminal_vhs_commands: [
      {
        cmd: 'ss -lnt sport = :443',
        output: 'LISTEN  129  128  0.0.0.0:443  0.0.0.0:*',
      },
    ],
    audio_spec: {
      voice_style: 'Crisp senior engineer narrator',
      speech_rate: '1.1x',
      bgm_vibe: 'Minimal dark synthwave',
      bgm_volume_db: -24,
    },
  },
  words: [
    { word: 'Your', start_sec: 0.1, end_sec: 0.4, start_ms: 100, end_ms: 400 },
    { word: 'server', start_sec: 0.4, end_sec: 0.9, start_ms: 400, end_ms: 900 },
    { word: 'dropped', start_sec: 0.9, end_sec: 1.4, start_ms: 900, end_ms: 1400 },
    { word: '10,000', start_sec: 1.4, end_sec: 2.0, start_ms: 1400, end_ms: 2000 },
    { word: 'connections.', start_sec: 2.0, end_sec: 2.7, start_ms: 2000, end_ms: 2700 },
  ],
  scaledScenes: [
    {
      start_sec: 0,
      end_sec: 3,
      visual_type: 'kinetic_hook',
      on_screen_text: '10K DROPS. ZERO LOGS.',
      visual_direction: 'Red counter climbs to 10,000 above empty app logs.',
      sfx: 'bass_drop',
    },
    {
      start_sec: 3,
      end_sec: 6,
      visual_type: 'diagram_animation',
      on_screen_text: 'TWO HIDDEN KERNEL QUEUES',
      visual_direction: 'Client sends SYN into Linux SYN queue then Accept queue.',
      sfx: 'whoosh',
    },
    {
      start_sec: 6,
      end_sec: 9,
      visual_type: 'terminal_demo',
      on_screen_text: 'CHECK ss -lnt NOW',
      visual_direction: 'Dark terminal highlights Recv-Q hitting Send-Q limit.',
      sfx: 'keystroke_burst',
    },
    {
      start_sec: 9,
      end_sec: 12,
      visual_type: 'cta_loop',
      on_screen_text: 'SAVE BEFORE NEXT SEV-1',
      visual_direction: 'End card snaps cleanly back into frame 0.',
      sfx: 'whoosh',
    },
  ],
  durationInSeconds: 12,
  audioFileName: null,
  vhsVideoFileName: null,
};

export const RemotionRoot: React.FC = () => {
  return (
    <Composition
      id="DeploySysReel"
      component={ReelComposition}
      width={CANVAS_WIDTH}
      height={CANVAS_HEIGHT}
      fps={FPS}
      durationInFrames={Math.round(SAMPLE_PROPS.durationInSeconds * FPS)}
      defaultProps={SAMPLE_PROPS}
      calculateMetadata={({ props }) => {
        const typed = props as ReelCompositionProps;
        const secs = Math.max(2, Number(typed.durationInSeconds) || typed.reel.target_duration_sec || 35);
        return {
          durationInFrames: Math.ceil(secs * FPS),
          fps: FPS,
          width: CANVAS_WIDTH,
          height: CANVAS_HEIGHT,
        };
      }}
    />
  );
};
