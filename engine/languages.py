"""The languages a talk can be in. Each is mixed with English, as people speak.

The paper is read as English. What changes with the language is the listening, and the words
Likhit writes and says back.
"""

LANGUAGES = {
    "hi": {"name": "Hindi", "sarvam": "hi-IN", "voice": "kavya_hi_conversational"},
    "mr": {"name": "Marathi", "sarvam": "mr-IN", "voice": "ishita_mr_conversational"},
    "ta": {"name": "Tamil", "sarvam": "ta-IN", "voice": "gokul_ta_narration"},
}


def in_language(pack: dict, code: str) -> dict:
    """A copy of the pack for a talk in this language."""
    chosen = LANGUAGES[code]
    return {**pack, "language": chosen["sarvam"], "language_name": chosen["name"], "local": code}
