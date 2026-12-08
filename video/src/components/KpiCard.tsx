import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {C, MONO, SANS, hexA} from '../theme';
import {MONOTONIC, springAt} from '../lib/anim';
import {GlassPanel} from './GlassPanel';

type Props = {
  /** Numeric values count up; string values pop in as-is. */
  value: number | string;
  prefix?: string;
  suffix?: string;
  label: string;
  sub?: string;
  accent: string;
  delay: number;
  width?: number;
};

/**
 * KPI card that "slams in": perspective tilt + scale, then the number counts up
 * monotonically so it never wobbles past its target.
 */
export const KpiCard: React.FC<Props> = ({
  value,
  prefix = '',
  suffix = '',
  label,
  sub,
  accent,
  delay,
  width = 440,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const enter = springAt(frame, fps, delay);
  const count = springAt(frame, fps, delay + 4, MONOTONIC);

  const shown =
    typeof value === 'number' ? Math.round(value * count).toLocaleString('en-US') : value;

  return (
    <div
      style={{
        width,
        opacity: enter,
        transform: `perspective(1100px) rotateX(${(1 - enter) * 16}deg) translateY(${
          (1 - enter) * 64
        }px) scale(${0.9 + enter * 0.1})`,
        transformOrigin: 'center bottom',
        willChange: 'transform, opacity',
      }}
    >
      <GlassPanel accent={accent} underline radius={20}>
        <div
          style={{
            padding: '30px 32px 28px',
            position: 'relative',
            fontFamily: SANS,
          }}
        >
          <div
            style={{
              position: 'absolute',
              right: -40,
              bottom: -60,
              width: 190,
              height: 190,
              borderRadius: '50%',
              background: `radial-gradient(circle, ${hexA(accent, 0.3)} 0%, transparent 68%)`,
            }}
          />

          <div
            style={{
              fontFamily: MONO,
              fontSize: 13,
              letterSpacing: 2.6,
              textTransform: 'uppercase',
              color: hexA(accent, 0.95),
              marginBottom: 14,
            }}
          >
            {label}
          </div>

          <div
            style={{
              fontFamily: SANS,
              fontSize: 68,
              fontWeight: 800,
              letterSpacing: -2.4,
              lineHeight: 1,
              color: C.text,
              fontVariantNumeric: 'tabular-nums',
              display: 'flex',
              alignItems: 'baseline',
              gap: 6,
            }}
          >
            {prefix ? <span style={{fontSize: 40, color: hexA(accent, 0.9)}}>{prefix}</span> : null}
            <span>{shown}</span>
            {suffix ? <span style={{fontSize: 40, color: hexA(accent, 0.9)}}>{suffix}</span> : null}
          </div>

          {sub ? (
            <div
              style={{
                marginTop: 12,
                fontSize: 15.5,
                lineHeight: 1.4,
                color: C.textDim,
                maxWidth: width - 90,
              }}
            >
              {sub}
            </div>
          ) : null}
        </div>
      </GlassPanel>
    </div>
  );
};
