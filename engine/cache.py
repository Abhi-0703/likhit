"""Save every paid API answer, so running again is free and repeatable."""

import hashlib
import json
from contextvars import ContextVar
from pathlib import Path
from typing import Callable

CACHE_DIR = Path(".cache/api")
# A live session sets this, so what it hears is saved with its own paper and deleted with it.
# It applies only to the session that sets it, unlike CACHE_DIR, which the whole program shares.
own_folder: ContextVar[Path | None] = ContextVar("own_folder", default=None)


def file_hash(path: Path) -> str:
    """A fingerprint of a file: it changes if even one byte changes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def cached(name: str, request: dict, call: Callable[[], dict]) -> dict:
    """Return the saved answer for this exact request, or make the call and save it."""
    key = hashlib.sha256(json.dumps(request, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    path = (own_folder.get() or CACHE_DIR) / f"{name}-{key[:24]}.json"
    if path.exists():
        return json.loads(path.read_text())
    result = call()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1))
    return result
