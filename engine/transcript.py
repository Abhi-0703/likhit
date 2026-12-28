"""Cut long speaker blocks into single sentences, each with its own time."""

from engine.models import Utterance

SENTENCE_END = ("।", "?", ".", "!", "॥")
NOT_AN_END = ("Rs.", "Mr.", "Mrs.", "Dr.")  # a full stop that does not finish a sentence
TAIL_GAP = 0.2  # seconds. A lone word this close to a sentence was cut off its end.


def split_sentences(blocks: list[dict], words: list[dict]) -> list[Utterance]:
    """`blocks` say who spoke when. `words` say when each word was said."""
    utterances: list[Utterance] = []

    def add(speaker: str, start: float, end: float, text: str) -> None:
        last = utterances[-1] if utterances else None
        if last and len(text.split()) == 1 and start - last.end <= TAIL_GAP:
            last.end, last.text = end, f"{last.text} {text}"
            return
        utterances.append(Utterance(id=len(utterances) + 1, speaker_id=speaker, start=start, end=end, text=text))

    for block in blocks:
        inside = [w for w in words if block["start"] <= (w["start"] + w["end"]) / 2 <= block["end"]]
        if not inside:
            add(block["speaker_id"], block["start"], block["end"], block["text"])
            continue
        sentence: list[dict] = []
        for position, word in enumerate(inside):
            sentence.append(word)
            ends = word["text"].endswith(SENTENCE_END) and word["text"] not in NOT_AN_END
            if ends or position == len(inside) - 1:
                add(block["speaker_id"], sentence[0]["start"], sentence[-1]["end"], " ".join(w["text"] for w in sentence))
                sentence = []
    return utterances
