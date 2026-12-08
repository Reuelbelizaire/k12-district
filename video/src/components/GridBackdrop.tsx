import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, hexA} from '../theme';
import {ramp} from '../lib/anim';

type Props = {
  /** Glow tint for the radial bloom behind the grid. */
  glow?: string;
  /** Grid lines cell size in px. */
  cell?: number;
  /** Parallax drift multiplier. 0 = static. */
  drift?: number;
  /** Scene length, used to normalise the drift over the scene. */
  duration: number;
};

/**
 * Deep-space backdrop: a perspective grid that drifts slowly plus a breathing
 * radial bloom. Every scene sits on top of one of these.
 */
export const GridBackdrop: React.FC<Props> = ({
  glow = C.cyan,
  cell = 84,
  drift = 1,
  duration,
}) => {
  const f = useCurrentFrame();
  const settle = ramp(f, 0, 16);
  const shift = (f / duration) * -70 * drift;
  const breathe = 1 + Math.sin(f / 70) * 0.025;

  const mask =
    'radial-gradient(ellipse 85% 75% at 50% 45%, rgba(0,0,0,1) 0%, rgba(0,0,0,0.85) 45%, rgba(0,0,0,0) 82%)';

  return (
    <AbsoluteFill style={{backgroundColor: C.obsidian, overflow: 'hidden'}}>
      <AbsoluteFill
        style={{
          backgroundImage: [
            `linear-gradient(to right, ${hexA(C.cyan, 0.075)} 1px, transparent 1px)`,
            `linear-gradient(to bottom, ${hexA(C.cyan, 0.075)} 1px, transparent 1px)`,
          ].join(','),
          backgroundSize: `${cell}px ${cell}px`,
          transform: `translateY(${shift}px)`,
          opacity: settle,
          maskImage: mask,
          WebkitMaskImage: mask,
        }}
      />
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 62% 52% at 50% 42%, ${hexA(glow, 0.2)} 0%, ${hexA(
            glow,
            0.055,
          )} 46%, transparent 74%)`,
          transform: `scale(${breathe})`,
        }}
      />
    </AbsoluteFill>
  );
};
