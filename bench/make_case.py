"""Build the files for a test case: a policy PDF and a one-microphone recording.

    python -m bench.make_case savitri
"""

import base64
import os
import random
import struct
import subprocess
import sys
import wave
from io import BytesIO
from pathlib import Path

import yaml
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from engine.cache import cached
from engine.sarvam.client import get_client
from engine.sarvam.speech import speak, tts_model

ROOT = Path(__file__).parent
PAUSE_SECONDS = 0.6
NOISE_LEVEL = 60  # out of 32767: a quiet room


def make_policy(policy: dict, path: Path) -> None:
    styles = getSampleStyleSheet()
    body = [
        Paragraph(policy["title"], styles["Title"]),
        Paragraph(policy["subtitle"], styles["Normal"]),
        Paragraph("FICTIONAL DOCUMENT, made for testing software. Not a real product.", styles["Italic"]),
        Spacer(1, 14),
        Paragraph(policy.get("schedule_title", "Policy schedule"), styles["Heading2"]),
        Table(policy["schedule"], hAlign="LEFT", style=TableStyle([("GRID", (0, 0), (-1, -1), 0.5, "grey")])),
        Spacer(1, 10),
    ]
    for number, (heading, text) in enumerate(policy["clauses"], start=1):
        body += [Paragraph(f"{number}. {heading}", styles["Heading3"]), Paragraph(text, styles["BodyText"])]
    SimpleDocTemplate(str(path), pagesize=A4, title=policy["title"], invariant=True).build(body)


def voice_line(text: str, speaker: str, language: str = "hi-IN") -> bytes:
    """Voice one line, reusing the saved audio if this exact line was voiced before."""
    other = {} if language == "hi-IN" else {"language": language}  # keeps earlier saved Hindi audio usable
    saved = cached(
        "tts",
        {"text": text, "speaker": speaker, "model": tts_model(), **other},
        lambda: {"wav": base64.b64encode(speak(get_client(), text, speaker, language)).decode()},
    )
    return base64.b64decode(saved["wav"])


def room_noise(frames: int, rng: random.Random) -> bytes:
    return struct.pack(f"<{frames}h", *(rng.randint(-NOISE_LEVEL, NOISE_LEVEL) for _ in range(frames)))


def add(samples: bytes, noise: bytes) -> bytes:
    count = len(samples) // 2
    pairs = zip(struct.unpack(f"<{count}h", samples), struct.unpack(f"<{count}h", noise))
    return struct.pack(f"<{count}h", *(max(-32768, min(32767, a + b)) for a, b in pairs))


def make_recording(script: list, voices: dict, path: Path, language: str = "hi-IN") -> None:
    """Join the voiced lines, with pauses and faint noise, as if one phone recorded the room."""
    rng = random.Random(7)
    track, rate = bytearray(), None
    for role, text in script:
        with wave.open(BytesIO(voice_line(text, voices[role], language))) as clip:
            assert clip.getnchannels() == 1 and clip.getsampwidth() == 2, "expected 16-bit mono"
            rate = rate or clip.getframerate()
            assert rate == clip.getframerate(), "all lines must share one sample rate"
            track += clip.readframes(clip.getnframes())
        track += bytes(2 * int(PAUSE_SECONDS * rate))

    mixed = add(bytes(track), room_noise(len(track) // 2, rng))
    wav_path = path.with_suffix(".wav")
    with wave.open(str(wav_path), "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        out.writeframes(mixed)
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav_path), "-map_metadata", "-1", "-b:a", "64k", str(path)],
        check=True,
    )
    wav_path.unlink()
    print(f"{path}: {len(mixed) / 2 / rate:.0f} seconds")


def main(name: str) -> None:
    scenario = yaml.safe_load((ROOT / "scenarios" / f"{name}.yaml").read_text())
    out = ROOT / "cases" / name
    out.mkdir(parents=True, exist_ok=True)
    make_policy(scenario["policy"], out / "policy.pdf")
    voices = {role: os.environ.get(f"{role.upper()}_VOICE") or voice for role, voice in scenario["voices"].items()}
    make_recording(scenario["script"], voices, out / "pitch.mp3", scenario.get("language", "hi-IN"))


if __name__ == "__main__":
    main(sys.argv[1])
