"""Read a document with Sarvam Document AI: its blocks (Parse) and chosen values (Extract)."""

import json
import time
from pathlib import Path

from engine.cache import cached, file_hash

FINISHED = {"completed", "partially_completed", "failed", "rejected"}


def _results(client, job) -> dict:
    """Wait for a document job to finish, then fetch its results as plain data."""
    deadline = time.monotonic() + 600
    while (status := client.doc_ai.get_status(job_id=job.job_id).status) not in FINISHED:
        if time.monotonic() > deadline:
            raise RuntimeError(f"Document job {job.job_id} took too long.")
        time.sleep(5)
    if status in ("failed", "rejected"):
        raise RuntimeError(f"Document job {job.job_id} {status}.")
    return client.doc_ai.get_results(job_id=job.job_id).model_dump(mode="json")


def parse(get_client, document: Path, language: str) -> dict:
    def call() -> dict:
        client = get_client()
        with open(document, "rb") as handle:
            job = client.doc_ai.parse(
                file=[(document.name, handle, "application/pdf")], language=language, output_format="json"
            )
        return _results(client, job)

    return cached("parse", {"document": file_hash(document), "language": language}, call)


def extract(get_client, document: Path, language: str, fields: dict[str, str]) -> dict:
    """`fields` maps a field name to a description of the number to look for."""
    schema = json.dumps(
        {
            "type": "object",
            "properties": {name: {"type": "number", "description": text} for name, text in fields.items()},
        }
    )

    def call() -> dict:
        client = get_client()
        with open(document, "rb") as handle:
            job = client.doc_ai.extract(
                file=[(document.name, handle, "application/pdf")], schema=schema, language=language
            )
        return _results(client, job)

    return cached("extract", {"document": file_hash(document), "language": language, "schema": schema}, call)
