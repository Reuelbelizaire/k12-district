import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {C, SANS, hexA} from '../theme';
import {springAt} from '../lib/anim';

type Props = {
  text: string;
  /** Local frame the caption starts at. */
  start: number;
  accent?: string;
  bottom?: number;
  size?: number;
  stagger?: number;
  /** Frames the caption stays on screen before dropping out. */
  hold?: number;
};

/**
 * Bold word-by-word lower-third captions. Each word gets its own spring so the
 * line tracks speech instead of appearing all at once.
 */
export const Caption: React.FC<Props> = ({
  text,
  start,
  accent = C.cyan,
  bottom = 96,
  size = 40,
  stagger = 2,
  hold = 150,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  if (frame < start || frame > start + hold) {
    return null;
  }

  const words = text.split(' ');
  const exit = frame > start + hold - 14 ? (frame - (start + hold - 14)) / 14 : 0;

  return (
    <div
      style={{
        position: 'absolute',
        left: 0,
        right: 0,
        bottom,
        display: 'flex',
        flexWrap: 'wrap',
        justifyContent: 'center',
        gap: '0 14px',
        padding: '0 140px',
        opacity: 1 - exit,
        pointerEvents: 'none',
      }}
    >
      {words.map((word, i) => {
        const s = springAt(frame, fps, start + i * stagger);
        return (
          <span
            key={`${word}-${i}`}
            style={{
              display: 'inline-block',
              fontFamily: SANS,
              fontSize: size,
              fontWeight: 800,
              letterSpacing: -0.6,
              color: C.text,
              opacity: s,
              transform: `translateY(${(1 - s) * 22}px)`,
              textShadow: `0 4px 34px ${hexA('#000000', 0.9)}, 0 0 40px ${hexA(accent, 0.28)}`,
            }}
          >
            {word}
          </span>
        );
      })}
    </div>
  );
};
