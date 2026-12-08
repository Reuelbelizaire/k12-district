/**
 * Deep Space Obsidian theme.
 *
 * Font stack is deliberately system-local (Segoe UI Variable / Cascadia Mono on
 * Windows) so a render never blocks on a network font fetch. To upgrade to
 * Inter + JetBrains Mono, add @remotion/google-fonts and swap SANS / MONO —
 * see README.md.
 */

import type {CSSProperties} from 'react';

export const C = {
  obsidian: '#030712',
  obsidianRaised: '#0A1120',
  glass: 'rgba(15, 23, 42, 0.78)',
  glassSolid: 'rgba(15, 23, 42, 0.92)',
  glassBorder: 'rgba(56, 189, 248, 0.35)',
  glassBorderStrong: 'rgba(56, 189, 248, 0.65)',
  cyan: '#38BDF8',
  cyanBright: '#7DD3FC',
  indigo: '#818CF8',
  coral: '#F43F5E',
  gold: '#FACC15',
  text: '#E2E8F0',
  textDim: '#94A3B8',
  textFaint: '#64748B',
} as const;

export const SANS =
  '"Segoe UI Variable Display", "Segoe UI", system-ui, -apple-system, "Helvetica Neue", Arial, sans-serif';

export const MONO = '"Cascadia Mono", "Cascadia Code", Consolas, ui-monospace, "SF Mono", monospace';

/** #RRGGBB -> rgba(r, g, b, alpha). */
export const hexA = (hex: string, alpha: number): string => {
  const h = hex.replace('#', '');
  const r = parseInt(h.slice(0, 2), 16);
  const g = parseInt(h.slice(2, 4), 16);
  const b = parseInt(h.slice(4, 6), 16);
  return `rgba(${r}, ${g}, ${b}, ${alpha})`;
};

/** The frosted-glass panel recipe used across every card in the video. */
export const glassStyle = (accent: string = C.cyan): CSSProperties => ({
  background: C.glass,
  backdropFilter: 'blur(18px) saturate(140%)',
  WebkitBackdropFilter: 'blur(18px) saturate(140%)',
  border: `1px solid ${hexA(accent, 0.35)}`,
  borderRadius: 20,
  boxShadow: `0 24px 80px -20px ${hexA(accent, 0.35)}, inset 0 1px 0 ${hexA('#FFFFFF', 0.06)}`,
});
