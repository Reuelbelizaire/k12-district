import {Easing, interpolate, spring} from 'remotion';

export type SpringOpts = {
  damping?: number;
  stiffness?: number;
  mass?: number;
  overshootClamping?: boolean;
};

/** Snappy default from the brief. */
export const SNAPPY: SpringOpts = {damping: 14, stiffness: 120, mass: 1};
/** Softer settle for large surfaces (cards, browser frame). */
export const SOFTER: SpringOpts = {damping: 22, stiffness: 90, mass: 1};
/** For counters and anything that must never overshoot. */
export const MONOTONIC: SpringOpts = {
  damping: 200,
  stiffness: 70,
  mass: 1,
  overshootClamping: true,
};

/**
 * Spring value at `frame`, offset by `delay` frames. Negative local frames are
 * clamped so a delayed element simply sits at 0 until its turn.
 */
export const springAt = (
  frame: number,
  fps: number,
  delay = 0,
  opts: SpringOpts = SNAPPY,
): number =>
  spring({
    frame: Math.max(0, frame - delay),
    fps,
    config: opts,
  });

const clampBoth = {
  extrapolateLeft: 'clamp',
  extrapolateRight: 'clamp',
} as const;

/** 0 -> 1 ramp. */
export const ramp = (frame: number, start: number, end: number, ease = Easing.out(Easing.cubic)) =>
  interpolate(frame, [start, end], [0, 1], {...clampBoth, easing: ease});

/** 1 -> 0 ramp, useful for scene tails. */
export const rampDown = (frame: number, start: number, end: number) =>
  interpolate(frame, [start, end], [1, 0], {...clampBoth, easing: Easing.in(Easing.cubic)});

/** Symmetric in-then-out envelope, for one-shot callouts. */
export const envelope = (frame: number, start: number, end: number, edge = 12) =>
  interpolate(
    frame,
    [start, start + edge, end - edge, end],
    [0, 1, 1, 0],
    {...clampBoth, easing: Easing.inOut(Easing.quad)},
  );

/** Standard entrance transform: rise, fade, unblur. */
export const riseIn = (frame: number, fps: number, delay = 0, distance = 36) => {
  const s = springAt(frame, fps, delay, SNAPPY);
  return {
    opacity: s,
    transform: `translateY(${(1 - s) * distance}px)`,
    filter: `blur(${(1 - s) * 6}px)`,
  };
};
