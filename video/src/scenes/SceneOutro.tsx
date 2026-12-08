import React from 'react';
import {AbsoluteFill, useCurrentFrame, useVideoConfig} from 'remotion';
import {C, MONO, SANS, hexA} from '../theme';
import {ramp, rampDown, springAt} from '../lib/anim';
import {GridBackdrop} from '../components/GridBackdrop';
import {GlassPanel} from '../components/GlassPanel';
import {TitleReveal} from '../components/TitleReveal';
import {TechPill} from '../components/TechPill';
import {DATA, GITHUB, SCENES, TECH} from '../config';

const {duration} = SCENES.outro; // 300

const STATS = [
  {value: `${DATA.state.classroomSharePct}%`, label: 'classroom budget share', accent: C.cyan},
  {
    value: `${DATA.state.proficiencyPct.toFixed(1)}%`,
    label: 'avg combined proficiency',
    accent: C.gold,
  },
  {
    value: `${DATA.state.districts}`,
    label: `${DATA.state.abbr} districts in the live view`,
    accent: C.coral,
  },
];

const PHASE_B = 162;

/**
 * Scene 4 — the takeaway, then the portfolio end card.
 * Two phases inside one 10s window, cross-dissolved at the midpoint.
 */
export const SceneOutro: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const exit = rampDown(frame, duration - 16, duration);

  // Phase A: the key finding
  const aOpacity = rampDown(frame, 148, 172) * exit;

  // Phase B: end card
  const bOpacity = ramp(frame, PHASE_B, PHASE_B + 18) * exit;

  const panelIn = springAt(frame, fps, 6, {damping: 20, stiffness: 95});
  const badgeIn = springAt(frame, fps, 236, {damping: 14, stiffness: 130});

  return (
    <AbsoluteFill style={{backgroundColor: C.obsidian, overflow: 'hidden'}}>
      <GridBackdrop glow={C.gold} duration={duration} cell={88} drift={0.5} />

      {/* ---------- Phase A ---------- */}
      <AbsoluteFill
        style={{
          opacity: aOpacity,
          alignItems: 'center',
          justifyContent: 'center',
        }}
      >
        <div
          style={{
            opacity: panelIn,
            transform: `translateY(${(1 - panelIn) * 50}px) scale(${0.97 + panelIn * 0.03})`,
          }}
        >
          <GlassPanel accent={C.gold} radius={24} underline>
            <div style={{display: 'flex', width: 1640, height: 560}}>
              {/* Left: headline */}
              <div
                style={{
                  flex: 1,
                  padding: '62px 64px',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'center',
                }}
              >
                <div
                  style={{
                    fontFamily: MONO,
                    fontSize: 15,
                    letterSpacing: 5,
                    textTransform: 'uppercase',
                    color: C.gold,
                    marginBottom: 26,
                    opacity: ramp(frame, 22, 44),
                  }}
                >
                  Key finding
                </div>
                <TitleReveal
                  text="Classroom budget allocation & subject-level targeting drive higher ROI than raw total spending alone."
                  delay={26}
                  stagger={2}
                  size={44}
                  weight={760}
                  lineHeight={1.28}
                  letterSpacing={-1}
                  maxWidth={880}
                  accentWords={{ALLOCATION: C.cyan, ROI: C.gold}}
                />
              </div>

              {/* Right: supporting stats */}
              <div
                style={{
                  width: 620,
                  borderLeft: `1px solid ${hexA(C.gold, 0.22)}`,
                  background: hexA(C.gold, 0.03),
                  padding: '52px 54px',
                  display: 'flex',
                  flexDirection: 'column',
                  justifyContent: 'center',
                  gap: 30,
                }}
              >
                {STATS.map((s, i) => {
                  const v = springAt(frame, fps, 40 + i * 12, {damping: 200, stiffness: 90});
                  return (
                    <div
                      key={s.label}
                      style={{
                        opacity: v,
                        transform: `translateX(${(1 - v) * 30}px)`,
                        borderTop: i === 0 ? 'none' : `1px solid ${hexA('#FFFFFF', 0.07)}`,
                        paddingTop: i === 0 ? 0 : 28,
                      }}
                    >
                      <div
                        style={{
                          fontFamily: SANS,
                          fontSize: 56,
                          fontWeight: 800,
                          letterSpacing: -2,
                          lineHeight: 1,
                          color: s.accent,
                          fontVariantNumeric: 'tabular-nums',
                        }}
                      >
                        {s.value}
                      </div>
                      <div
                        style={{
                          marginTop: 10,
                          fontFamily: SANS,
                          fontSize: 16,
                          color: C.textDim,
                          letterSpacing: 0.1,
                        }}
                      >
                        {s.label}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </GlassPanel>
        </div>
      </AbsoluteFill>

      {/* ---------- Phase B ---------- */}
      <AbsoluteFill
        style={{
          opacity: bOpacity,
          alignItems: 'center',
          justifyContent: 'center',
          flexDirection: 'column',
          padding: '0 160px',
        }}
      >
        <div
          style={{
            fontFamily: MONO,
            fontSize: 15,
            letterSpacing: 6,
            textTransform: 'uppercase',
            color: hexA(C.cyan, 0.9),
            marginBottom: 30,
          }}
        >
          K-12 Spatial Education Observatory
        </div>

        <TitleReveal
          text="FROM RAW FEDERAL DATA TO A 3D DECISION TOOL"
          delay={PHASE_B + 2}
          stagger={3}
          size={68}
          weight={800}
          align="center"
          maxWidth={1400}
          lineHeight={1.12}
          letterSpacing={-2}
          accentWords={{'3D': C.cyan}}
        />

        <div
          style={{
            marginTop: 26,
            fontFamily: SANS,
            fontSize: 20,
            color: C.textDim,
            opacity: ramp(frame, PHASE_B + 22, PHASE_B + 40),
          }}
        >
          Python ETL · NCES F-33 ∩ EDFacts · 16,790 districts · self-hosted FastAPI + Three.js
        </div>

        <div
          style={{
            display: 'flex',
            gap: 18,
            marginTop: 62,
            flexWrap: 'wrap',
            justifyContent: 'center',
          }}
        >
          {TECH.map((t, i) => (
            <TechPill
              key={t}
              label={t}
              accent={[C.cyan, C.indigo, C.gold, C.coral, C.cyanBright][i % 5]}
              delay={PHASE_B + 34 + i * 7}
            />
          ))}
        </div>

        <div
          style={{
            marginTop: 58,
            opacity: badgeIn,
            transform: `translateY(${(1 - badgeIn) * 28}px) scale(${0.94 + badgeIn * 0.06})`,
          }}
        >
          <div
            style={{
              display: 'flex',
              alignItems: 'center',
              gap: 16,
              padding: '18px 36px',
              borderRadius: 999,
              background: hexA(C.cyan, 0.08),
              border: `1px solid ${hexA(C.cyan, 0.45)}`,
              boxShadow: `0 20px 60px -20px ${hexA(C.cyan, 0.6)}`,
            }}
          >
            <span style={{fontFamily: MONO, fontSize: 24, color: C.cyan}}>↗</span>
            <span
              style={{
                fontFamily: MONO,
                fontSize: 24,
                letterSpacing: 0.3,
                color: C.text,
              }}
            >
              {GITHUB}
            </span>
          </div>
        </div>
      </AbsoluteFill>
    </AbsoluteFill>
  );
};
