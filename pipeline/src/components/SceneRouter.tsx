import React from 'react';
import { CodeDiffScene } from './CodeDiffScene';
import { CtaLoopScene } from './CtaLoopScene';
import { DiagramAnimationScene } from './DiagramAnimationScene';
import { KineticHookScene } from './KineticHookScene';
import { SplitComparisonScene } from './SplitComparisonScene';
import { TerminalDemoScene } from './TerminalDemoScene';
import type { ReelItem, ReelScene } from '../types';

export interface SceneComponentProps {
  reel: ReelItem;
  scene: ReelScene;
  sceneIndex: number;
  totalScenes: number;
  terminalOrdinal?: number;
  vhsVideoFileName?: string | null;
}

export const SceneRouter: React.FC<SceneComponentProps> = (props) => {
  switch (props.scene.visual_type) {
    case 'kinetic_hook':
      return <KineticHookScene {...props} />;
    case 'diagram_animation':
      return <DiagramAnimationScene {...props} />;
    case 'terminal_demo':
      return <TerminalDemoScene {...props} />;
    case 'code_diff':
      return <CodeDiffScene {...props} />;
    case 'split_comparison':
      return <SplitComparisonScene {...props} />;
    case 'cta_loop':
      return <CtaLoopScene {...props} />;
    default:
      return <DiagramAnimationScene {...props} />;
  }
};
