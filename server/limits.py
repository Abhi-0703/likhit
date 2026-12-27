"""Stop anyone running up our Sarvam bill, without asking them to sign in.

    LIKHIT_VISITOR_LIMIT   checks and live sessions one visitor may start in 24 hours
    LIKHIT_DAILY_LIMIT     checks and live sessions everybody together may start in 24 hours
    LIKHIT_VISITOR_HEADER  the header the host's front door writes to say who is visiting

All unset on your own laptop, so nothing is limited there. The counts live in memory only:
nothing about visitors is saved, and they start again if the server restarts or sleeps.
"""

import ipaddress
import os
import time

from server.files import UserError

spent: list[tuple[float, str]] = []  # when each check or live session was started, and by whom


def visitor(request) -> str:
    """Name who is asking by their network address. Works for a live connection too.

    Behind a host's front door every connection seems to come from the door itself, so the door
    says who it was in a header. Only the one header named in the settings is believed: a header
    the door does not write itself could be typed by anyone.
    """
    header = os.environ.get("LIKHIT_VISITOR_HEADER", "")
    address = (request.headers.get(header, "") if header else "").strip()
    address = address or (request.client.host if request.client else "")
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    # One home connection is often handed billions of IPv6 addresses that share their first half.
    return str(ipaddress.ip_network(f"{ip}/64", strict=False)) if ip.version == 6 else str(ip)


def limits(who: str) -> list[tuple[int, int, str]]:
    """Each limit that is set: how much is allowed, how much is used, and what to say when it is gone."""
    now = time.time()
    spent[:] = [(at, by) for at, by in spent if now - at < 86_400]
    found = []
    if each := os.environ.get("LIKHIT_VISITOR_LIMIT"):
        used = sum(by == who for _, by in spent)
        found.append((int(each), used, f"You have used your {each} checks for today. The example case still works."))
    if everyone := os.environ.get("LIKHIT_DAILY_LIMIT"):
        found.append((int(everyone), len(spent), "This server has reached its limit for today. "
                      "The example case still works."))
    return found


def left(who: str) -> int | None:
    """How many more this visitor may start now, or None if nothing is limited."""
    remaining = [allowed - used for allowed, used, _ in limits(who)]
    return max(0, min(remaining)) if remaining else None


def spend(who: str) -> None:
    """Count one check or live session, or refuse it."""
    for allowed, used, message in limits(who):
        if used >= allowed:
            raise UserError(message, 429)
    spent.append((time.time(), who))
