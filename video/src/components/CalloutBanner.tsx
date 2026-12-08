import React from 'react';
import {C, MONO, SANS, hexA} from '../theme';
import {GlassPanel} from './GlassPanel';

type Props = {
  accent: string;
  title: string;
  detail: string;
  /** 0..1 envelope from anim.envelope(). */
  progress: number;
  width?: number;
};

/**
 * Spotlight banner that slides in over the demo, holds, and slides back out.
 * Half of it hangs off the frame edge so the video stays the hero.
 */
export const CalloutBanner: React.FC<Props> = ({accent, title, detail, progress, width = 460}) => {
  const p = progress;

  return (
    <div
      style={{
        width,
        opacity: p,
        transform: `translateX(${(1 - p) * 90}px) scale(${0.94 + p * 0.06})`,
        filter: `blur(${(1 - p) * 5}px)`,
        willChange: 'transform, opacity',
      }}
    >
      <GlassPanel accent={accent} radius={16} underline>
        <div style={{display: 'flex', padding: '22px 24px 22px 20px'}}>
          <div
            style={{
              width: 4,
              borderRadius: 4,
              background: accent,
              boxShadow: `0 0 18px ${accent}`,
              marginRight: 18,
              flexShrink: 0,
            }}
          />
          <div>
            <div
              style={{
                fontFamily: MONO,
                fontSize: 12,
                letterSpacing: 2.4,
                textTransform: 'uppercase',
                color: hexA(accent, 0.95),
                marginBottom: 8,
              }}
            >
              Live callout
            </div>
            <div
              style={{
                fontFamily: SANS,
                fontSize: 24,
                fontWeight: 700,
                lineHeight: 1.18,
                color: C.text,
                letterSpacing: -0.4,
                marginBottom: 7,
              }}
            >
              {title}
            </div>
            <div style={{fontFamily: SANS, fontSize: 15, lineHeight: 1.42, color: C.textDim}}>
              {detail}
            </div>
          </div>
        </div>
      </GlassPanel>
    </div>
  );
};
