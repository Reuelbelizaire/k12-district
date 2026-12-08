import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {SANS, C} from '../theme';
import {springAt} from '../lib/anim';

type Props = {
  text: string;
  delay?: number;
  /** Frames between consecutive words. */
  stagger?: number;
  size?: number;
  weight?: number;
  lineHeight?: number;
  letterSpacing?: number;
  align?: 'left' | 'center';
  color?: string;
  maxWidth?: number;
  /** Map of WORD (uppercased, punctuation stripped) -> colour. */
  accentWords?: Record<string, string>;
  distance?: number;
};

/**
 * Word-by-word spring reveal. Each word rises, unblurs and fades in on its own
 * spring so the whole line has weight instead of animating as one block.
 */
export const TitleReveal: React.FC<Props> = ({
  text,
  delay = 0,
  stagger = 4,
  size = 92,
  weight = 800,
  lineHeight = 1.04,
  letterSpacing = -1.5,
  align = 'left',
  color = C.text,
  maxWidth,
  accentWords = {},
  distance = 44,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const words = text.split(' ');

  return (
    <div
      style={{
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: align === 'center' ? 'center' : 'flex-start',
        fontFamily: SANS,
        fontSize: size,
        fontWeight: weight,
        lineHeight,
        letterSpacing,
        color,
        maxWidth,
        textAlign: align,
      }}
    >
      {words.map((word, i) => {
        const s = springAt(frame, fps, delay + i * stagger);
        const bare = word.replace(/[^A-Za-z0-9]/g, '').toUpperCase();
        const tint = accentWords[bare] ?? color;
        return (
          <span
            key={`${word}-${i}`}
            style={{
              display: 'inline-block',
              marginRight: size * 0.26,
              color: tint,
              opacity: s,
              transform: `translateY(${(1 - s) * distance}px) scale(${0.94 + s * 0.06})`,
              filter: `blur(${(1 - s) * 7}px)`,
              willChange: 'transform, opacity',
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};
