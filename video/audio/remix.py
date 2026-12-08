"""Re-mixes the audio and swaps it into the existing MP4 with -c:v copy.

No video re-encode: the render took 15 minutes, audio iteration takes seconds.

Produces two candidates:
  A  — voiceover only, no music at all
  B  — voiceover + sparse celeste plucks (transient decays, cannot drone)

Run:  \\.\\.venv\\Scripts\\python.exe video\\audio\\remix.py
"""

from __future__ import annotations

import subprocess
import wave
from pathlib import Path

import numpy as np

SR = 44100
TOTAL = 60.0
N = int(SR * TOTAL)

HERE = Path(__file__).resolve().parent
VIDEO_DIR = HERE.parent
VO_DIR = HERE / "vo"
OUT_AUDIO = VIDEO_DIR / "public" / "audio"
OUT_VIDEO = VIDEO_DIR / "out"
FFMPEG = (
    VIDEO_DIR / "node_modules" / "@remotion" / "compositor-win32-x64-msvc" / "ffmpeg.exe"
)
MASTER = OUT_VIDEO / "k12-observatory-final.mp4"

# anchors must match build_audio.py
ANCHORS = [2.0, 4.9, 10.4, 13.2, 18.5, 22.2, 30.8, 36.0, 41.4, 44.6, 50.4, 53.4, 57.4]


def rd(p: Path) -> np.ndarray:
    with wave.open(str(p), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(
            np.float32
        ) / 32768.0


def wr(x: np.ndarray, p: Path, stereo: bool = False) -> None:
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2 if stereo else 1)
        w.setsampwidth(2)
        w.setframerate(SR)
        data = np.stack([x, x], axis=1) if stereo else x
        w.writeframes((np.clip(data, -1, 1) * 32767).astype(np.int16).tobytes())


def build_vo() -> np.ndarray:
    clips = [rd(VO_DIR / f"vo-{i:02d}.wav") for i in range(1, 14)]
    vo = np.zeros(N, dtype=np.float32)
    prev_end = -1.0
    for anchor, clip in zip(ANCHORS, clips):
        dur = len(clip) / SR
        start = max(anchor, prev_end + 0.15)
        i = int(start * SR)
        end = min(i + len(clip), N)
        vo[i:end] += clip[: end - i]
        prev_end = start + dur
    peak = float(np.max(np.abs(vo))) or 1.0
    return vo / peak * 0.72


# ------------------------------------------------------------------ textures
def silence() -> np.ndarray:
    return np.zeros(N, dtype=np.float32)


def plucks() -> np.ndarray:
    """Sparse celeste arpeggio. Every note decays to nothing — no sustain, so
    there is no narrow-band tone for the ear to lock onto as a hum."""
    bed = np.zeros(N, dtype=np.float32)
    notes = [523.25, 659.25, 783.99, 659.25, 987.77, 783.99, 659.25, 587.33]
    step = 0.85
    k = 0
    t_pos = 0.4
    while t_pos < TOTAL - 1.0:
        f = notes[k % len(notes)]
        i = int(t_pos * SR)
        dur = int(1.4 * SR)
        n = min(dur, N - i)
        if n > 0:
            tt = np.arange(n, dtype=np.float32) / SR
            env = np.exp(-tt / 0.30)
            tone = (
                np.sin(2 * np.pi * f * tt)
                + 0.30 * np.sin(2 * np.pi * 2 * f * tt)
                + 0.12 * np.sin(2 * np.pi * 3 * f * tt)
            )
            bed[i:i + n] += (0.20 * tone * env).astype(np.float32)
        k += 1
        t_pos += step
    return bed


def mix(vo: np.ndarray, music: np.ndarray) -> np.ndarray:
    if np.any(music):
        mp = float(np.max(np.abs(music))) or 1.0
        music = music / mp * 0.085
        env = np.abs(vo)
        win = int(0.15 * SR)
        env = np.convolve(env, np.ones(win, dtype=np.float32) / win, mode="same")
        env = np.clip(env / (env.max() or 1.0) * 6.0, 0, 1)
        music = music * (1.0 - 0.70 * env)

    out = np.stack([vo * 0.98 + music * 0.95, vo * 0.98 + music * 1.05], axis=1)
    peak = float(np.max(np.abs(out))) or 1.0
    return out / peak * 0.89


def mux(audio_wav: Path, out_mp4: Path) -> None:
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y",
         "-i", str(MASTER),
         "-i", str(audio_wav),
         "-map", "0:v:0", "-map", "1:a:0",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
         "-movflags", "+faststart", "-shortest", str(out_mp4)],
        check=True,
    )


def main() -> None:
    vo = build_vo()
    for tag, texture in [("A-vo-only", silence), ("B-plucks", plucks)]:
        music = texture()
        m = mix(vo, music)
        wav = OUT_AUDIO / f"mix-{tag}.wav"
        wr(np.clip(m[:, 0], -1, 1), wav, stereo=True)
        # stereo properly
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes((np.clip(m, -1, 1) * 32767).astype(np.int16).tobytes())

        mp4 = OUT_VIDEO / f"k12-observatory-{tag}.mp4"
        mux(wav, mp4)
        print(f"{tag:12s} -> {mp4.name}  ({mp4.stat().st_size/1e6:.2f} MB)")


if __name__ == "__main__":
    main()
