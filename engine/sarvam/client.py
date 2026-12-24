import os
from functools import lru_cache

from dotenv import load_dotenv
from sarvamai import SarvamAI


@lru_cache
def get_client() -> SarvamAI:
    load_dotenv()
    key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not key:
        raise SystemExit("SARVAM_API_KEY is not set. Copy .env.example to .env and add your key.")
    return SarvamAI(api_subscription_key=key, timeout=90)
