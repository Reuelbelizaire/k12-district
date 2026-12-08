import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig, interpolate} from 'remotion';
import {C, MONO, SANS, hexA} from '../theme';
import {ramp, rampDown, springAt} from '../lib/anim';
import {GridBackdrop} from '../components/GridBackdrop';
import {TitleReveal} from '../components/TitleReveal';
import {KpiCard} from '../components/KpiCard';
import {DATA, SCENES} from '../config';

const {duration} = SCENES.hook;

/**
 * Scene 1 — the question and the three proof points.
 * Title lands by ~1.8s so the hook is read before any card moves.
 */
export const SceneHook: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const pushIn = interpolate(frame, [0, duration], [1, 1.045], {
    extrapolateLeft: 'clamp',
    extrapolateRight: 'clamp',
  });

  const exit = rampDown(frame, duration - 18, duration);
  const ruleSweep = ramp(frame, 50, 74);

  const kicker = springAt(frame, fps, 6, {damping: 20, stiffness: 90});

  return (
    <AbsoluteFill style={{opacity: exit}}>
      <GridBackdrop glow={C.cyan} duration={duration} cell={88} />

      <AbsoluteFill
        style={{
          transform: `scale(${pushIn})`,
          display: 'flex',
          flexDirection: 'column',
          alignItems: 'center',
          justifyContent: 'center',
          padding: '0 150px',
        }}
      >
        {/* Kicker */}
        <div
          style={{
            fontFamily: MONO,
            fontSize: 16,
            letterSpacing: 6.5,
            textTransform: 'uppercase',
            color: hexA(C.cyan, 0.9),
            opacity: kicker,
            transform: `translateY(${(1 - kicker) * 18}px)`,
            marginBottom: 34,
            display: 'flex',
            alignItems: 'center',
            gap: 18,
          }}
        >
          <span
            style={{
              width: 46,
              height: 1,
              background: hexA(C.cyan, 0.6),
              display: 'inline-block',
            }}
          />
          K-12 Spatial Education Observatory
          <span
            style={{
              width: 46,
              height: 1,
              background: hexA(C.cyan, 0.6),
              display: 'inline-block',
            }}
          />
        </div>

        {/* The hook */}
        <TitleReveal
          text="DOES SCHOOL SPENDING ACTUALLY BOOST TEST SCORES?"
          delay={12}
          stagger={4}
          size={94}
          weight={800}
          align="center"
          maxWidth={1440}
          lineHeight={1.06}
          letterSpacing={-2.6}
          accentWords={{
            SPENDING: C.cyan,
            TEST: C.gold,
            SCORES: C.gold,
          }}
        />

        {/* Accent rule */}
        <div
          style={{
            width: 560 * ruleSweep,
            height: 3,
            marginTop: 40,
            borderRadius: 3,
            background: `linear-gradient(90deg, transparent, ${C.cyan}, ${C.gold}, transparent)`,
            boxShadow: `0 0 28px ${hexA(C.cyan, 0.7)}`,
            opacity: ruleSweep,
          }}
        />

        {/* Proof cards */}
        <div style={{display: 'flex', gap: 34, marginTop: 62}}>
          <KpiCard
            value={DATA.matchedDistricts}
            label="U.S. School Districts"
            sub="Matched finance ∩ assessment cohort · 49 states + DC"
            accent={C.cyan}
            delay={92}
            width={424}
          />
          <KpiCard
            value="3NF"
            label="PostgreSQL Schema"
            sub="districts → finances · assessments"
            accent={C.indigo}
            delay={110}
            width={424}
          />
          <KpiCard
            value="3D"
            label="WebGL Observatory"
            sub={`${DATA.state.districts} ${DATA.state.abbr} districts live · FastAPI + Supabase`}
            accent={C.coral}
            delay={128}
            width={424}
          />
        </div>

        <div
          style={{
            marginTop: 44,
            fontFamily: SANS,
            fontSize: 19,
            color: C.textDim,
            opacity: ramp(frame, 165, 195),
            letterSpacing: 0.2,
          }}
        >
          ...or does how a district spends it matter more than how much it spends?
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
