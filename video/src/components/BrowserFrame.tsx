import React from 'react';
import {C, MONO, hexA} from '../theme';

type Props = {
  accent?: string;
  /** 0..1 demo playback progress, drives the bottom rail. */
  progress?: number;
  url?: string;
  width: number;
  height: number;
  children: React.ReactNode;
};

/**
 * Floating browser window with an animated cyan/coral border bloom.
 * The bloom is a blurred conic gradient sitting *behind* the chrome, so it
 * reads as light spilling around the frame rather than a flat outline.
 */
export const BrowserFrame: React.FC<Props> = ({
  accent = C.cyan,
  progress = 0,
  url = 'localhost:8000 — FastAPI · Three.js',
  width,
  height,
  children,
}) => {
  const chromeH = 56;

  return (
    <div style={{position: 'relative', width, height: height + chromeH}}>
      {/* Animated light spill */}
      <div
        style={{
          position: 'absolute',
          inset: -8,
          borderRadius: 30,
          background: `conic-gradient(from 140deg, ${C.cyan}, ${C.indigo}, ${C.coral}, ${C.cyan})`,
          filter: 'blur(34px)',
          opacity: 0.34,
        }}
      />

      {/* Frame body */}
      <div
        style={{
          position: 'relative',
          width,
          height: height + chromeH,
          borderRadius: 18,
          overflow: 'hidden',
          background: C.glassSolid,
          border: `1px solid ${hexA(accent, 0.55)}`,
          boxShadow: `0 40px 120px -30px ${hexA('#000000', 0.9)}, inset 0 1px 0 ${hexA(
            '#FFFFFF',
            0.08,
          )}`,
        }}
      >
        {/* Chrome bar */}
        <div
          style={{
            height: chromeH,
            display: 'flex',
            alignItems: 'center',
            gap: 10,
            padding: '0 20px',
            background: hexA(C.obsidianRaised, 0.96),
            borderBottom: `1px solid ${hexA(accent, 0.22)}`,
          }}
        >
          {[C.coral, C.gold, C.cyan].map((dot) => (
            <div
              key={dot}
              style={{
                width: 13,
                height: 13,
                borderRadius: '50%',
                background: dot,
                opacity: 0.85,
                boxShadow: `0 0 12px ${hexA(dot, 0.6)}`,
              }}
            />
          ))}
          <div
            style={{
              flex: 1,
              display: 'flex',
              justifyContent: 'center',
            }}
          >
            <div
              style={{
                padding: '7px 26px',
                borderRadius: 999,
                background: hexA(C.obsidian, 0.8),
                border: `1px solid ${hexA(C.cyan, 0.16)}`,
                fontFamily: MONO,
                fontSize: 15,
                letterSpacing: 0.3,
                color: C.textDim,
                whiteSpace: 'nowrap',
              }}
            >
              {url}
            </div>
          </div>
          <div style={{width: 39}} />
        </div>

        {/* Live content */}
        <div style={{position: 'relative', width, height, overflow: 'hidden'}}>{children}</div>

        {/* Playback rail */}
        <div
          style={{
            position: 'absolute',
            left: 0,
            bottom: 0,
            height: 3,
            width: `${Math.min(1, Math.max(0, progress)) * 100}%`,
            background: `linear-gradient(90deg, ${C.cyan}, ${C.coral})`,
            boxShadow: `0 0 18px ${hexA(C.cyan, 0.8)}`,
          }}
        />
      </div>
    </div>
  );
};
