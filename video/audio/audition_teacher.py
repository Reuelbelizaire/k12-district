"""Teacher-register voice audition.

Different test from the first reel: a *two-sentence explanatory* passage at a
slower rate (-10%), so the candidates are judged on how they carry an
explanation, not on how they read a number.

Output: video/out/audition/voices-teacher.mp3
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
OUT = VIDEO_DIR / "out" / "audition"
WORK = HERE / "_work_t"
FFMPEG = (
    VIDEO_DIR / "node_modules" / "@remotion" / "compositor-win32-x64-msvc" / "ffmpeg.exe"
)

# two sentences, explainer register — no numbers to trip over
EXCERPT = (
    "Here's what the data showed. "
    "Spending alone didn't predict how well students did. "
    "What the district did with that money did."
)

RATE = "-10%"   # teacher pace: unhurried, leaves room to follow the idea
PITCH = "+0Hz"

CANDIDATES: list[tuple[str, str]] = [
    ("en-US-AndrewNeural", "warm, confident, authentic — closest to a good lecturer"),
    ("en-US-AndrewMultilingualNeural", "same character, newer model"),
    ("en-US-EmmaNeural", "clear and conversational — reads like a person explaining"),
    ("en-US-AvaNeural", "expressive and caring — patient teacher"),
    ("en-US-AvaMultilingualNeural", "same, newer model"),
    ("en-US-JennyNeural", "friendly and considerate — softest of the set"),
    ("en-US-MichelleNeural", "friendly, pleasant — understated"),
    ("en-US-BrianNeural", "CURRENT PICK — casual, approachable (for comparison)"),
    ("en-GB-RyanNeural", "British, friendly and modern"),
]


async def _say(voice: str, out: Path) -> None:
    import edge_tts

    await edge_tts.Communicate(EXCERPT, voice, rate=RATE, pitch=PITCH).save(str(out))


def to_wav(mp3: Path, out: Path) -> None:
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-i", str(mp3), "-ac", "1",
         "-ar", str(SR), str(out)],
        check=True,
    )


def load(p: Path) -> np.ndarray:
    with wave.open(str(p), "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(
            np.float32
        ) / 32768.0


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    reel = [np.zeros(int(0.3 * SR), dtype=np.float32)]
    total_speech = []

    print(f'excerpt: "{EXCERPT}"\nrate {RATE}\n')
    print("--- candidates ---")
    for i, (voice, note) in enumerate(CANDIDATES, start=1):
        mp3 = WORK / f"{voice}.mp3"
        wav = WORK / f"{voice}.wav"
        try:
            asyncio.run(_say(voice, mp3))
            to_wav(mp3, wav)
        except Exception as exc:  # noqa: BLE001
            print(f"  {i:2d}. {voice:<32} SKIPPED ({type(exc).__name__})")
            continue
        clip = load(wav)
        r = float(np.sqrt(np.mean(clip**2))) or 1e-9
        clip = clip / r * 10 ** (-20 / 20)
        words = len(EXCERPT.split())
        total_speech.append((voice, len(clip) / SR, words / (len(clip) / SR)))
        print(f"  {i:2d}. {voice:<32} {len(clip)/SR:4.1f}s  {note}")
        reel.append(clip)
        reel.append(np.zeros(int(0.6 * SR), dtype=np.float32))

    full = np.concatenate(reel)
    wav = WORK / "reel.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(full, -1, 1) * 32767).astype(np.int16).tobytes())

    dst = OUT / "voices-teacher.mp3"
    subprocess.run(
        [str(FFMPEG), "-v", "error", "-y", "-i", str(wav),
         "-codec:a", "libmp3lame", "-b:a", "160k", str(dst)],
        check=True,
    )
    print(f"\n-> {dst.name}  ({len(full)/SR:.1f}s total)")

    print("\n--- projected total speech over the 60s script (111 words) ---")
    for voice, dur, wps in total_speech:
        projected = 111 / wps
        flag = "  TIGHT" if projected > 52 else ""
        print(f"  {voice:<32} {wps:.2f} w/s -> {projected:5.1f}s{flag}")


if __name__ == "__main__":
    main()
