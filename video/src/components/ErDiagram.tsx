import React from 'react';
import {useCurrentFrame, useVideoConfig} from 'remotion';
import {C, MONO, hexA} from '../theme';
import {ramp, riseIn} from '../lib/anim';

type Col = {name: string; type: string; key?: 'PK' | 'FK'};

type Table = {
  name: string;
  kind: 'DIMENSION' | 'FACT';
  accent: string;
  x: number;
  y: number;
  w: number;
  cols: Col[];
};

const HEADER_H = 50;
const ROW_H = 32;
const FOOTER_PAD = 18;

const TABLES: Table[] = [
  {
    name: 'districts',
    kind: 'DIMENSION',
    accent: C.cyan,
    x: 40,
    y: 250,
    w: 310,
    cols: [
      {name: 'leaid', type: 'BIGINT', key: 'PK'},
      {name: 'district_name', type: 'TEXT'},
      {name: 'state_fips', type: 'CHAR(2)'},
    ],
  },
  {
    name: 'district_finances',
    kind: 'FACT',
    accent: C.indigo,
    x: 700,
    y: 56,
    w: 380,
    cols: [
      {name: 'leaid', type: 'BIGINT', key: 'FK'},
      {name: 'fiscal_year', type: 'SMALLINT'},
      {name: 'fall_membership', type: 'INTEGER'},
      {name: 'instructional_expenditure', type: 'BIGINT'},
      {name: 'total_expenditure', type: 'BIGINT'},
    ],
  },
  {
    name: 'district_assessments',
    kind: 'FACT',
    accent: C.coral,
    x: 700,
    y: 434,
    w: 380,
    cols: [
      {name: 'leaid', type: 'BIGINT', key: 'FK'},
      {name: 'school_year', type: 'SMALLINT'},
      {name: 'subject', type: 'TEXT'},
      {name: 'proficiency_rate', type: 'NUMERIC'},
      {name: 'is_suppressed', type: 'BOOLEAN'},
    ],
  },
];

const tableHeight = (t: Table) => HEADER_H + t.cols.length * ROW_H + FOOTER_PAD;

/**
 * The 3NF schema drawn in code rather than tilted as a PNG: stays crisp at any
 * zoom, inherits the palette, and the connector lines can animate themselves.
 */
export const ErDiagram: React.FC<{width?: number; height?: number}> = ({
  width = 1180,
  height = 760,
}) => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const parent = TABLES[0];
  const px = parent.x + parent.w;
  const py = parent.y + tableHeight(parent) / 2;

  const drawProgress = ramp(frame, 66, 116);

  return (
    <div style={{position: 'relative', width, height}}>
      {/* Connectors sit under the cards */}
      <svg
        width={width}
        height={height}
        style={{position: 'absolute', inset: 0, overflow: 'visible'}}
      >
        <defs>
          <linearGradient id="rel-cyan" x1="0" y1="0" x2="1" y2="0">
            <stop offset="0%" stopColor={hexA(C.cyan, 0.85)} />
            <stop offset="100%" stopColor={hexA(C.cyan, 0.25)} />
          </linearGradient>
        </defs>
        {TABLES.slice(1).map((t) => {
          const ty = t.y + tableHeight(t) / 2;
          const d = `M ${px} ${py} C ${px + 180} ${py}, ${t.x - 180} ${ty}, ${t.x} ${ty}`;
          return (
            <g key={t.name}>
              <path
                d={d}
                fill="none"
                stroke="url(#rel-cyan)"
                strokeWidth={2}
                pathLength={1}
                strokeDasharray={1}
                strokeDashoffset={1 - drawProgress}
                style={{filter: `drop-shadow(0 0 8px ${hexA(C.cyan, 0.55)})`}}
              />
              <circle
                cx={px}
                cy={py}
                r={5}
                fill={C.cyan}
                opacity={drawProgress}
                style={{filter: `drop-shadow(0 0 10px ${C.cyan})`}}
              />
              <circle
                cx={t.x}
                cy={ty}
                r={5}
                fill={t.accent}
                opacity={drawProgress}
                style={{filter: `drop-shadow(0 0 10px ${t.accent})`}}
              />
            </g>
          );
        })}
      </svg>

      {TABLES.map((t, i) => {
        const anim = riseIn(frame, fps, 20 + i * 12, 30);
        const h = tableHeight(t);
        return (
          <div
            key={t.name}
            style={{
              position: 'absolute',
              left: t.x,
              top: t.y,
              width: t.w,
              height: h,
              borderRadius: 16,
              background: C.glass,
              border: `1px solid ${hexA(t.accent, 0.45)}`,
              boxShadow: `0 30px 70px -25px ${hexA(t.accent, 0.45)}, inset 0 1px 0 ${hexA(
                '#FFFFFF',
                0.07,
              )}`,
              overflow: 'hidden',
              ...anim,
            }}
          >
            <div
              style={{
                height: HEADER_H,
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'space-between',
                padding: '0 16px',
                background: hexA(t.accent, 0.14),
                borderBottom: `1px solid ${hexA(t.accent, 0.3)}`,
              }}
            >
              <span
                style={{
                  fontFamily: MONO,
                  fontSize: 17,
                  fontWeight: 700,
                  color: C.text,
                  letterSpacing: 0.2,
                }}
              >
                {t.name}
              </span>
              <span
                style={{
                  fontFamily: MONO,
                  fontSize: 9.5,
                  letterSpacing: 1.4,
                  padding: '3px 7px',
                  borderRadius: 5,
                  color: t.accent,
                  border: `1px solid ${hexA(t.accent, 0.45)}`,
                }}
              >
                {t.kind}
              </span>
            </div>

            {t.cols.map((c) => (
              <div
                key={c.name}
                style={{
                  height: ROW_H,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 10,
                  padding: '0 16px',
                  borderBottom: `1px solid ${hexA('#FFFFFF', 0.035)}`,
                }}
              >
                <span
                  style={{
                    fontFamily: MONO,
                    fontSize: 13.5,
                    color: c.key ? C.text : hexA(C.text, 0.82),
                    fontWeight: c.key ? 600 : 400,
                    flex: 1,
                    whiteSpace: 'nowrap',
                    overflow: 'hidden',
                    textOverflow: 'ellipsis',
                  }}
                >
                  {c.name}
                </span>
                {c.key ? (
                  <span
                    style={{
                      fontFamily: MONO,
                      fontSize: 9.5,
                      letterSpacing: 0.9,
                      padding: '2px 6px',
                      borderRadius: 4,
                      color: c.key === 'PK' ? C.gold : C.cyan,
                      background: hexA(c.key === 'PK' ? C.gold : C.cyan, 0.13),
                      border: `1px solid ${hexA(c.key === 'PK' ? C.gold : C.cyan, 0.4)}`,
                    }}
                  >
                    {c.key}
                  </span>
                ) : null}
                <span
                  style={{
                    fontFamily: MONO,
                    fontSize: 11,
                    color: hexA(C.textDim, 0.9),
                    width: 66,
                    textAlign: 'right',
                  }}
                >
                  {c.type}
                </span>
              </div>
            ))}
          </div>
        );
      })}
    </div>
  );
};
