import React from 'react';
import {AbsoluteFill, useCurrentFrame} from 'remotion';
import {C, MONO, SANS, hexA} from '../theme';
import {ramp, riseIn} from '../lib/anim';
import {useVideoConfig} from 'remotion';
import {RECORDING} from '../config';

const mmss = (s: number) => {
  const m = Math.floor(s / 60);
  const sec = s % 60;
  return `${m}:${sec.toString().padStart(2, '0')}`;
};

/**
 * Shown until public/demo.mp4 exists. Rather than an empty box it walks through
 * the recording contract in sync with the 28s scene, so you can play this
 * composition while you shoot the screen capture.
 */
export const DemoPlaceholder: React.FC<{totalFrames: number}> = ({totalFrames}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const seconds = (frame / totalFrames) * RECORDING.durationSeconds;

  const pulse = 0.55 + Math.sin(frame / 9) * 0.45;

  return (
    <AbsoluteFill
      style={{
        background: `radial-gradient(ellipse 70% 60% at 50% 40%, ${hexA(
          C.indigo,
          0.14,
        )}, ${C.obsidian} 70%)`,
        padding: '38px 46px',
        fontFamily: SANS,
        display: 'flex',
        flexDirection: 'column',
      }}
    >
      <div style={{display: 'flex', alignItems: 'center', justifyContent: 'space-between'}}>
        <div style={{display: 'flex', alignItems: 'center', gap: 12}}>
          <div
            style={{
              width: 11,
              height: 11,
              borderRadius: '50%',
              background: C.coral,
              opacity: pulse,
              boxShadow: `0 0 18px ${C.coral}`,
            }}
          />
          <span
            style={{
              fontFamily: MONO,
              fontSize: 14,
              letterSpacing: 2.8,
              color: C.coral,
              textTransform: 'uppercase',
            }}
          >
            Demo feed · awaiting recording
          </span>
        </div>
        <span style={{fontFamily: MONO, fontSize: 13, letterSpacing: 1.4, color: C.textFaint}}>
          28.0s · 1920×1080 · 30fps · 1.0× playback
        </span>
      </div>

      <div
        style={{
          marginTop: 22,
          flex: 1,
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          gap: 16,
        }}
      >
        {RECORDING.beats.map((beat, i) => {
          const startS = beat.at;
          const endS = beat.at + beat.seconds;
          const active = seconds >= startS && seconds < endS;
          const done = seconds >= endS;
          const row = riseIn(frame, fps, 6 + i * 6, 22);

          return (
            <div
              key={beat.label}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 20,
                padding: '16px 22px',
                borderRadius: 12,
                background: active ? hexA(C.cyan, 0.1) : hexA('#FFFFFF', 0.022),
                border: `1px solid ${active ? hexA(C.cyan, 0.5) : hexA('#FFFFFF', 0.06)}`,
                borderLeft: `3px solid ${active ? C.cyan : done ? hexA(C.cyan, 0.5) : hexA('#FFFFFF', 0.12)}`,
                opacity: (active ? 1 : 0.42) * row.opacity,
                transform: row.transform,
              }}
            >
              <span
                style={{
                  fontFamily: MONO,
                  fontSize: 14,
                  color: active ? C.cyan : C.textFaint,
                  width: 108,
                  flexShrink: 0,
                  fontVariantNumeric: 'tabular-nums',
                }}
              >
                {mmss(startS)}–{mmss(endS)}
              </span>
              <div style={{flex: 1}}>
                <div
                  style={{
                    fontSize: 19,
                    fontWeight: 700,
                    color: active ? C.text : hexA(C.text, 0.9),
                    letterSpacing: -0.2,
                    marginBottom: 4,
                  }}
                >
                  {beat.label}
                </div>
                <div style={{fontSize: 14.5, color: C.textDim, lineHeight: 1.35}}>
                  {beat.detail}
                </div>
              </div>
            </div>
          );
        })}
      </div>

      <div
        style={{
          marginTop: 22,
          fontFamily: MONO,
          fontSize: 12.5,
          letterSpacing: 0.6,
          color: C.textFaint,
          opacity: ramp(frame, 20, 40),
        }}
      >
        → save the capture as
        <span style={{color: C.cyan}}> video/public/demo.mp4</span>, then set
        <span style={{color: C.cyan}}> DEMO_VIDEO_READY = true</span> in
        <span style={{color: C.cyan}}> src/config.ts</span>
      </div>

      <div
        style={{
          position: 'absolute',
          left: 0,
          bottom: 0,
          height: 3,
          width: `${(frame / totalFrames) * 100}%`,
          background: `linear-gradient(90deg, ${C.cyan}, ${C.coral})`,
          opacity: 0.8,
        }}
      />
    </AbsoluteFill>
  );
};
