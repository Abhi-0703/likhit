"""No quote, no flag: check what a model says against the transcript before it can be reported."""

import re
from unicodedata import normalize

from engine.models import Promise, Utterance

MULTIPLIERS = {"हज़ार": 1_000, "हजार": 1_000, "thousand": 1_000, "लाख": 100_000, "lakh": 100_000,
               "करोड़": 10_000_000, "करोड़": 10_000_000, "crore": 10_000_000, "कोटी": 10_000_000,
               # Tamil words change their endings, so only the unchanging start is listed.
               "ஆயிர": 1_000, "லட்ச": 100_000, "இலட்ச": 100_000, "கோடி": 10_000_000}
NUMBER = re.compile(r"(\d[\d,]*(?:\.\d+)?)(?:\s*(" + "|".join(MULTIPLIERS) + r"))?", re.IGNORECASE)


# English, Hindi, Marathi, then Tamil. A bare "wrong" or "चूक" is left out: "you can't go wrong" and
# "don't miss out" are made of them.
TAKES_BACK = re.compile("sorry|my mistake|I was wrong|(?:that is|that's|that was) wrong|I take that back|माफ़|माफ|गलत|ग़लत|चुकलं|चुकून|चुकीचं|चूक झाली|மன்னி|தப்பா சொல்|தவறா", re.IGNORECASE)


def one_form(text: str) -> str:
    """Letters such as ड़ and ज़ can be stored in two ways that look the same. This gives the one used above."""
    return normalize("NFC", text)


def takes_back(text: str) -> bool:
    """Whether a line apologises or says something was wrong, as a correction does."""
    return bool(TAKES_BACK.search(one_form(text))) and not text.rstrip().endswith("?")


ONES = ["one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
        "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"]
TENS = ["twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"]
# English number words, but only before a unit, so that "one more thing" is not read as the number 1.
WORDED = re.compile(rf"\b(?:({'|'.join(TENS)})(?:[- ]({'|'.join(ONES[:9])}))?|({'|'.join(ONES)}))"
                    r"(?=[- ](?:percent|per cent|lakh|crore|thousand|year|month|day|rupee))", re.IGNORECASE)


def _digits(found: re.Match) -> str:
    tens, unit, one = (part.lower() if part else "" for part in found.groups())
    value = 20 + 10 * TENS.index(tens) if tens else ONES.index(one) + 1
    return str(value + (ONES.index(unit) + 1 if unit else 0))


def numbers_in(text: str) -> set[float]:
    """Every number written in digits, or in English words before a unit, with lakh and the like applied."""
    text = WORDED.sub(_digits, one_form(text))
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
