export type VisualType =
  | 'kinetic_hook'
  | 'diagram_animation'
  | 'terminal_demo'
  | 'code_diff'
  | 'split_comparison'
  | 'cta_loop';

export type SfxType =
  | 'whoosh'
  | 'keystroke_burst'
  | 'error_buzz'
  | 'glitch_hit'
  | 'success_chime'
  | 'bass_drop';

export interface ReelScene {
  start_sec: number;
  end_sec: number;
  visual_type: VisualType;
  on_screen_text: string;
  visual_direction: string;
  sfx: SfxType;
}

export interface TerminalCommand {
  cmd: string;
  output: string;
}

export interface AudioSpec {
  voice_style: string;
  speech_rate: string;
  bgm_vibe: string;
  bgm_volume_db: number;
}

export interface HookSpec {
  spoken: string;
  on_screen: string;
}

export interface ReelItem {
  day?: number;
  slot?: number;
  recommended_post_time?: string;
  format_archetype?: string;
  id: string;
  pillar: string;
  headline_top: string;
  headline_accent: string;
  subtitle: string;
  command: string;
  points: string[];
  target_duration_sec: number;
  hook_0_3s?: HookSpec;
  voiceover_script: string;
  scenes: ReelScene[];
  terminal_vhs_commands?: TerminalCommand[];
  audio_spec?: AudioSpec;
  instagram_caption?: string;
  hashtags?: string;
  media_type?: string;
}

export interface WordTimestamp {
  word: string;
  start_sec: number;
  end_sec: number;
  start_ms: number;
  end_ms: number;
}

export type ReelCompositionProps = {
  reel: ReelItem;
  words: WordTimestamp[];
  scaledScenes: ReelScene[];
  durationInSeconds: number;
  /** Filename inside the Remotion --public-dir (e.g. "audio_final.mp3") */
  audioFileName?: string | null;
  /** Optional VHS-rendered terminal MP4 inside --public-dir (e.g. "terminal_vhs.mp4") */
  vhsVideoFileName?: string | null;
};
