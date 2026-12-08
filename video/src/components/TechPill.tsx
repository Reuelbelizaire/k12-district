import React from 'react';
import {C, MONO, hexA} from '../theme';
import {springAt} from '../lib/anim';
import {useCurrentFrame, useVideoConfig} from 'remotion';

type Props = {
  label: string;
  accent: string;
  delay: number;
};

/** Small tech-stack pill used on the end card. */
export const TechPill: React.FC<Props> = ({label, accent, delay}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = springAt(frame, fps, delay, {damping: 16, stiffness: 150});

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 10,
        padding: '12px 22px',
        borderRadius: 999,
        border: `1px solid ${hexA(accent, 0.42)}`,
        background: hexA(accent, 0.09),
        fontFamily: MONO,
        fontSize: 21,
        letterSpacing: 0.4,
        color: C.text,
        opacity: s,
        transform: `translateY(${(1 - s) * 26}px) scale(${0.88 + s * 0.12})`,
      }}
    >
      <span
        style={{
          width: 8,
          height: 8,
          borderRadius: '50%',
          background: accent,
          boxShadow: `0 0 14px ${accent}`,
        }}
      />
      {label}
    </div>
  );
};
