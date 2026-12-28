"""From memory: when there is no recording, the person says or types what they were promised."""

import re
from pathlib import Path

from engine.cache import cached, file_hash
from engine.models import Utterance
from server.files import UserError

MAX_CLIP_SECONDS = 30  # what Sarvam's Dictate accepts in one request
MAX_TYPED = 2000


def dictate(get_client, clip: Path, language: str = "hi-IN") -> str:
    """Speech to tidy text: punctuation added, fillers dropped, numbers written as digits."""

    def call() -> dict:
        with open(clip, "rb") as handle:
            response = get_client().dictate.transcribe(file=handle, language_code=language, mode="codemix")
        return {"text": response.text}

    return cached("dictate", {"audio": file_hash(clip), "language": language}, call)["text"]


def sentences(text: str) -> list[str]:
    """Split after । ? ! and after a full stop that ends a sentence, so 8.5 stays in one piece."""
    return [part.strip() for part in re.split(r"(?<=[।?!\n])|(?<=\.)(?=\s)", text) if part.strip()]


def lines(get_client, typed: str, clip: Path | None, language: str = "hi-IN") -> list[Utterance]:
    """Every line is what the person says the seller told them, so every line is the seller's."""
    text = dictate(get_client, clip, language) if clip else typed[:MAX_TYPED]
    if not text.strip():
        raise UserError("We did not catch anything. Say or type what you were promised.")
    return [Utterance(id=n, speaker_id="0", role="seller", start=0, end=0, text=sentence)
            for n, sentence in enumerate(sentences(text), start=1)]
