"""Run one case from a recording and a document to checked findings.

    python -m engine.pipeline bench/cases/savitri --out results/savitri/case.json
"""

import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import yaml

from engine import paper as papers, promises, roles, verify
from engine.cache import file_hash
from engine.languages import LANGUAGES, in_language
from engine.models import Case, Utterance
from engine.sarvam import stt
from engine.sarvam.client import get_client
from engine.transcript import split_sentences

VERSION = "0.1.0"


def _claim(type: str, claim_en: str, value: float | None = None, commitment: str = "firm") -> dict:
    """A worked example's answer, with the parts most claims share filled in."""
    return {"confirms_earlier": False, "type": type, "claim_en": claim_en, "value": value, "commitment": commitment}


def examples_of(pack: dict) -> list:
    """The pack's own worked examples, shaped as questions and ideal answers."""
    return [(f"LINE: {e['line']}", {"claims": [_claim(**c) for c in e["claims"]]}) for e in pack.get("examples", [])]


def listen(audio: Path, pack: dict) -> list[Utterance]:
    """Turn a recording into timed sentences, with the voices separated."""
    blocks, words = stt.transcribe_with_speakers(get_client, audio, pack["language"], 2, pack["keyterms"],
                                                  pack.get("mode", "codemix"))
    return split_sentences(blocks, words)


def check(utterances: list[Utterance], paper: Path, pack: dict, case_id: str, files: dict[str, str],
          on_step: Callable[[str], None] = print, source: str = "recording") -> Case:
    """Compare what was said with the document. Lines that already have a role keep it."""
    on_step("Reading the document")
    read = papers.read(get_client, paper, pack)

    on_step("Finding promises")
    if all(u.role == "unknown" for u in utterances):
        roles.label_roles(get_client, utterances, pack.get("language_name", "Hindi"))
    found, notes = promises.find_promises(get_client, utterances, pack["promise_types"], examples_of(pack),
                                          pack.get("language_name", "Hindi"))

    on_step("Comparing each promise with the document")
    dropped, trusted = list(notes), []
    for promise in found:
        if problem := verify.problem_with(promise, utterances):
            dropped.append(f"{promise.quote!r}: {problem}")
        else:
            trusted.append(promise)

    findings = papers.judge_promises(get_client, trusted, read)

    return Case(
        id=case_id, pack=pack["name"], created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        files={**files, paper.name: file_hash(paper)}, source=source,
        utterances=utterances, promises=trusted, clauses=read.clauses, fields=read.fields,
        findings=sorted(findings, key=lambda f: f.promise_id), real_return_percent=read.rate, dropped=dropped,
    )


def run(audio: Path, paper: Path, pack: dict, case_id: str, seller: str | None = None,
        on_step: Callable[[str], None] = print) -> Case:
    on_step("Transcribing, with speakers separated")
    utterances = listen(audio, pack)
    if seller is not None:  # the user told us which voice is the seller
        for utterance in utterances:
            utterance.role = "seller" if utterance.speaker_id == seller else "buyer"
    return check(utterances, paper, pack, case_id, {audio.name: file_hash(audio)}, on_step)


def report(case: Case) -> None:
    promises_by_id = {p.id: p for p in case.promises}
    clause_by_id = {c.id: c for c in case.clauses}
    for finding in case.findings:
        promise = promises_by_id[finding.promise_id]
        sure = f", {finding.probability:.2f}" if finding.probability else ""
        print(f"\n[{finding.verdict.upper()}] ({finding.method}{sure}) {promise.quote}")
        print(f"   {finding.reason}")
        for clause_id in finding.clause_ids[:2]:
            clause = clause_by_id[clause_id]
            print(f"   page {clause.page}, {clause.heading}: {clause.text[:90]}")
    for promise in case.promises:
        if promise.commitment != "firm":
            print(f"\n[not flagged: {promise.commitment}] {promise.quote}")
    for note in case.dropped:
        print(f"\n[note] {note}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Check a sales pitch against its document.")
    parser.add_argument("folder", type=Path, help="folder with pitch.mp3 and policy.pdf")
    parser.add_argument("--pack", type=Path, default=Path("packs/insurance.yaml"))
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--language", choices=LANGUAGES, default="hi", help="the language mixed with English")
    parser.add_argument("--seller", help="speaker id of the seller, if you want to override the guess")
    args = parser.parse_args()

    case = run(args.folder / "pitch.mp3", args.folder / "policy.pdf",
               in_language(yaml.safe_load(args.pack.read_text()), args.language), args.folder.name, args.seller)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(case.model_dump_json(indent=1))
    report(case)
    print(f"\nReal guaranteed return: {case.real_return_percent}% a year. Saved to {args.out}")


if __name__ == "__main__":
    main()
