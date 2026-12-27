"""Run many test cases and count what Likhit got right and wrong.

    python -m bench.evaluate dev --limit 5    # a trial
    python -m bench.evaluate dev              # the whole set
    python -m bench.evaluate test             # held out: report it, never tune on it
    python -m bench.evaluate test --limit 6 --snr 10   # the same cases with noise added
    python -m bench.evaluate hard --typed         # no sound: the script lines are used as the transcript

`hard` holds practice cases for known mistakes; `fresh` is a second held-out set for after fixing them.

Saved answers are reused, so running the same cases again is free.
"""

import argparse
import json
import shutil
from pathlib import Path

import yaml

from bench import make_case
from bench.noise import make_noisy
from bench.score import score, script_line
from engine.models import Utterance
from engine.pipeline import check, run

ROOT = Path(__file__).parent
RESULTS = ROOT.parent / "results/eval"


def measure(case: dict, scenario: dict) -> dict:
    """Counts for one case, and every mistake written out."""
    rows, extras = score(case, scenario)
    texts = [text for _, text in scenario["script"]]
    speaker = {u["id"]: scenario["script"][script_line(u["text"], texts) - 1][0] for u in case["utterances"]}
    buyer_lines = [u for u in case["utterances"] if speaker[u["id"]] == "buyer"]
    claims = [(want, got) for *_, want, got in rows if want != "not_flagged"]
    mistakes = [
        {"line": line, "said": texts[line - 1], "type": kind, "expected": want, "got": got}
        for line, kind, want, got in rows if want != got
    ] + [
        {"line": line, "said": texts[line - 1], "type": kind, "expected": "nothing", "got": got}
        for line, kind, got in extras
    ]
    return {
        "expected": len(rows),
        "correct": sum(want == got for *_, want, got in rows),
        "claims": len(claims),
        "claims_found": sum(got != "missed" for _, got in claims),
        "claims_correct": sum(want == got for want, got in claims),
        "contradictions": sum(want == "contradicted" for want, _ in claims),
        "contradictions_caught": sum(want == got == "contradicted" for want, got in claims),
        "said_contradicted": sum(got == "contradicted" for *_, got in rows) + sum(v == "contradicted" for *_, v in extras),
        # Claims that must not be flagged: the buyer says it, or the seller hedges or takes it back.
        "traps": sum(want == "not_flagged" for *_, want, _ in rows),
        "traps_left_alone": sum(want == got == "not_flagged" for *_, want, got in rows),
        # The number that matters most: saying the document contradicts something when it does not.
        "false_contradicted": sum(m["got"] == "contradicted" for m in mistakes),
        "extra_findings": len(extras),
        "buyer_lines": len(buyer_lines),
        "buyer_lines_blamed_on_seller": sum(u["role"] == "seller" for u in buyer_lines),
        "mistakes": mistakes,
    }


def total(cases: dict[str, dict]) -> dict:
    counts = [name for name in next(iter(cases.values())) if name != "mistakes"]
    return {name: sum(case[name] for case in cases.values()) for name in counts}


def run_typed(name: str, pack: dict, scenario: dict):
    """Check the script itself, as if it had been transcribed perfectly. Tests understanding only."""
    paper = ROOT / "cases" / name / "policy.pdf"
    if not paper.exists():
        paper.parent.mkdir(parents=True, exist_ok=True)
        make_case.make_policy(scenario["policy"], paper)
    lines = [Utterance(id=n, speaker_id="0", start=0, end=0, text=text)
             for n, (_, text) in enumerate(scenario["script"], start=1)]
    return check(lines, paper, pack, name, {})


def run_case(name: str, pack: dict, snr: float | None = None, typed: bool = False) -> dict:
    scenario = yaml.safe_load((ROOT / "scenarios" / f"{name}.yaml").read_text())
    folder = ROOT / "cases" / name
    if typed:
        case = run_typed(name, pack, scenario)
        return save_and_measure(f"{name}-typed", case, scenario)
    if not (folder / "pitch.mp3").exists() or not (folder / "policy.pdf").exists():
        make_case.main(name)
    if snr is not None:  # same words, same document, noisier room
        clean, name = folder, f"{name}-snr{snr:g}"
        folder = ROOT / "cases" / name
        if not (folder / "pitch.mp3").exists():
            make_noisy(clean / "pitch.mp3", folder / "pitch.mp3", snr)
            shutil.copy(clean / "policy.pdf", folder / "policy.pdf")
    case = run(folder / "pitch.mp3", folder / "policy.pdf", pack, folder.name)
    return save_and_measure(name, case, scenario)


def save_and_measure(name: str, case, scenario: dict) -> dict:
    out = RESULTS / "cases" / f"{name}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(case.model_dump_json(indent=1))
    return measure(case.model_dump(), scenario)


def main() -> None:
    parser = argparse.ArgumentParser(description="Score Likhit on a set of test cases.")
    parser.add_argument("set", choices=["dev", "test", "hard", "fresh"])
    parser.add_argument("--kind", default="insurance")
    parser.add_argument("--limit", type=int, help="run only the first few cases")
    parser.add_argument("--snr", type=float, help="add noise: how many decibels quieter than the voices")
    parser.add_argument("--typed", action="store_true", help="skip sound: use the script as the transcript")
    args = parser.parse_args()

    names = sorted(f"{args.kind}/{path.stem}" for path in (ROOT / "scenarios" / args.kind).glob(f"{args.set}-*.yaml"))
    pack = yaml.safe_load(Path(f"packs/{args.kind}.yaml").read_text())
    cases, failed = {}, {}
    for name in names[: args.limit]:
        print(f"\n=== {name}", flush=True)
        try:
            cases[name] = run_case(name, pack, args.snr, args.typed)
        except Exception as error:  # one bad call should not lose the other cases
            failed[name] = f"{type(error).__name__}: {str(error)[:300]}"
            print("FAILED", failed[name])
            continue
        print(f"{cases[name]['correct']} of {cases[name]['expected']} correct", flush=True)

    if not cases:
        raise SystemExit("No case finished.")
    label = f"{args.kind}-{args.set}" + (f"-snr{args.snr:g}" if args.snr is not None else "") + ("-typed" if args.typed else "")
    summary = {"snr": args.snr, "set": args.set, "kind": args.kind, "cases_run": len(cases), "cases_failed": failed,
               "totals": total(cases), "cases": cases}
    RESULTS.mkdir(parents=True, exist_ok=True)
    (RESULTS / f"{label}.json").write_text(json.dumps(summary, ensure_ascii=False, indent=1))

    print("\n" + json.dumps(summary["totals"], indent=1))
    for name, case in cases.items():
        for m in case["mistakes"]:
            print(f"{name} line {m['line']} {m['type']}: expected {m['expected']}, got {m['got']}  | {m['said']}")


if __name__ == "__main__":
    main()
