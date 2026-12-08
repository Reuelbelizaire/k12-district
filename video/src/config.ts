/**
 * Single source of truth for the composition: frame budget, verified data,
 * and the recording contract that public/demo.mp4 must satisfy.
 */

export const WIDTH = 1920;
export const HEIGHT = 1080;
export const FPS = 30;
export const TOTAL_FRAMES = 1800; // 60.0s

/**
 * Scene windows. These are exact and non-overlapping so the 1800-frame budget
 * never drifts. Transitions are fades *inside* each scene, not overlaps.
 */
export const SCENES = {
  hook: {from: 0, duration: 300}, // 0:00.0 – 0:10.0
  architecture: {from: 300, duration: 360}, // 0:10.0 – 0:22.0
  liveDemo: {from: 660, duration: 840}, // 0:22.0 – 0:50.0
  outro: {from: 1500, duration: 300}, // 0:50.0 – 1:00.0
} as const;

/**
 * Asset switches. Flip these to true as you drop files into video/public/.
 *
 *   demo.mp4          -> DEMO_VIDEO_READY
 *   er_diagram.png    -> USE_ER_PNG (optional; Scene 2 draws the schema in code
 *                        by default because a screenshot pixelates when tilted)
 *   soundtrack.mp3    -> AUDIO_READY
 */
export const DEMO_VIDEO_READY = true;
export const USE_ER_PNG = false;
export const AUDIO_READY = true;
/** Pre-mixed VO + score, built by video/audio/build_audio.py. */
export const AUDIO_FILE = 'audio/mix.mp3';

/**
 * VERIFIED against clean_*.csv (see README "Where these numbers come from").
 * All district-level figures use the app's own default filter,
 * fall_membership >= 500, which is what the live KPI ribbon reports.
 *
 * To re-target the demo at another state, change `state` below — the Scene 1
 * card, the Scene 3 callout and the Scene 4 stat block all read from it.
 * California: 1,670 districts in the dataset, 841 passing the 500-membership
 * filter. (Florida for comparison: 73 exist / 67 active, $6,383, 50.5%, 51.8%.)
 */
export const DATA = {
  matchedDistricts: 16790, // 49 states + DC, finance ∩ (math ∪ ELA)
  nationalActiveDistricts: 10337, // app-reported: default /api/observatory payload, 48 states
  state: {
    name: 'California',
    abbr: 'CA',
    districts: 841,
    perPupilInstructional: 9760, // $
    classroomSharePct: 52.2,
    proficiencyPct: 39.0,
  },
  roiFormula: 'avg_proficiency / per_pupil_instructional * 1000',
} as const;

/**
 * THE RECORDING CONTRACT.
 *
 * Record ONE pass at 1920x1080 / 30fps that is exactly 28.0 seconds long and
 * hits these marks. Scene 3 then plays it at 1.0x with no speed ramping.
 *
 * Pointer tip: hold still ~0.5s before each click so the cut lands on the
 * action instead of mid-drag.
 */
export const RECORDING = {
  durationSeconds: 28,
  width: 1920,
  height: 1080,
  fps: 30,
  beats: [
    {
      at: 0.0,
      seconds: 8,
      label: 'National 3D map — Play Demo Orbit',
      detail: 'Let the camera glide across the extruded states. No clicks.',
    },
    {
      at: 8.0,
      seconds: 7,
      label: 'Select CA — fly-in + TOP ROI beacon',
      detail: `KPI cards settle on ${DATA.state.districts} districts / $${
        DATA.state.perPupilInstructional.toLocaleString('en-US')
      } / ${DATA.state.classroomSharePct}% / ${DATA.state.proficiencyPct}%.`,
    },
    {
      at: 15.0,
      seconds: 7,
      label: '3D ROI Scatter Cube morph',
      detail: 'States dissolve into the district coordinate cloud.',
    },
    {
      at: 22.0,
      seconds: 6,
      label: 'Math vs. ELA — SQL drawer',
      detail: 'Slide open the subject-split query drawer over the 3D scene.',
    },
  ],
} as const;

/**
 * Spotlight callouts, anchored to SECONDS OF THE RECORDED VIDEO (not to
 * composition time). Scene 3 converts them to local frames automatically, so
 * they stay locked to the action even if you re-time a beat.
 */
export const DEMO_CALLOUTS = [
  {
    videoAt: 0.8,
    hold: 4.2,
    accent: 'cyan',
    title: 'Real-Time FastAPI + Supabase Telemetry',
    detail: 'Cached district snapshot served over a strict-JSON API',
  },
  {
    videoAt: 8.6,
    hold: 5.0,
    accent: 'indigo',
    title: '3D Extruded States',
    detail: `Height = $/Pupil · Color = Proficiency · ${DATA.state.districts} ${DATA.state.abbr} districts live`,
  },
  {
    // Retimed from the 15.6s storyboard mark. In the captured take the cube
    // button is actually clicked at ~17.5s and the morph settles by ~19s, so
    // this banner now lands WITH the visual instead of 2.5s ahead of it.
    videoAt: 18.2,
    hold: 4.0,
    accent: 'gold',
    title: '3D ROI Scatter Cube',
    detail: 'Every district as a point: spending × proficiency × enrollment',
  },
  {
    videoAt: 22.4,
    hold: 5.0,
    accent: 'coral',
    title: 'Math vs. ELA SQL Splits',
    detail: 'NTILE(4) + DENSE_RANK() · subject-level ROI from /api/subjects',
  },
] as const;

export const GITHUB = 'github.com/Reuelbelizaire/k12-district';
export const TECH = ['Python', 'FastAPI', 'PostgreSQL', 'Three.js', 'SQL'] as const;

export const ACCENT: Record<string, string> = {
  cyan: '#38BDF8',
  indigo: '#818CF8',
  gold: '#FACC15',
  coral: '#F43F5E',
};
