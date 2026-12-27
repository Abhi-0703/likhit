"""How a bank could plug Likhit in: send a sales recording and the document, read back the findings.

Start the server first (see the README), then:

    python examples/bank_check.py talk.mp3 policy.pdf --kind insurance

It prints what a compliance officer would want to look at: every promise the document does not back.
"""

import argparse
import os
import sys
import time
from pathlib import Path

import httpx

NEEDS_A_LOOK = ("contradicted", "not_found", "unclear")


def check(http: httpx.Client, recording: Path, document: Path, kind: str) -> dict:
    """Upload, wait for the job to finish, take the findings, and have the server delete the files."""
    with recording.open("rb") as audio, document.open("rb") as paper:
        reply = http.post("/v1/cases", data={"kind": kind},
                          files={"audio": (recording.name, audio), "document": (document.name, paper)})
    if reply.is_error:
        sys.exit(reply.json()["error"]["message"])
    case_id = reply.json()["id"]
    while True:
        state = http.get(f"/v1/cases/{case_id}").json()
        if state["status"] == "done":
            break
        if state["status"] == "failed":
            sys.exit(state["error"])
        print(f"  {state['step']}...", file=sys.stderr)
        time.sleep(3)
    http.delete(f"/v1/cases/{case_id}")  # the bank has what it needs, so keep nothing here
    return state["data"]


def main() -> None:
    parser = argparse.ArgumentParser(description="Check one sales talk against its document.")
    parser.add_argument("recording", type=Path)
    parser.add_argument("document", type=Path)
    parser.add_argument("--kind", choices=["insurance", "loan"], default="insurance")
    parser.add_argument("--server", default="http://localhost:8000")
    parser.add_argument("--code", default=os.environ.get("LIKHIT_ACCESS_CODE"), help="if the server asks for one")
    args = parser.parse_args()

    try:
        with httpx.Client(base_url=args.server, timeout=60) as http:
            if args.code:
                http.headers["x-access-code"] = args.code
            case = check(http, args.recording, args.document, args.kind)
    except httpx.ConnectError:
        sys.exit(f"Could not reach {args.server}. Is the server running?")
    flagged = [line for line in case["lines"] if line["verdict"] in NEEDS_A_LOOK]
    print(f"{len(case['lines'])} promises heard, {len(flagged)} to look at")
    for line in flagged:
        print(f"\n[{line['verdict']}] at {line['time']}  {line['said']}")
        print(f"   {line['headline']}")
        print(f"   {line['caption']}")


if __name__ == "__main__":
    main()
