"""Transcribe a long recording with speakers separated, using a Saaras batch job."""

import json
import tempfile
from pathlib import Path

from engine.cache import cached, file_hash


def transcribe_with_speakers(get_client, audio: Path, language: str, speakers: int, keyterms: list[str],
                             mode: str = "codemix") -> tuple[list[dict], list[dict]]:
    """Return the speaker blocks and the timed words."""
    settings = {
        "model": "saaras:v4",
        "mode": mode,
        "language_code": language,
        "num_speakers": speakers,
        "with_diarization": True,
        "keyterms": keyterms,
        "timestamp_granularity": "word",
    }

    def run_job() -> dict:
        job = get_client().speech_to_text_job.create_job(**settings)
        job.upload_files(file_paths=[str(audio)])
        job.start()
        job.wait_until_complete(poll_interval=5, timeout=900)
        with tempfile.TemporaryDirectory() as folder:
            job.download_outputs(output_dir=folder)
            outputs = list(Path(folder).glob("*.json"))
            if not outputs:
                raise RuntimeError(f"Transcription job {job.job_id} produced no output.")
            return json.loads(outputs[0].read_text())

    result = cached("stt", {"audio": file_hash(audio), **settings}, run_job)
    blocks = [
        {
            "speaker_id": str(entry["speaker_id"]),
            "start": entry["start_time_seconds"],
            "end": entry["end_time_seconds"],
            "text": entry["transcript"].strip(),
        }
        for entry in result["diarized_transcript"]["entries"]
    ]
    return blocks, result.get("words") or []
