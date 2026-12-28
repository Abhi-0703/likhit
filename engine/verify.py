"""No quote, no flag: check what a model says against the transcript before it can be reported."""

import re

from engine.models import Promise, Utterance

MULTIPLIERS = {"हज़ार": 1_000, "हजार": 1_000, "thousand": 1_000, "लाख": 100_000, "lakh": 100_000,
               "करोड़": 10_000_000, "करोड़": 10_000_000, "crore": 10_000_000, "कोटी": 10_000_000,
               # Tamil words change their endings, so only the unchanging start is listed.
               "ஆயிர": 1_000, "லட்ச": 100_000, "இலட்ச": 100_000, "கோடி": 10_000_000}
NUMBER = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(" + "|".join(MULTIPLIERS) + r"))?", re.IGNORECASE)


# Hindi, then Marathi, then Tamil. A bare "चूक" is left out: "don't miss out" is made of it.
TAKES_BACK = re.compile("sorry|माफ़|माफ|गलत|ग़लत|चुकलं|चुकून|चुकीचं|चूक झाली|மன்னி|தப்பா சொல்|தவறா", re.IGNORECASE)


def takes_back(text: str) -> bool:
    """Whether a line apologises or says something was wrong, as a correction does."""
    return bool(TAKES_BACK.search(text)) and not text.rstrip().endswith("?")


def numbers_in(text: str) -> set[float]:
    """Every number written in digits, with lakh, crore and thousand applied."""
    return {
        float(digits.replace(",", "")) * MULTIPLIERS.get(word.lower(), 1)
        for digits, word in NUMBER.findall(text)
    }


def number_is_spoken(value: float, text: str) -> bool:
    return value in numbers_in(text)


def problem_with(promise: Promise, utterances: list[Utterance]) -> str | None:
    """Why this promise cannot be trusted, or None if it checks out."""
    by_id = {u.id: u for u in utterances}
    if not promise.utterance_ids or any(i not in by_id for i in promise.utterance_ids):
        return "it points to a line that does not exist"
    lines = [by_id[i] for i in promise.utterance_ids]
    if any(line.role != "seller" for line in lines):
        return "it was not said by the seller"
    # The quote must be exactly the first one or more of those lines. Later lines only confirm it.
    if promise.quote not in {" ".join(line.text for line in lines[:n]) for n in range(1, len(lines) + 1)}:
        return "its quote does not match the transcript"
    return None
