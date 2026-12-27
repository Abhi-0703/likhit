"""Make the demo video: captioned screenshots, the real clip from the recording, and a voice-over.

    python -m bench.video

The voice-over is made with Sarvam's text to speech (a few rupees the first time). Needs ffmpeg.
"""

import base64
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from bench import publish
from engine.cache import cached
from engine.sarvam.client import get_client
from engine.sarvam.speech import speak, tts_model

ROOT = Path(__file__).parent.parent
SHOTS = ROOT / "docs/screenshots"
OUT = ROOT / "docs/likhit-demo.mp4"
NARRATOR = "shubh_enhi_ads"
SIZE = (1280, 720)
NIGHT, IVORY, AMBER = (15, 10, 7), (243, 236, 223), (217, 162, 98)
FONT = "/System/Library/Fonts/Helvetica.ttc"
GAP = 0.45  # seconds of quiet after each part, so the video can breathe
CLIP = (16.215, 24.83)  # "12% guaranteed ... Is it certain? ... Absolutely certain."


def scenes() -> list[tuple[str, str, object]]:
    """(screenshot, caption, sound). Sound is words for the narrator, or an audio file and its cut."""
    insurance = publish.build()["unseen"][0]
    return [
        ("home", "Savitri, 62, is about to sign a savings plan.",
         "This is Likhit. It checks what a salesperson said against what the paper says. "
         "Savitri is sixty two, and her bank is offering her a savings plan. This is what she was told."),
        ("case-12-percent", "“12% guaranteed, every year.”  “Is 12% certain?”  “Yes Madam, absolutely certain.”",
         (ROOT / "web/media/pitch.mp3", *CLIP)),
        ("case-12-percent", "The policy's own figures guarantee about 0.38% a year.",
         "Likhit found that promise and put it beside her policy. The guaranteed amounts work out to "
         "0.38 percent a year, not 12. That sum is done in code, not guessed by a model."),
        ("case-withdrawal", "“Take it out any time.” The clauses say otherwise.",
         "She was told she could take her money out whenever she liked. Clauses six and seven say otherwise."),
        ("case-not-found", "A promised health cover that appears nowhere.",
         "She was promised free health cover. The policy never mentions it, and Likhit says exactly that."),
        ("case-hindi", "In Hindi, on screen and aloud.",
         "The result can be read, and heard, in Hindi."),
        ("case-hindi", "In Hindi, on screen and aloud.", (ROOT / "web/media/say-1.mp3", None, None)),
        ("complaint", "Before signing: a question. After signing: a complaint draft.",
         "Before signing, she gets a question to ask about each problem. After signing, a complaint draft, "
         "built only from the contradictions."),
        ("check-your-own", "Bring your own recording, or type what you remember.",
         "You can check your own recording and document, or type what you remember being told."),
        ("live", "Live: a question to ask, while the talk is happening.",
         "Or let it listen during the meeting. When it hears a promise, it suggests what to ask."),
        ("results", "Tested on conversations it had not seen, voiced by computer.",
         f"On {insurance['cases']} insurance conversations it had not seen, it gave the right verdict on "
         f"{insurance['claims_correct']} of {insurance['claims']} promises. "
         f"{insurance['false_contradicted']} of its contradicted verdicts were wrong. "
         "We wrote and voiced those conversations ourselves, so real ones will be harder."),
        (None, "Built with Sarvam. Every person and company shown is made up.",
         "Likhit. They said it. Is it in writing?"),
    ]


def narrate(words: str) -> bytes:
    request = {"text": words, "speaker": NARRATOR, "model": tts_model(), "language": "en-IN"}
    saved = cached("tts", request,
                   lambda: {"wav": base64.b64encode(speak(get_client(), words, NARRATOR, "en-IN")).decode()})
    return base64.b64decode(saved["wav"])


def wrap(draw: ImageDraw.ImageDraw, words: str, font, width: int) -> list[str]:
    lines = [""]
    for word in words.split():
        longer = f"{lines[-1]} {word}".strip()
        if draw.textlength(longer, font=font) <= width or not lines[-1]:
            lines[-1] = longer
        else:
            lines.append(word)
    return lines


def frame(screenshot: str | None, caption: str) -> Image.Image:
    """One picture: the screenshot, with its caption underneath. With no screenshot, the closing card."""
    image = Image.new("RGB", SIZE, NIGHT)
    draw = ImageDraw.Draw(image)
    if screenshot:
        image.paste(Image.open(SHOTS / f"{screenshot}.jpg").convert("RGB").resize((1088, 612)), (96, 16))
        font, top = ImageFont.truetype(FONT, 28), 646
    else:
        for words, size, colour, y in [("Likhit", 108, IVORY, 200), ("They said it. Is it in writing?", 40, AMBER, 350),
                                       ("abhi-0703.github.io/likhit", 32, IVORY, 450),
                                       ("github.com/Abhi-0703/likhit", 26, IVORY, 505)]:
            draw.text((SIZE[0] / 2, y), words, font=ImageFont.truetype(FONT, size), fill=colour, anchor="ma")
        font, top = ImageFont.truetype(FONT, 24), 620
    for number, line in enumerate(wrap(draw, caption, font, 1150)):
        draw.text((SIZE[0] / 2, top + number * 34), line, font=font, fill=IVORY, anchor="ma")
    return image


def run(*command: str) -> None:
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *command], check=True)


def length(path: Path) -> float:
    """How many seconds a sound or video file lasts."""
    command = ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    return float(subprocess.run(command, capture_output=True, text=True, check=True).stdout)


def build() -> Path:
    with tempfile.TemporaryDirectory() as folder:
        work, parts = Path(folder), []
        for number, (screenshot, caption, sound) in enumerate(scenes()):
            picture, part = work / f"{number}.png", work / f"{number}.mp4"
            frame(screenshot, caption).save(picture)
            if isinstance(sound, str):
                voice = work / f"{number}.wav"
                voice.write_bytes(narrate(sound))
                audio = ["-i", str(voice)]
            else:
                source, start, end = sound
                audio = (["-ss", str(start), "-to", str(end)] if start is not None else []) + ["-i", str(source)]
            ready = work / f"{number}-ready.wav"
            run(*audio, "-af", f"loudnorm=I=-16:TP=-1.5,apad=pad_dur={GAP}", "-ar", "44100", "-ac", "1", str(ready))
            run("-loop", "1", "-framerate", "25", "-i", str(picture), "-i", str(ready), "-t", f"{length(ready):.3f}",
                "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k",
                str(part))
            parts.append(part)
        listing = work / "parts.txt"
        listing.write_text("".join(f"file '{part}'\n" for part in parts))
        OUT.parent.mkdir(parents=True, exist_ok=True)
        run("-f", "concat", "-safe", "0", "-i", str(listing), "-c", "copy", "-map_metadata", "-1",
            "-movflags", "+faststart", str(OUT))
    return OUT


if __name__ == "__main__":
    out = build()
    print(f"Saved {out}: {length(out):.0f} seconds")
