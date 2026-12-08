import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import {C, MONO, hexA} from '../theme';
import {ramp, rampDown, springAt} from '../lib/anim';
import {GridBackdrop} from '../components/GridBackdrop';
import {TitleReveal} from '../components/TitleReveal';
import {ErDiagram} from '../components/ErDiagram';
import {SCENES, USE_ER_PNG} from '../config';
import {staticFile, Img} from 'remotion';

const {duration} = SCENES.architecture;

const BADGES = [
  {
    title: '7-Digit LEAID Key Joins',
    detail: 'BIGINT PK → FK across all three tables',
    accent: C.cyan,
    delay: 112,
  },
  {
    title: 'NULLIF() Division Guards',
    detail: 'protects $/pupil from zero-membership rows',
    accent: C.indigo,
    delay: 150,
  },
  {
    title: 'NTILE(4) Spending Quartiles',
    detail: 'national tiers ranked by $/pupil',
    accent: C.gold,
    delay: 188,
  },
  {
    title: 'DENSE_RANK() State ROI',
    detail: 'spending rank vs. outcome rank, per state',
    accent: C.coral,
    delay: 226,
  },
];

const Badge: React.FC<{
  title: string;
  detail: string;
  accent: string;
  delay: number;
  index: number;
}> = ({title, detail, accent, delay, index}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();
  const s = springAt(frame, fps, delay, {damping: 15, stiffness: 130});

  return (
    <div
      style={{
        display: 'flex',
        alignItems: 'center',
        gap: 16,
        padding: '15px 20px',
        borderRadius: 14,
        background: hexA(accent, 0.07),
        border: `1px solid ${hexA(accent, 0.32)}`,
        opacity: s,
        transform: `translateX(${(1 - s) * -46}px)`,
        willChange: 'transform, opacity',
      }}
    >
      <div
        style={{
          width: 38,
          height: 38,
          borderRadius: 10,
          background: hexA(accent, 0.16),
          border: `1px solid ${hexA(accent, 0.5)}`,
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: accent,
          fontFamily: MONO,
          fontSize: 16,
          fontWeight: 700,
          flexShrink: 0,
        }}
      >
        {index + 1}
      </div>
      <div>
        <div style={{fontSize: 19, fontWeight: 700, color: C.text, letterSpacing: -0.2}}>
          {title}
        </div>
        <div style={{fontSize: 14, color: C.textDim, marginTop: 3}}>{detail}</div>
      </div>
    </div>
  );
};

/**
 * Scene 2 — the data layer.
 * The schema is drawn in code (crisp at any tilt) with animated join lines,
 * then four SQL callouts pop in on the left.
 */
export const SceneArchitecture: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const exit = rampDown(frame, duration - 18, duration);

  // Slow 3D tilt-and-settle across the scene.
  const rotY = interpolate(frame, [0, duration], [-17, -5], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const rotX = interpolate(frame, [0, duration], [9, 2], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });
  const zoom = interpolate(frame, [0, duration], [0.93, 1.02], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const kicker = springAt(frame, fps, 4, {damping: 20, stiffness: 90});

  return (
    <AbsoluteFill style={{opacity: exit, overflow: 'hidden'}}>
      <GridBackdrop glow={C.indigo} duration={duration} cell={96} drift={0.6} />

      {/* Left column: headline + SQL callouts */}
      <div
        style={{
          position: 'absolute',
          left: 100,
          top: 96,
          width: 540,
        }}
      >
        <div
          style={{
            fontFamily: MONO,
            fontSize: 15,
            letterSpacing: 5.5,
            textTransform: 'uppercase',
            color: hexA(C.indigo, 0.95),
            opacity: kicker,
            marginBottom: 22,
          }}
        >
          Data engineering
        </div>

        <TitleReveal
          text="3NF POSTGRESQL SCHEMA"
          delay={10}
          stagger={5}
          size={58}
          weight={800}
          lineHeight={1.1}
          letterSpacing={-1.6}
          maxWidth={540}
          accentWords={{POSTGRESQL: C.cyan}}
        />

        <div
          style={{
            marginTop: 20,
            fontSize: 17,
            lineHeight: 1.55,
            color: C.textDim,
            opacity: ramp(frame, 44, 66),
            maxWidth: 500,
          }}
        >
          Every district joins on a 7-digit LEAID — one dimension, two fact tables, no
          orphaned rows.
        </div>

        <div style={{display: 'flex', flexDirection: 'column', gap: 14, marginTop: 40}}>
          {BADGES.map((b, i) => (
            <Badge key={b.title} {...b} index={i} />
          ))}
        </div>
      </div>

      {/* Right: perspective-tilted schema */}
      <div
        style={{
          position: 'absolute',
          left: 690,
          top: 110,
          width: 1180,
          height: 760,
          transform: `perspective(2400px) rotateY(${rotY}deg) rotateX(${rotX}deg) scale(${zoom})`,
          transformOrigin: '45% 45%',
          opacity: ramp(frame, 0, 22),
          willChange: 'transform',
        }}
      >
        <div
          style={{
            position: 'absolute',
            inset: -60,
            background: `radial-gradient(ellipse 55% 50% at 50% 50%, ${hexA(
              C.cyan,
              0.16,
            )}, transparent 70%)`,
          }}
        />
        {USE_ER_PNG ? (
          <Img
            src={staticFile('er_diagram.png')}
            style={{width: '100%', height: '100%', objectFit: 'contain'}}
          />
        ) : (
          <ErDiagram width={1180} height={760} />
        )}
      </div>

      {/* Footer strip */}
      <div
        style={{
          position: 'absolute',
          left: 100,
          bottom: 54,
          fontFamily: MONO,
          fontSize: 13,
          letterSpacing: 2.2,
          color: C.textFaint,
          opacity: ramp(frame, 200, 226),
        }}
      >
        k12_education · 16,790 districts · FY2021–22 · NCES F-33 ∩ EDFacts
      </div>
    </AbsoluteFill>
  );
};
