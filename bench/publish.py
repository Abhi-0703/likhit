"""Put the scored results into the file the website reads, so no number is typed by hand.

    python -m bench.publish
"""

import json
from pathlib import Path

from bench.evaluate import RESULTS, total

OUT = Path(__file__).parent.parent / "web/results-data.js"
NOISE = [(None, "No added noise"), (10, "Busy room (10 dB)"), (5, "Very noisy (5 dB)")]


def read(name: str) -> dict:
    return json.loads((RESULTS / f"{name}.json").read_text())


def build() -> dict:
    insurance, loan = read("insurance-test"), read("loan-test")
    noisy = []
    for snr, label in NOISE:
        if snr is None:  # the same cases as the noisy runs, taken from the quiet run
            names = sorted(read(f"insurance-test-snr{NOISE[1][0]}")["cases"])
            cases = {name: insurance["cases"][name] for name in names}
        else:
            cases = read(f"insurance-test-snr{snr}")["cases"]
        noisy.append({"label": label, "cases": len(cases), **total(cases)})
    judges = read("insurance-judges")
    return {
        "unseen": [{"label": label, "cases": run["cases_run"], **run["totals"]}
                   for label, run in (("Insurance", insurance), ("Loans", loan))],
        "noise": noisy,
        "judges": [{"label": label, **totals} for label, totals in judges["judges"].items()],
        "judged": judges["promises_given_to_a_judge"],
    }


def as_script(data: dict) -> str:
    return ("// Made by bench/publish.py from results/eval. Do not edit by hand.\n"
            f"const RESULTS = {json.dumps(data, indent=1)};\n")


if __name__ == "__main__":
    OUT.write_text(as_script(build()))
    print(f"wrote {OUT}")
