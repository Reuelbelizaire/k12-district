import React from 'react';
import type {CSSProperties} from 'react';
import {glassStyle, hexA, C} from '../theme';

type Props = {
  accent?: string;
  style?: CSSProperties;
  children: React.ReactNode;
  radius?: number;
  /** 0 disables the accent underline. */
  underline?: boolean;
  className?: string;
};

/**
 * The frosted-glass surface every card in the video is built on.
 * Optionally draws a 1px accent hairline along the top edge.
 */
export const GlassPanel: React.FC<Props> = ({
  accent = C.cyan,
  style,
  children,
  radius = 20,
  underline = false,
}) => {
  return (
    <div
      style={{
        ...glassStyle(accent),
        borderRadius: radius,
        position: 'relative',
        overflow: 'hidden',
        ...style,
      }}
    >
      {underline ? (
        <div
          style={{
            position: 'absolute',
            top: 0,
            left: 0,
            right: 0,
            height: 2,
            background: `linear-gradient(90deg, transparent, ${accent} 20%, ${hexA(
              accent,
              0.2,
            )} 70%, transparent)`,
          }}
        />
      ) : null}
      {children}
    </div>
  );
};
