export const CANVAS_WIDTH = 1080;
export const CANVAS_HEIGHT = 1920;
export const FPS = 60;

/** Instagram 9:16 Safe Zone: y=15%..72%, right padding 120px to clear action icons */
export const SAFE_ZONE = {
  topPx: Math.round(CANVAS_HEIGHT * 0.15), // 288px
  bottomPx: Math.round(CANVAS_HEIGHT * 0.28), // leaves bottom at 72% (1382px)
  leftPx: 56,
  rightPx: 120,
} as const;

export const COLORS = {
  bg: '#0B0F19',
  surface: '#111827',
  surfaceElevated: '#161F33',
  border: '#1F2937',
  borderBright: '#334155',
  textPrimary: '#F8FAFC',
  textSecondary: '#CBD5E1',
  textMuted: '#64748B',
  cyan: '#22D3EE',
  cyanDim: 'rgba(34, 211, 238, 0.16)',
  emerald: '#10B981',
  emeraldDim: 'rgba(16, 185, 129, 0.16)',
  coral: '#F43F5E',
  coralDim: 'rgba(244, 63, 94, 0.16)',
  amber: '#F59E0B',
  amberDim: 'rgba(245, 158, 11, 0.16)',
} as const;

export const FONTS = {
  sans: "'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif",
  mono: "'JetBrains Mono', 'Cascadia Code', 'Fira Code', 'Consolas', monospace",
} as const;
