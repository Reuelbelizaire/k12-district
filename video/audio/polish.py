"""Voice polish: makes edge-tts output sound read rather than stitched.

Four defects, four fixes — all applied per line, before scheduling:

  1. Hard sentence stops     -> internal silences >380 ms are compressed to 200 ms
  2. Clipped onsets/offsets  -> 12 ms raised-cosine fades
  3. Digital-flat tone       -> synthetic short room (convolution), 10% wet
  4. Uneven level            -> high-pass 90 Hz + gentle compression + limiter

Writes an A/B demo and two full video candidates (video stream copied, not
re-encoded).  Run:  .\\.venv\\Scripts\\python.exe video\\audio\\polish.py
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
WORK = HERE / "polish_work"
OUT_VIDEO = VIDEO_DIR / "out"
AUDIO = VIDEO_DIR / "public" / "audio"
FFMPEG = (
    VIDEO_DIR / "node_modules" / "@remotion" / "compositor-win32-x64-msvc" / "ffmpeg.exe"
)
MASTER = OUT_VIDEO / "k12-observatory-final.mp4"

RATE = "-10%"
PITCH = "+0Hz"

ANCHORS = [2.0, 4.9, 10.4, 13.2, 18.5, 22.2, 30.8, 36.0, 41.4, 44.6, 50.4, 53.4, 57.4]
LINES = [
    "Does spending more actually raise test scores?",
    "I pulled sixteen thousand seven hundred ninety districts to find out.",
    "Three tables. Third normal form.",
    "Federal finance joined to state test scores on a seven-digit district ID.",
    "Quartiles and in-state ranks, from Postgres.",
    "Live: every district a glowing node on an extruded map.",
    "Choose California, and the cards snap to eight hundred forty-one districts.",
    "Nine thousand seven hundred sixty dollars per pupil, just over half to classrooms.",
    "The cube plots spending against proficiency.",
    "Then the same district, math versus reading.",
    "The pattern: allocation beats raw total spend.",
    "Where the money goes matters more than how much.",
    "Full stack on GitHub.",
]


# ------------------------------------------------------------------ dsp bits
def hpf(x: np.ndarray, cutoff: float = 90.0) -> np.ndarray:
    spec = np.fft.rfft(x)
    fr = np.fft.rfftfreq(len(x), 1 / SR)
    mask = np.clip((fr - cutoff * 0.6) / (cutoff * 0.8), 0, 1)
    return np.fft.irfft(spec * mask, n=len(x)).astype(np.float32)


def room_ir(seconds: float = 0.45, seed: int = 11) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(seconds * SR)
    t = np.arange(n, dtype=np.float32) / SR
    ir = rng.standard_normal(n).astype(np.float32) * np.exp(-t / 0.13)
    # soften the top end so it reads as a room, not a plate
    spec = np.fft.rfft(ir)
    fr = np.fft.rfftfreq(n, 1 / SR)
    spec *= np.clip((3500 - fr) / 3500, 0, 1)
    ir = np.fft.irfft(spec, n=n).astype(np.float32)
    return ir / (np.max(np.abs(ir)) or 1.0)


def tighten(x: np.ndarray, thr_ratio: float = 0.03, max_gap: float = 0.38,
            keep: float = 0.20) -> np.ndarray:
    """Compress internal silences longer than max_gap down to `keep` seconds."""
    env = np.abs(x)
    thr = thr_ratio * (np.max(env) or 1.0)
    voiced = env > thr
    out = []
    i = 0
    n = len(x)
    while i < n:
        if voiced[i]:
            out.append(x[i:i + 1])
            i += 1
        else:
            j = i
            while j < n and not voiced[j]:
                j += 1
            run = j - i
            limit = int(max_gap * SR)
            if run > limit:
                keep_n = int(keep * SR)
                out.append(x[i:i + keep_n // 2])
                out.append(x[j - keep_n // 2:j])
            else:
                out.append(x[i:j])
            i = j
    return np.concatenate(out) if out else x


def compress(x: np.ndarray, thr_db: float = -22.0, ratio: float = 3.0) -> np.ndarray:
    win = int(0.04 * SR)
    env = np.convolve(np.abs(x), np.ones(win, dtype=np.float32) / win, mode="same")
    env = np.maximum(env, 1e-6)
    thr = 10 ** (thr_db / 20)
    gain = np.ones_like(env)
    over = env > thr
    gain[over] = (thr + (env[over] - thr) / ratio) / env[over]
    return (x * gain).astype(np.float32)


def fades(x: np.ndarray, ms: float = 12.0) -> np.ndarray:
    n = int(ms / 1000 * SR)
    if n * 2 >= len(x):
        return x
    y = x.copy()
    ramp = np.sin(np.linspace(0, np.pi / 2, n, dtype=np.float32)) ** 2
    y[:n] *= ramp
    y[-n:] *= ramp[::-1]
    return y


def polish(x: np.ndarray, ir: np.ndarray, wet: float = 0.10) -> np.ndarray:
    x = hpf(x)
    x = tighten(x)
    x = fades(x)
    # convolution reverb
    n = len(x) + len(ir) - 1
    nfft = 1 << (n - 1).bit_length()
    wet_sig = np.fft.irfft(
        np.fft.rfft(x, nfft) * np.fft.rfft(ir, nfft), n=nfft
    )[: len(x)].astype(np.float32)
    x = x + wet * wet_sig[: len(x)]
    x = compress(x)
    return fades(x, 20.0)


# ------------------------------------------------------------------ pipeline
async def say(voice: str, text: str, out: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(text, voice, rate=RATE, pitch=PITCH).save(str(out))


def synth_line(voice: str, idx: int, text: str) -> np.ndarray:
    mp3 = WORK / f"{voice}-{idx:02d}.mp3"
    wav = WORK / f"{voice}-{idx:02d}.wav"
    asyncio.run(say(voice, text, mp3))
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-i", str(mp3), "-ac", "1",
         "-ar", str(SR), str(wav)],
        check=True,
    )
    with wave.open(str(wav), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(
            np.float32
        ) / 32768.0


def write_wav(x: np.ndarray, p: Path, stereo: bool = False) -> None:
    with wave.open(str(p), "wb") as w:
        w.setnchannels(2 if stereo else 1)
        w.setsampwidth(2)
        w.setframerate(SR)
        data = np.stack([x, x], axis=1) if stereo else x
        w.writeframes((np.clip(data, -1, 1) * 32767).astype(np.int16).tobytes())


def build(voice: str, label: str) -> Path:
    WORK.mkdir(parents=True, exist_ok=True)
    ir = room_ir()
    clips = [polish(synth_line(voice, i, t), ir) for i, t in enumerate(LINES, start=1)]

    tracks = np.zeros(N, dtype=np.float32)
    prev_end = -1.0
    starts = []
    for anchor, clip in zip(ANCHORS, clips):
        dur = len(clip) / SR
        s = max(anchor, prev_end + 0.15)
        i = int(s * SR)
        end = min(i + len(clip), N)
        tracks[i:end] += clip[: end - i]
        starts.append(s)
        prev_end = s + dur

    peak = float(np.max(np.abs(tracks))) or 1.0
    tracks = tracks / peak * 0.72
    out = np.stack([tracks * 0.99, tracks * 0.99], axis=1)
    out = out / (np.max(np.abs(out)) or 1.0) * 0.89

    wav = AUDIO / f"mix-{label}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(out, -1, 1) * 32767).astype(np.int16).tobytes())

    mp4 = OUT_VIDEO / f"k12-observatory-{label}.mp4"
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-i", str(MASTER), "-i", str(wav),
         "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
         "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
         "-shortest", str(mp4)],
        check=True,
    )

    print(f"\n{label}: {voice}")
    print(f"  speech {sum(len(c)/SR for c in clips):.1f}s   last line ends {prev_end:.2f}s")
    print(f"  -> {mp4.name} ({mp4.stat().st_size/1e6:.2f} MB)")
    return mp4


def ab_demo(voice: str) -> None:
    """Line 8 raw vs polished, so the difference is audible in isolation."""
    ir = room_ir()
    raw = synth_line(voice, 99, LINES[7])
    pol = polish(raw.copy(), ir)
    gap = np.zeros(int(0.7 * SR), dtype=np.float32)
    both = np.concatenate([raw, gap, pol])
    both = both / (np.max(np.abs(both)) or 1.0) * 0.9
    wav = WORK / "ab.wav"
    write_wav(both, wav)
    dst = VIDEO_DIR / "out" / "audition" / "ab-line8.mp3"
    dst.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-i", str(wav), "-codec:a",
         "libmp3lame", "-b:a", "160k", str(dst)],
        check=True,
    )
    print(f"  A/B demo -> {dst.name}  (first = raw, second = polished)")


if __name__ == "__main__":
    WORK.mkdir(parents=True, exist_ok=True)
    print("Andrew — teacher read, polished")
    ab_demo("en-US-AndrewNeural")
    build("en-US-AndrewNeural", "C-andrew")
    build("en-US-EmmaNeural", "D-emma")
