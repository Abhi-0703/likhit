"""Save every paid API answer, so running again is free and repeatable."""

import hashlib
import json
from pathlib import Path
from typing import Callable

CACHE_DIR = Path(".cache/api")


def file_hash(path: Path) -> str:
    """A fingerprint of a file: it changes if even one byte changes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cached(name: str, request: dict, call: Callable[[], dict]) -> dict:
    """Return the saved answer for this exact request, or make the call and save it."""
    key = hashlib.sha256(json.dumps(request, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    path = CACHE_DIR / f"{name}-{key[:24]}.json"
    if path.exists():
        return json.loads(path.read_text())
    result = call()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    return result
