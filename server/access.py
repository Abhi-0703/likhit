"""Who may spend our Sarvam credits, once the server is on the internet.

Two settings, read from the environment. Both are off unless set, so nothing changes on your own laptop.

    LIKHIT_ACCESS_CODE   starting a check or a live session needs this code
    LIKHIT_DAILY_LIMIT   at most this many checks and live sessions in 24 hours

A browser types the code once and gets a cookie. A program sends it in the X-Access-Code header.
"""

import hashlib
import hmac
import os
import time

from server.files import UserError

COOKIE = "likhit_access"
HEADER = "x-access-code"
COOKIE_SECONDS = 86_400
MAX_WRONG_PER_HOUR = 30
wrong: list[float] = []  # when a wrong code was tried
spent: list[float] = []  # when a check or live session was started


def code() -> str:
    return os.environ.get("LIKHIT_ACCESS_CODE", "").strip()


def mark() -> str:
    """What the cookie holds. It proves the code was known, without containing it."""
    return hmac.new(code().encode(), b"likhit", hashlib.sha256).hexdigest()


def same(one: str, other: str) -> bool:
    """Compare in the same time whether the first letter or the last one differs, so timing tells nothing."""
    return hmac.compare_digest(one.encode(), other.encode())


def try_code(given: str) -> bool:
    """Check a code someone typed or sent, and stop guessing after too many wrong ones."""
    now = time.time()
    wrong[:] = [t for t in wrong if now - t < 3600]
    if len(wrong) >= MAX_WRONG_PER_HOUR:
        raise UserError("Too many wrong codes. Try again in an hour.", 429)
    if same(given.strip(), code()):
        return True
    wrong.append(now)
    return False


def allowed(request) -> bool:
    """May this browser or program start something that costs credits? Works for a live connection too."""
    if not code():
        return True
    if same(request.cookies.get(COOKIE, ""), mark()):
        return True
    given = request.headers.get(HEADER, "")
    return bool(given) and try_code(given)


def spend() -> None:
    """Count one check or live session against the day's limit."""
    limit = int(os.environ.get("LIKHIT_DAILY_LIMIT") or 0)
    now = time.time()
    spent[:] = [t for t in spent if now - t < 86_400]
    if limit and len(spent) >= limit:
        raise UserError("This server has reached its limit for today. The example case still works.", 429)
    spent.append(now)
