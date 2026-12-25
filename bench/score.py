"""Compare a case file with its answer key.

    python -m bench.score savitri

The engine never imports this: it must not be able to see the answers.
"""

import json
import sys
from difflib import SequenceMatcher
from pathlib import Path

import yaml

ROOT = Path(__file__).parent


def script_line(utterance: str, script: list[str]) -> int:
    """Which script line this piece of transcript came from, counted from 1."""
    def overlap(line: str) -> int:
        matcher = SequenceMatcher(None, utterance, line, autojunk=False)
        return sum(block.size for block in matcher.get_matching_blocks())

    return max(range(len(script)), key=lambda i: overlap(script[i])) + 1


def score(case: dict, scenario: dict) -> tuple[list[tuple], list[tuple]]:
    """Return (rows, extras): each key entry with what we got, and findings the key does not mention."""
    script = [text for _, text in scenario["script"]]
    lines = {u["id"]: script_line(u["text"], script) for u in case["utterances"]}
    promises = {p["id"]: p for p in case["promises"]}
    found = [
        (lines[promises[f["promise_id"]]["utterance_ids"][0]], promises[f["promise_id"]]["type"], f["verdict"])
        for f in case["findings"]
    ]
    used, rows = set(), []
    for entry in scenario["key"]:
        on_line = [i for i, (line, _, _) in enumerate(found) if line == entry["line"] and i not in used]
        pick = next((i for i in on_line if found[i][1] == entry["type"]), on_line[0] if on_line else None)
        if pick is not None:
            used.add(pick)
        got = found[pick][2] if pick is not None else ("not_flagged" if entry["verdict"] == "not_flagged" else "missed")
        rows.append((entry["line"], entry["type"], entry["verdict"], got))
    return rows, [f for i, f in enumerate(found) if i not in used]


def main(name: str) -> None:
    case = json.loads((Path("results") / name / "case.json").read_text())
    scenario = yaml.safe_load((ROOT / "scenarios" / f"{name}.yaml").read_text())
    rows, extras = score(case, scenario)
    for line, kind, want, got in rows:
        print(f"{'ok ' if want == got else 'XX '} line {line:2} {kind:18} expected {want:13} got {got}")
    for line, kind, verdict in extras:
        print(f"    extra: line {line} {kind} -> {verdict}")
    print(f"\n{sum(want == got for *_, want, got in rows)} of {len(rows)} correct, {len(extras)} extra findings")


if __name__ == "__main__":
    main(sys.argv[1])
