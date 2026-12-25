import os
from functools import lru_cache

from dotenv import load_dotenv
from sarvamai import SarvamAI


def get_key() -> str:
    load_dotenv()
    key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not key:
        raise SystemExit("SARVAM_API_KEY is not set. Copy .env.example to .env and add your key.")
    return key


@lru_cache
def get_client() -> SarvamAI:
    return SarvamAI(api_subscription_key=get_key(), timeout=90)
