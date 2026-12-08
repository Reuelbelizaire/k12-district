# Voiceover — FINAL

**Runtime:** 60.0 s · **Word count:** 111 · **Voice:** `en-US-BrianNeural` @ `+0%`, `+0Hz`
**Pace:** 2.47 words/sec (≈148 wpm) · **Last line ends:** 59.27 s
**Music:** none. **Reverb:** none. Both were tried and rejected by ear.

Final file: `out/k12-observatory-FINAL.mp4` (identical audio to
`out/k12-observatory-A-vo-only.mp4`, r = 0.998)

---

## 1. Final timings

| # | In | Out | Dur | Line |
|---|---|---|---|---|
| 1 | `0:02.00` | `0:04.88` | 2.9 | "Does spending more actually raise test scores?" |
| 2 | `0:05.03` | `0:09.16` | 4.1 | "I pulled sixteen thousand seven hundred ninety districts to find out." |
| 3 | `0:10.40` | `0:13.06` | 2.7 | "Three tables. Third normal form." |
| 4 | `0:13.21` | `0:18.11` | 4.9 | "Federal finance joined to state test scores on a seven-digit district ID." |
| 5 | `0:18.50` | `0:21.45` | 3.0 | "Quartiles and in-state ranks, from Postgres." |
| 6 | `0:22.20` | `0:25.90` | 3.7 | "Live: every district a glowing node on an extruded map." |
| 7 | `0:30.80` | `0:35.14` | 4.3 | "Choose California, and the cards snap to eight hundred forty-one districts." |
| 8 | `0:36.00` | `0:40.97` | 5.0 | "Nine thousand seven hundred sixty dollars per pupil, just over half to classrooms." |
| 9 | `0:41.40` | `0:44.02` | 2.6 | "The cube plots spending against proficiency." |
| 10 | `0:44.60` | `0:47.29` | 2.7 | "Then the same district, math versus reading." |
| 11 | `0:50.40` | `0:53.66` | 3.3 | "The pattern: allocation beats raw total spend." |
| 12 | `0:53.81` | `0:56.50` | 2.7 | "Where the money goes matters more than how much." |
| 13 | `0:57.40` | `0:59.27` | 1.9 | "Full stack on GitHub." |

Silence: `0:00–0:02`, `0:25.9–0:30.8`, `0:47.3–0:50.4`, `0:59.3–1:00`.

---

## 2. What was rejected, and why

Worth keeping, because each one sounded fine on paper and failed on playback.

| Attempt | Problem heard |
|---|---|
| Christopher @ −4% | read like a local news anchor |
| Sub-drone + risers + impacts | "Alien vs Predator" trailer sound |
| Christopher @ +8% | still the newsreader register |
| Warm pad (Cmaj7→Am7→Fmaj7→G6) | **hum** — four pure sines held 12 s, no harmonics (−47 dB above 2 kHz). A sustained tone is a drone, not music. |
| Sparse celeste plucks | still read as echoey |
| Andrew / Emma @ −10% + polish | **cave** — 0.45 s synthetic room at 10% wet |
| Brian @ +0%, dry, no music | **accepted** |

**Lessons that are now baked into the code:**
- Never add synthetic reverb to TTS for this kind of piece. Dry reads as present; room reads as a cave.
- Never hold a sine chord as "ambient music." Without harmonics and motion it is a test tone.
- If music is wanted later, it must be **transient-based** (notes that decay to zero) so there is no
  narrow-band tone to perceive as hum.

---

## 3. Rebuilding

```bash
.\.venv\Scripts\python.exe video\audio\build_audio.py   # VO -> public/audio/mix.mp3
cd video && npm run render                              # -> out/k12-observatory.mp4
```

`SCORE_ENABLED = False` in `build_audio.py` is the switch that keeps the score
silent. The `CHORDS` table is still there for reference.

**Audio-only iteration does not need a re-render:**

```bash
.\.venv\Scripts\python.exe video\audio\remix.py        # re-muxes audio, copies video
```

That runs in ~20 s instead of ~15 min because the video stream is copied, not
re-encoded.

Other scripts kept for reference:
- `audio/audition.py` — 12-voice + 3-music audition reels
- `audio/audition_teacher.py` — 9 voices at teacher pace
- `audio/polish.py` — pause-tightening + room (the "cave" — do not use)

---

## 4. Editorial guardrails

Strictly correlational — "the pattern", "matters more", no "causes", no "proves".
No cross-state proficiency comparison (Florida's 51.8% and California's 39.0%
measure different cut scores). `$9,760` is *instructional* expenditure per pupil,
paired with the classroom-share figure the app actually computes.

Voice strategy note, borrowed from a peer's project that works well: the narrator
stays measured and explanatory while the **edit** carries the energy. An excited
voice over a data walkthrough sounds like an advert.
