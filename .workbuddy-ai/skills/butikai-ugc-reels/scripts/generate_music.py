"""Generate a warm, minimal, license-free instrumental bed for UGC ad reels.

No sampled music and no external service: a deterministic 30-second pad + soft
arpeggio synthesized with the standard library, then loudness-normalized to
-18 LUFS with ffmpeg. Output: reels/public/music/warm-bed.mp3 (tracked).
"""
from __future__ import annotations

import math
import pathlib
import subprocess
import tempfile
import wave

RATE = 44_100
DURATION = 30.0
OUT_DIR = pathlib.Path(__file__).resolve().parents[1] / "public" / "music"
OUT_NAME = "warm-bed.mp3"

# (root bass Hz, chord note Hz) — calm, warm, no minor-key "sad" push.
CHORDS: tuple[tuple[float, tuple[float, ...]], ...] = (
    (110.00, (220.00, 261.63, 329.63, 392.00)),  # Am7
    (87.31, (174.61, 220.00, 261.63, 329.63)),  # Fmaj7
    (130.81, (261.63, 329.63, 392.00, 493.88)),  # Cmaj7
    (98.00, (196.00, 246.94, 293.66, 392.00)),  # G6
)
CHORD_SEC = DURATION / len(CHORDS)


def envelope(t: float, attack: float = 0.9, release: float = 1.2) -> float:
    if t < attack:
        return t / attack
    if t > CHORD_SEC - release:
        return max(0.0, (CHORD_SEC - t) / release)
    return 1.0


def build_samples() -> list[float]:
    count = int(RATE * DURATION)
    samples = [0.0] * count
    for chord_idx, (bass, notes) in enumerate(CHORDS):
        chord_start = int(chord_idx * CHORD_SEC * RATE)
        chord_len = int(CHORD_SEC * RATE)
        for i in range(chord_len):
            t = i / RATE
            env = envelope(t)
            value = 0.055 * env * math.sin(2 * math.pi * bass * t)
            for note in notes:
                # Slight detune gives a soft, human-sounding pad.
                value += 0.026 * env * math.sin(2 * math.pi * note * t)
                value += 0.011 * env * math.sin(2 * math.pi * (note * 1.003) * t)
            samples[chord_start + i] += value

        # 8th-note arpeggio, one octave above the chord, with short decay.
        step = 0.5
        for n in range(int(CHORD_SEC / step)):
            start = chord_start + int(n * step * RATE)
            note = notes[n % len(notes)] * 2
            length = min(int(0.42 * RATE), count - start)
            for i in range(length):
                t = i / RATE
                decay = math.exp(-t * 7.5)
                samples[start + i] += 0.036 * decay * math.sin(2 * math.pi * note * t)

    # One-pole low-pass removes harsh harmonics; global fade protects the cuts.
    smoothed: list[float] = []
    state = 0.0
    fade_samples = int(1.2 * RATE)
    for i, value in enumerate(samples):
        state += 0.14 * (value - state)
        fade = min(1.0, i / fade_samples, (count - i) / fade_samples)
        smoothed.append(state * fade)
    peak = max(abs(v) for v in smoothed) or 1.0
    return [v / peak * 0.92 for v in smoothed]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    samples = build_samples()
    with tempfile.TemporaryDirectory() as tmp:
        wav_path = pathlib.Path(tmp) / "warm-bed.wav"
        with wave.open(str(wav_path), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(b"".join(int(v * 32767).to_bytes(2, "little", signed=True) for v in samples))
        mp3_path = OUT_DIR / OUT_NAME
        subprocess.run(
            [
                "ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path),
                "-af", "loudnorm=I=-18:TP=-2:LRA=9", "-ac", "2", "-c:a", "libmp3lame",
                "-b:a", "160k", str(mp3_path),
            ],
            check=True,
        )
    print(f"MUSIC {mp3_path.name} | {DURATION:.1f}s | {mp3_path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
