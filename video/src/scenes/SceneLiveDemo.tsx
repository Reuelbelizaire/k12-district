import React from 'react';
import {
  AbsoluteFill,
  OffthreadVideo,
  interpolate,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from 'remotion';
import {C, hexA} from '../theme';
import {envelope, ramp, rampDown, springAt} from '../lib/anim';
import {GridBackdrop} from '../components/GridBackdrop';
import {BrowserFrame} from '../components/BrowserFrame';
import {CalloutBanner} from '../components/CalloutBanner';
import {DemoPlaceholder} from '../components/DemoPlaceholder';
import {ACCENT, DEMO_CALLOUTS, DEMO_VIDEO_READY, FPS, SCENES} from '../config';

const {duration} = SCENES.liveDemo;

const FRAME_W = 1560;
const FRAME_H = 878;
const FRAME_LEFT = (1920 - FRAME_W) / 2; // 180
const FRAME_TOP = (1080 - (FRAME_H + 56)) / 2; // ~73

/**
 * Scene 3 — the live observatory.
 *
 * The recording is played at 1.0x. Callout windows are declared in SECONDS OF
 * THE VIDEO (config.DEMO_CALLOUTS) and converted to local frames here, so they
 * stay locked to the action regardless of how the scene is re-timed.
 */
export const SceneLiveDemo: React.FC = () => {
  const frame = useCurrentFrame();
  const {fps} = useVideoConfig();

  const enter = springAt(frame, fps, 0, {damping: 20, stiffness: 95});
  const exit = rampDown(frame, duration - 18, duration);
  const float = Math.sin(frame / 55) * 4;
  const progress = frame / duration;

  return (
    <AbsoluteFill style={{opacity: exit, overflow: 'hidden'}}>
      <GridBackdrop glow={C.indigo} duration={duration} cell={72} drift={0.4} />

      <div
        style={{
          position: 'absolute',
          left: FRAME_LEFT,
          top: FRAME_TOP + float,
          opacity: enter,
          transform: `translateY(${(1 - enter) * 40}px) scale(${0.955 + enter * 0.045})`,
          transformOrigin: 'center center',
          willChange: 'transform, opacity',
        }}
      >
        <BrowserFrame
          width={FRAME_W}
          height={FRAME_H}
          progress={progress}
          url="localhost:8000 · FastAPI + Supabase · Three.js WebGL"
        >
          {DEMO_VIDEO_READY ? (
            <OffthreadVideo
              src={staticFile('demo.mp4')}
              startFrom={0}
              style={{width: '100%', height: '100%', objectFit: 'cover', display: 'block'}}
            />
          ) : (
            <DemoPlaceholder totalFrames={duration} />
          )}
        </BrowserFrame>
      </div>

      {/* Callouts, anchored to video seconds and converted to local frames */}
      {DEMO_CALLOUTS.map((callout) => {
        const startFrame = Math.round(callout.videoAt * FPS);
        const endFrame = startFrame + Math.round(callout.hold * FPS);
        const p = envelope(frame, startFrame, endFrame, 13);

        if (p <= 0.001) {
          return null;
        }

        return (
          <div
            key={callout.title}
            style={{
              position: 'absolute',
              // Bottom-left of the frame: empty on the map beat and clear of the
              // drawer on the subject-split beat. Anchored to the frame's bottom
              // edge so it stays put regardless of banner height.
              left: FRAME_LEFT + 26,
              bottom: 1080 - (FRAME_TOP + FRAME_H + 56) + 24,
              pointerEvents: 'none',
            }}
          >
            <CalloutBanner
              accent={ACCENT[callout.accent]}
              title={callout.title}
              detail={callout.detail}
              progress={p}
            />
          </div>
        );
      })}

      {/* Scene label, top-left over the backdrop */}
      <div
        style={{
          position: 'absolute',
          left: 60,
          top: 44,
          display: 'flex',
          alignItems: 'center',
          gap: 12,
          opacity: ramp(frame, 4, 26) * 0.9,
        }}
      >
        <div
          style={{
            width: 9,
            height: 9,
            borderRadius: '50%',
            background: C.coral,
            boxShadow: `0 0 16px ${C.coral}`,
            opacity: 0.6 + Math.sin(frame / 10) * 0.4,
          }}
        />
        <span
          style={{
            fontFamily: '"Cascadia Mono", Consolas, monospace',
            fontSize: 13,
            letterSpacing: 2.6,
            textTransform: 'uppercase',
            color: hexA(C.coral, 0.95),
          }}
        >
          Live observatory
        </span>
      </div>

      {/* Slow vignette pulse to keep the frame breathing */}
      <AbsoluteFill
        style={{
          pointerEvents: 'none',
          opacity: interpolate(frame, [0, duration], [0, 1], {
            extrapolateLeft: 'clamp',
            extrapolateRight: 'clamp',
          }),
        }}
      />
    </AbsoluteFill>
  );
};
