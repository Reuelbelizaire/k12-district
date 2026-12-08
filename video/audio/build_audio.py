"""Builds the 60s audio bed for out/k12-observatory.mp4.

  1. Voiceover — 13 lines, edge-tts (en-US-BrianNeural), placed at the exact
     composition timecodes.
  2. Score — a single warm pad, synthesised with numpy. No drums, no risers, no
     sub-bass impacts: those read as trailer sound design and were cut
     deliberately. Progression Cmaj7 - Am7 - Fmaj7 - G6 - Cmaj7, equal-power
     crossfades.

Output: video/public/audio/mix.wav (+ .mp3)
"""

from __future__ import annotations

import asyncio
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100
TOTAL = 60.0
N = int(SR * TOTAL)

HERE = Path(__file__).resolve().parent
VIDEO_DIR = HERE.parent
OUT_DIR = VIDEO_DIR / "public" / "audio"
VO_DIR = HERE / "vo"
FFMPEG = (
    VIDEO_DIR
    / "node_modules"
    / "@remotion"
    / "compositor-win32-x64-msvc"
    / "ffmpeg.exe"
)

VOICE = "en-US-BrianNeural"
RATE = "+0%"      # Brian is already the briskest US voice; no speed-up needed
PITCH = "+0Hz"

# FINAL DECISION (v4): voiceover only, no score.
# Rejected after listening: a sustained synth pad reads as a drone/hum, and
# adding synthetic reverb to TTS reads as a cave. The dry read carries it.
SCORE_ENABLED = False

# (anchor_seconds, line) — greedy scheduler below pushes lines later if needed
LINES: list[tuple[float, str]] = [
    (2.0, "Does spending more actually raise test scores?"),
    (4.9, "I pulled sixteen thousand seven hundred ninety districts to find out."),
    (10.4, "Three tables. Third normal form."),
    (13.2, "Federal finance joined to state test scores on a seven-digit district ID."),
    (18.5, "Quartiles and in-state ranks, from Postgres."),
    (22.2, "Live: every district a glowing node on an extruded map."),
    (30.8, "Choose California, and the cards snap to eight hundred forty-one districts."),
    (36.0, "Nine thousand seven hundred sixty dollars per pupil, just over half to classrooms."),
    (41.4, "The cube plots spending against proficiency."),
    (44.6, "Then the same district, math versus reading."),
    (50.4, "The pattern: allocation beats raw total spend."),
    (53.4, "Where the money goes matters more than how much."),
    (57.4, "Full stack on GitHub."),
]


# --------------------------------------------------------------------------
# Voiceover
# --------------------------------------------------------------------------

async def _synth_one(idx: int, text: str) -> Path:
    import edge_tts

    out = VO_DIR / f"vo-{idx:02d}.mp3"
    comm = edge_tts.Communicate(text, VOICE, rate=RATE, pitch=PITCH)
    await comm.save(str(out))
    return out


def synth_voiceover() -> list[Path]:
    VO_DIR.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, (_, text) in enumerate(LINES, start=1):
        mp3 = asyncio.run(_synth_one(i, text))
        wav = VO_DIR / f"vo-{i:02d}.wav"
        subprocess.run(
            [str(FFMPEG), "-v", "error", "-y", "-i", str(mp3),
             "-ac", "1", "-ar", str(SR), str(wav)],
            check=True,
        )
        paths.append(wav)
    return paths


def read_wav_mono(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        raw = w.readframes(w.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


# --------------------------------------------------------------------------
# Score: warm pad only
# --------------------------------------------------------------------------

# (start, end, notes) — Cmaj7, Am7, Fmaj7, G6, Cmaj7
CHORDS: list[tuple[float, float, list[float]]] = [
    (0.0, 12.0, [130.81, 164.81, 196.00, 246.94]),
    (12.0, 24.0, [110.00, 130.81, 164.81, 196.00]),
    (24.0, 36.0, [174.61, 220.00, 261.63, 329.63]),
    (36.0, 48.0, [196.00, 246.94, 293.66, 329.63]),
    (48.0, 60.0, [130.81, 164.81, 196.00, 246.94]),
]


def build_score() -> np.ndarray:
    """Sustained pad, equal-power crossfades, nothing percussive.

    Disabled — kept for reference. Returns silence when SCORE_ENABLED is False.
    """
    if not SCORE_ENABLED:
        return np.zeros(N, dtype=np.float32)

    bed = np.zeros(N, dtype=np.float32)

    for start, end, notes in CHORDS:
        # extend 1s past the segment so neighbours overlap and crossfade
        a = int(start * SR)
        b = min(int((end + 1.0) * SR), N)
        n = b - a
        if n <= 0:
            continue
        tt = np.arange(n, dtype=np.float32) / SR

        seg = np.zeros(n, dtype=np.float32)
        for i, f in enumerate(notes):
            for det in (-0.45, 0.0, 0.45):
                seg += (0.30 / (i + 1)) * np.sin(
                    2 * np.pi * (f + det) * tt + i
                ).astype(np.float32)

        # equal-power fade in/out (sin / cos) keeps level constant across joins
        win = int(1.0 * SR)
        env = np.ones(n, dtype=np.float32)
        if win < n:
            ramp_in = np.sin(np.linspace(0, np.pi / 2, win, dtype=np.float32))
            ramp_out = np.cos(np.linspace(0, np.pi / 2, win, dtype=np.float32))
            env[:win] = ramp_in
            env[-win:] = ramp_out
        bed[a:b] += seg * env

    # gentle global in/out
    fi = int(1.5 * SR)
    bed[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    fo = int(1.5 * SR)
    bed[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)

    return bed


# --------------------------------------------------------------------------
# Mix
# --------------------------------------------------------------------------

def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    print(f"voice: {VOICE}  rate {RATE}  pitch {PITCH}")
    print("synthesising voiceover ...")
    wavs = synth_voiceover()
    clips = [read_wav_mono(w) for w in wavs]
    durations = [len(c) / SR for c in clips]

    starts: list[float] = []
    prev_end = -1.0
    for (anchor, _), dur in zip(LINES, durations):
        s = max(anchor, prev_end + 0.15)
        starts.append(s)
        prev_end = s + dur

    vo = np.zeros(N, dtype=np.float32)
    report = []
    for s, clip, (anchor, text) in zip(starts, clips, LINES):
        i = int(s * SR)
        end = min(i + len(clip), N)
        vo[i:end] += clip[: end - i]
        report.append((s, s + len(clip) / SR, anchor, text))

    peak = float(np.max(np.abs(vo))) or 1.0
    vo = vo / peak * 0.72

    print("\n--- voiceover timing ---")
    for start, end, anchor, text in report:
        drift = start - anchor
        flag = "" if abs(drift) < 0.05 else f"  (drift {drift:+.2f}s)"
        print(f"  {start:5.2f} -> {end:5.2f}  ({end - start:4.2f}s)  {text[:40]}{flag}")
    print(f"  last line ends at {report[-1][1]:.2f}s of 60.00s")
    print(f"  total speech: {sum(e - s for s, e, _, _ in report):.2f}s")
    print(
        f"  effective pace: "
        f"{sum(len(t.split()) for _, t in LINES) / sum(e - s for s, e, _, _ in report):.2f} words/sec"
    )

    print("\nsynthesising pad ...")
    music = build_score()
    music_peak = float(np.max(np.abs(music))) or 1.0
    music = music / music_peak * 0.105

    # duck under speech
    env = np.abs(vo)
    win = int(0.15 * SR)
    env = np.convolve(env, np.ones(win, dtype=np.float32) / win, mode="same")
    env = np.clip(env / (env.max() or 1.0) * 6.0, 0, 1)
    music = music * (1.0 - 0.68 * env)

    left = vo * 0.98 + music * 0.95
    right = vo * 0.98 + music * 1.05
    mix = np.stack([left, right], axis=1)
    peak = float(np.max(np.abs(mix))) or 1.0
    mix = mix / peak * 0.89

    out = OUT_DIR / "mix.wav"
    with wave.open(str(out), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    print(f"\nwrote {out}  ({out.stat().st_size / 1e6:.1f} MB, {TOTAL:.1f}s)")

    mp3 = OUT_DIR / "mix.mp3"
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-i", str(out),
         "-codec:a", "libmp3lame", "-b:a", "192k", str(mp3)],
        check=False,
    )
    if mp3.exists():
        print(f"wrote {mp3}  ({mp3.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
