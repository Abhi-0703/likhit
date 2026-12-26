"""Make a noisier copy of a recording.

Real meetings are not quiet. SNR (signal to noise ratio) says how much louder the voices are
than the noise, in decibels: 20 is a quiet office, 10 is a busy branch, 5 is hard to follow.
"""

import math
import random
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

FRAME = 1600  # samples looked at together when measuring loudness


def rms(samples) -> float:
    """Loudness: the square root of the average squared sample."""
    return math.sqrt(sum(s * s for s in samples) / len(samples))


def add_noise(samples: list[int], snr_db: float, seed: int = 11) -> list[int]:
    """Add a low rumble, `snr_db` quieter than the speech."""
    frames = [rms(samples[i:i + FRAME]) for i in range(0, len(samples) - FRAME, FRAME)]
    loudest = max(frames)
    speech = [f for f in frames if f > loudest / 10]  # leave the pauses out of the measure
    speech_level = math.sqrt(sum(f * f for f in speech) / len(speech))

    rng = random.Random(seed)
    noise, held = [], 0.0
    for _ in samples:
        held = 0.9 * held + rng.gauss(0, 1)  # smoothing turns hiss into room rumble
        noise.append(held)
    scale = speech_level / 10 ** (snr_db / 20) / rms(noise)
    return [max(-32768, min(32767, round(s + n * scale))) for s, n in zip(samples, noise)]


def make_noisy(clean: Path, out: Path, snr_db: float) -> None:
    with tempfile.TemporaryDirectory() as folder:
        wav = Path(folder) / "clip.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(clean), "-ac", "1", str(wav)], check=True)
        with wave.open(str(wav)) as clip:
            rate, raw = clip.getframerate(), clip.readframes(clip.getnframes())
        noisy = add_noise(list(struct.unpack(f"<{len(raw) // 2}h", raw)), snr_db)
        with wave.open(str(wav), "wb") as clip:
            clip.setparams((1, 2, rate, 0, "NONE", "not compressed"))
            clip.writeframes(struct.pack(f"<{len(noisy)}h", *noisy))
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "64k", str(out)], check=True)
