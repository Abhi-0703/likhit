import base64
import os

DEFAULT_TTS_MODEL = "bulbul:v4-flash"


def tts_model() -> str:
    return os.environ.get("TTS_MODEL") or DEFAULT_TTS_MODEL


def speak(client, text: str, speaker: str, language: str = "hi-IN") -> bytes:
    """Voice a line with Bulbul and return WAV bytes."""
    response = client.text_to_speech.convert(
        text=text,
        language_code=language,
        speaker=speaker,
        model=tts_model(),
        output_audio_codec="wav",
    )
    return base64.b64decode("".join(response.audios))


def transcribe_clip(client, audio: bytes, language: str = "hi-IN", keyterms: list[str] | None = None) -> str:
    """Transcribe a clip of 30 seconds or less with Saaras, keeping Hindi-English mixing."""
    options = {"keyterms": keyterms} if keyterms else {}
    response = client.speech_to_text.transcribe(
        file=("clip.wav", audio, "audio/wav"),
        model="saaras:v4",
        mode="codemix",
        language_code=language,
        **options,
    )
    return response.transcript
