"""The languages a talk can be in: English, or an Indian language mixed with English, as people speak.

The paper is read as English. What changes with the language is the listening, and the words
Likhit writes and says back.
"""

# "mode" is how Saaras writes down what it hears. "codemix" keeps mixed speech as spoken. For English alone,
# "transcribe" is used because it writes numbers as digits, which the number checks read.
LANGUAGES = {
    "hi": {"name": "Hindi", "sarvam": "hi-IN", "voice": "kavya_hi_conversational", "mode": "codemix"},
    "en": {"name": "English", "sarvam": "en-IN", "voice": "roopa_en_conversational", "mode": "transcribe"},
    "mr": {"name": "Marathi", "sarvam": "mr-IN", "voice": "ishita_mr_conversational", "mode": "codemix"},
    "ta": {"name": "Tamil", "sarvam": "ta-IN", "voice": "gokul_ta_narration", "mode": "codemix"},
}


def in_language(pack: dict, code: str) -> dict:
    """A copy of the pack for a talk in this language."""
    chosen = LANGUAGES[code]
    result = {**pack, "language": chosen["sarvam"], "mode": chosen["mode"], "language_name": chosen["name"], "local": code}
    if code == "en" and "wording" in pack:  # the pack is already written in English
        wording = pack["wording"]
        result["wording"] = {**wording, "topics_en": wording["topics"], "headlines_en": wording["headlines"]}
    return result


def spoken_as(name: str) -> str:
    """How to tell the language model what a talk is in."""
    return "in English" if name == "English" else f"in {name} mixed with English"
