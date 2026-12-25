"""Turn text into lists of numbers, so that texts with similar meaning sit close together."""

import httpx

from engine.cache import cached
from engine.sarvam.client import get_key

URL = "https://api.sarvam.ai/v2/embeddings"
MODEL = "embeddinggemma-2"


def embed(texts: list[str]) -> list[list[float]]:
    def call() -> dict:
        response = httpx.post(
            URL, headers={"api-subscription-key": get_key()}, json={"model": MODEL, "input": texts}, timeout=90
        )
        response.raise_for_status()
        return {"vectors": [item["embedding"] for item in response.json()["data"]]}

    return cached("embed", {"model": MODEL, "input": texts}, call)["vectors"]
