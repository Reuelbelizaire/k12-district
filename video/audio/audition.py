"""Audition reels: candidate voices + music directions.

Writes to video/out/audition/ (NOT public/ — these must not bloat the render
bundle).

  voices.mp3  — 12 candidate voices, same line, level-matched
  music.mp3   — 3 replacement score directions, 12s each

Run:  .\\.venv\\Scripts\\python.exe video\\audio\\audition.py
"""

from __future__ import annotations

import asyncio
import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100
HERE = Path(__file__).resolve().parent
VIDEO_DIR = HERE.parent
OUT_DIR = VIDEO_DIR / "out" / "audition"
WORK = HERE / "_work"
FFMPEG = (
    VIDEO_DIR / "node_modules" / "@remotion" / "compositor-win32-x64-msvc" / "ffmpeg.exe"
)

LINE = "Choose California, and the cards snap to eight hundred forty-one districts."

VOICES: list[tuple[str, str]] = [
    ("en-US-AndrewNeural", "US male · warm, confident — the Copilot narrator"),
    ("en-US-AndrewMultilingualNeural", "US male · same character, newer model"),
    ("en-US-BrianNeural", "US male · casual, approachable"),
    ("en-US-SteffanNeural", "US male · rational, flat"),
    ("en-US-AvaNeural", "US female · expressive, friendly"),
    ("en-US-AvaMultilingualNeural", "US female · same, newer model"),
    ("en-US-EmmaNeural", "US female · clear, conversational"),
    ("en-US-JennyNeural", "US female · considerate, soft"),
    ("en-US-AriaNeural", "US female · confident news anchor"),
    ("en-GB-RyanNeural", "UK male · friendly, modern"),
    ("en-GB-SoniaNeural", "UK female · friendly, modern"),
    ("en-AU-NatashaNeural", "AU female · friendly, upbeat"),
]


# ---------------------------------------------------------------- helpers
def to_wav(mp3: Path, out: Path) -> None:
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-i", str(mp3), "-ac", "1",
         "-ar", str(SR), str(out)],
        check=True,
    )


def load(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(
            np.float32
        ) / 32768.0


def level(x: np.ndarray, rms_db: float = -20.0) -> np.ndarray:
    r = float(np.sqrt(np.mean(x**2))) or 1e-9
    return x / r * (10 ** (rms_db / 20))


def write_wav(x: np.ndarray, path: Path) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def write_mp3(src: Path, dst: Path) -> None:
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-i", str(src), "-codec:a",
         "libmp3lame", "-b:a", "160k", str(dst)],
        check=True,
    )


def gap(sec: float) -> np.ndarray:
    return np.zeros(int(sec * SR), dtype=np.float32)


# ---------------------------------------------------------------- voices
async def _say(voice: str, text: str, out: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(text, voice).save(str(out))


def build_voice_reel() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    reel = [gap(0.3)]
    print("--- voices ---")
    for i, (voice, note) in enumerate(VOICES, start=1):
        mp3 = WORK / f"{voice}.mp3"
        wav = WORK / f"{voice}.wav"
        try:
            asyncio.run(_say(voice, LINE, mp3))
            to_wav(mp3, wav)
        except Exception as exc:  # noqa: BLE001
            print(f"  {voice:<32} SKIPPED ({type(exc).__name__})")
            continue
        clip = level(load(wav))
        print(f"  {i:2d}. {voice:<32} {len(clip)/SR:4.1f}s  {note}")
        reel.append(clip)
        reel.append(gap(0.55))

    full = np.concatenate(reel)
    src = WORK / "voices.wav"
    write_wav(full, src)
    write_mp3(src, OUT_DIR / "voices.mp3")
    print(f"  -> voices.mp3  ({len(full)/SR:.1f}s)")


# ---------------------------------------------------------------- music
def pad(notes: list[float], dur: float, detune: float = 0.45) -> np.ndarray:
    t = np.arange(int(dur * SR), dtype=np.float32) / SR
    seg = np.zeros_like(t)
    for i, f in enumerate(notes):
        for d in (-detune, 0.0, detune):
            seg += (0.30 / (i + 1)) * np.sin(2 * np.pi * (f + d) * t + i).astype(
                np.float32
            )
    n = len(seg)
    a, r = int(0.7 * SR), int(0.9 * SR)
    env = np.ones(n, dtype=np.float32)
    env[:a] = np.linspace(0, 1, a, dtype=np.float32)
    env[-r:] = np.linspace(1, 0, r, dtype=np.float32)
    return seg * env


def sketch_warm_pad() -> np.ndarray:
    """No rhythm at all. Just a slow major-ish pad."""
    a = pad([130.81, 164.81, 196.00, 246.94], 6.0)      # Cmaj7
    b = pad([110.00, 130.81, 164.81, 196.00], 6.0)      # Am7
    return np.concatenate([a, b])


def sketch_soft_pulse() -> np.ndarray:
    """Same pad, plus an 80 BPM heartbeat — no snares, no risers."""
    base = sketch_warm_pad()
    rng = np.random.default_rng(3)
    for k in range(int(12.0 / 0.75)):
        i = int(k * 0.75 * SR)
        dur = int(0.22 * SR)
        if i + dur >= len(base):
            break
        t = np.arange(dur, dtype=np.float32) / SR
        f = 70.0 * np.exp(-7 * t) + 45.0
        kick = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.05)
        base[i:i + dur] += 0.5 * kick.astype(np.float32)
    base += 0.02 * np.convolve(
        rng.standard_normal(len(base)), np.ones(9) / 9, mode="same"
    ).astype(np.float32)
    return base


def sketch_plucks() -> np.ndarray:
    """Celeste-style arpeggio over a quiet pad — friendly, product-demo energy."""
    base = pad([130.81, 196.00, 261.63], 12.0) * 0.7
    notes = [523.25, 659.25, 783.99, 659.25, 523.25, 392.00]
    step = 0.5
    for k in range(int(12.0 / step)):
        f = notes[k % len(notes)]
        i = int(k * step * SR)
        dur = int(1.1 * SR)
        if i + dur >= len(base):
            break
        t = np.arange(dur, dtype=np.float32) / SR
        pl = (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t)) * np.exp(
            -t / 0.28
        )
        base[i:i + dur] += 0.16 * pl.astype(np.float32)
    return base


def build_music_reel() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    reel = [gap(0.4)]
    print("\n--- music directions ---")
    for name, fn, note in [
        ("A-warm-pad", sketch_warm_pad, "no rhythm; soft major pad, calm and neutral"),
        ("B-soft-pulse", sketch_soft_pulse, "quiet 80 BPM heartbeat under the pad"),
        ("C-plucks", sketch_plucks, "celeste arpeggio; friendly product-demo energy"),
    ]:
        seg = level(fn(), -21.0)
        print(f"  {name:<12} {len(seg)/SR:4.1f}s  {note}")
        reel.append(seg)
        reel.append(gap(0.8))

    full = np.concatenate(reel)
    src = WORK / "music.wav"
    write_wav(full, src)
    write_mp3(src, OUT_DIR / "music.mp3")
    print(f"  -> music.mp3  ({len(full)/SR:.1f}s)")


if __name__ == "__main__":
    build_voice_reel()
    build_music_reel()
