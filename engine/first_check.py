"""Smallest version of Likhit: one spoken promise against one written clause.

    python -m engine.first_check
"""

from pathlib import Path

from engine.judge import compare
from engine.sarvam.client import get_client
from engine.sarvam.speech import speak, transcribe_clip

SPOKEN = "Madam, यह बिल्कुल FD जैसा है। जब चाहें पैसा निकाल सकती हैं।"
CLAUSE = (
    "The policy acquires a surrender value only after two full years' premiums have been paid. "
    "No amount is payable on withdrawal before that date."
)
OUTPUT = Path(".cache/first_check.wav")


def main() -> None:
    client = get_client()

    audio = speak(client, SPOKEN, speaker="kabir_hi_conversational")
    OUTPUT.parent.mkdir(exist_ok=True)
    OUTPUT.write_bytes(audio)

    heard = transcribe_clip(client, audio, keyterms=["FD"])
    judgement = compare(client, heard, CLAUSE)

    verdict = judgement.relation if judgement.is_certain else f"unclear (leaning {judgement.relation})"
    print(f"Said:    {heard}")
    print(f"Written: {CLAUSE}")
    print(f"Result:  {verdict}, probability {judgement.probability:.2f}")


if __name__ == "__main__":
    main()
