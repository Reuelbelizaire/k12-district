import React from 'react';
import {AbsoluteFill} from 'remotion';
import {C, hexA} from '../theme';

/**
 * Static finishing pass: vignette + very faint scanlines. Cheap to render
 * (no SVG filters, no per-frame noise) and keeps the blacks from looking flat.
 */
export const Overlays: React.FC<{scanlines?: boolean}> = ({scanlines = true}) => {
  return (
    <>
      <AbsoluteFill
        style={{
          background: `radial-gradient(ellipse 70% 60% at 50% 45%, transparent 40%, ${hexA(
            '#000000',
            0.55,
          )} 100%)`,
          pointerEvents: 'none',
        }}
      />
      {scanlines ? (
        <AbsoluteFill
          style={{
            backgroundImage: `repeating-linear-gradient(to bottom, ${hexA(
              '#FFFFFF',
              0.014,
            )} 0px, ${hexA('#FFFFFF', 0.014)} 1px, transparent 1px, transparent 3px)`,
            pointerEvents: 'none',
          }}
        />
      ) : null}
      <AbsoluteFill
        style={{
          border: `1px solid ${hexA(C.cyan, 0.06)}`,
          pointerEvents: 'none',
        }}
      />
    </>
  );
};
