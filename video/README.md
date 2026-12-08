# K-12 Observatory — 60s Remotion sizzle video

Programmatic video for the **K-12 3D Spatial Education Observatory**. 1920×1080,
30 fps, 1800 frames (60.0 s), four scenes, no external motion-graphics tooling.

---

## Quick start

```bash
cd video
npm run dev          # Remotion Studio at http://localhost:3000
npm run render       # -> out/k12-observatory.mp4
npm run still        # -> out/still.png (frame 90)
npm run typecheck
```

First render downloads Chrome Headless Shell (~150 MB) into
`video/node_modules/.remotion/`. System ffmpeg is **not** required — Remotion
bundles its own.

---

## The recording contract

Scene 3 plays `public/demo.mp4` at **1.0× speed**. That means the capture must be
**exactly 28.0 seconds** and hit these marks, or the callouts will drift off the
action they describe.

| Time | Beat | What to do |
|---|---|---|
| `0:00–0:08` | National 3D map | Let **Play Demo Orbit** glide across the extruded states. No clicks. |
| `0:08–0:15` | Select CA | Click **CA** → fly-in, district nodes, **★ TOP ROI** beacon. KPI cards settle on `841` / `$9,760` / `52.2%` / `39.0%`. |
| `0:15–0:22` | 3D ROI Scatter Cube | Switch to the cube so the states dissolve into the district cloud. |
| `0:22–0:28` | Math vs. ELA | Slide the subject-split SQL drawer open over the 3D scene. |

**Recording setup:** 1920×1080, 30 fps, OBS or Win+Alt+R. Hide browser chrome /
bookmarks bar so the app fills the frame. **Hold still ~0.5 s before each click**
— the cut then lands on the action instead of mid-drag.

Then:

1. Save the file as `video/public/demo.mp4`
2. Set `DEMO_VIDEO_READY = true` in `src/config.ts`

Until you do, Scene 3 renders an animated slate that walks through the same
four beats in sync — you can play the composition while you shoot the capture.

---

## Where the numbers come from

Every figure on screen was computed from `clean_*.csv` using the app's own
default filter, `fall_membership >= 500` (the same filter the live KPI ribbon
applies). Reproduce with pandas:

| On screen | Value | Basis |
|---|---|---|
| U.S. School Districts | `16,790` | matched cohort, finance ∩ (math ∪ ELA), 49 states + DC |
| Active districts (national) | `10,337` | app-reported default `/api/observatory` payload (48 states) |
| CA districts | `841` | CA, `fall_membership >= 500` (1,670 exist in the dataset) |
| CA $/pupil instructional | `$9,760` | mean `instructional_expenditure / fall_membership` |
| Classroom budget share | `52.2%` | mean `instructional_expenditure / total_expenditure` |
| Avg combined proficiency | `39.0%` | mean of math + ELA `proficiency_rate` |

The demo is **California-targeted** (`DATA.state` in `src/config.ts`). For
reference, the same filter on Florida gives only `67` districts (73 exist) /
`$6,383` / `50.5%` / `51.8%` — viable, but the district starfield and the
scatter cube get very sparse. Swap `DATA.state` to re-target another state — but
re-derive the numbers, don't retype them.

> **Note:** an earlier draft of this storyboard used `7,726+` districts. That
> number does not reproduce under any filter of the current CSVs and was
> replaced with the verified `16,790`. Don't reintroduce it.

> **Do not compare proficiency across states.** FL's `51.8%` and CA's `39.0%` are
> **not** comparable — each state sets its own cut score for "proficient", so the
> two percentages measure different bars. Use these figures to describe one
> state's internal ROI spread, never to rank one state against another. The app
> makes the same caveat in its own copy.

---

## Layout of the project

```
video/
├─ remotion.config.ts        render defaults (jpeg frames, yuv420p, swangle)
├─ public/                   demo.mp4 · er_diagram.png · soundtrack.mp3
└─ src/
   ├─ Root.tsx               registers <Composition id="K12Observatory">
   ├─ MainVideo.tsx          the four <Sequence> windows + global overlays
   ├─ config.ts              ★ frame budget, verified data, recording contract
   ├─ theme.ts               palette, fonts, glass recipe
   ├─ lib/anim.ts            spring/ramp helpers (snappy + monotonic presets)
   ├─ components/            GridBackdrop, GlassPanel, KpiCard, BrowserFrame,
   │                         CalloutBanner, Caption, ErDiagram, DemoPlaceholder…
   └─ scenes/
      ├─ SceneHook.tsx          0:00–0:10
      ├─ SceneArchitecture.tsx  0:10–0:22
      ├─ SceneLiveDemo.tsx      0:22–0:50
      └─ SceneOutro.tsx         0:50–1:00
```

### Scene windows

Hard-coded in `src/config.ts` and **non-overlapping**, so the 1800-frame runtime
can never drift. Scene-to-scene continuity comes from each scene's own fade-out
plus the shared backdrop — not from overlapping transitions.

| Scene | Frames | Time |
|---|---|---|
| Hook | `0–300` | 0:00–0:10 |
| Architecture | `300–660` | 0:10–0:22 |
| Live demo | `660–1500` | 0:22–0:50 |
| Outro | `1500–1800` | 0:50–1:00 |

---

## Re-timing things

Everything tunable lives in `src/config.ts`:

- **`SCENES`** — frame windows. If you change a duration, keep the total at 1800
  or update `TOTAL_FRAMES` too.
- **`DEMO_CALLOUTS`** — anchored to **seconds of the recorded video**, not
  composition time. `SceneLiveDemo` converts them to local frames, so callouts
  stay locked to the action when you re-time a beat or trim the clip.
- **`RECORDING`** — the shot list. Also what the on-screen slate renders.

The three accent flags at the top of the file:

| Flag | Effect |
|---|---|
| `DEMO_VIDEO_READY` | `false` → animated recording slate; `true` → plays `demo.mp4` |
| `USE_ER_PNG` | `true` → tilts `public/er_diagram.png` instead of the coded diagram |
| `AUDIO_READY` | `true` → plays `public/soundtrack.mp3` |

### Audio

There is **no audio track yet** — the composition is silent by design until you
add one. Drop a track at `public/soundtrack.mp3` and flip `AUDIO_READY`. For a
60 s cut, aim for a single track with a hit near 0:22 (scene 3 entrance) and a
final resolve around 0:52.

### Fonts

The theme uses a system stack (`Segoe UI Variable` / `Cascadia Mono`) so renders
never block on a network font fetch. To upgrade to Inter + JetBrains Mono:

```bash
npm i @remotion/google-fonts
```

```ts
import {loadFont} from '@remotion/google-fonts/Inter';
loadFont(); // then point SANS in src/theme.ts at the returned family
```

---

## Troubleshooting

**`EPERM: operation not permitted` during `npm install`**
npm's cache lives outside this project, which can be read-only. Redirect it:

```bash
npm install --cache ./.npm-cache
```

**`spawn EPERM` or `Error opening output file ... react-motion-render*`**
Remotion needs to spawn headless Chrome and write to a temp dir. If those are
confined, point its temp at the project:

```powershell
$env:TEMP = "$PWD\.render-tmp"; $env:TMP = $env:TEMP
npm run render
```

**Video looks squashed or cropped in Scene 3**
`BrowserFrame` renders the video into `1560×878` (16:9 within a rounding error)
with `objectFit: cover`, so a native 1920×1080 capture fills it exactly. A
non-16:9 capture will crop — re-capture at 1920×1080.

**Callouts fire on the wrong moment**
They are tied to video seconds. Check the capture is exactly 28.0 s
(`ffprobe demo.mp4`), then adjust `DEMO_CALLOUTS[].videoAt` — not the composition
frame numbers.
