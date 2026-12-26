"""Run one case from a recording and a document to checked findings.

    python -m engine.pipeline bench/cases/savitri --out results/savitri/case.json
"""

import argparse
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import yaml

from engine import checks, document, judge, promises, retrieve, returns, roles, verify
from engine.cache import file_hash
from engine.models import Case, Field, Finding, Utterance
from engine.sarvam import docai, stt
from engine.sarvam.client import get_client
from engine.transcript import split_sentences

VERSION = "0.1.0"


def real_return(fields: list[Field]) -> float | None:
    known = {f.name: f.value for f in fields if f.value is not None and f.confidence >= checks.TRUSTED}
    needed = ["annual_premium", "premium_payment_years", "policy_term_years", "guaranteed_maturity_benefit"]
    if any(name not in known for name in needed):
        return None  # no number is better than a guessed one
    premium, premium_years, term, maturity = (known[name] for name in needed)
    return returns.yearly_return(premium, int(premium_years), int(term), maturity)


def _claim(type: str, claim_en: str, value: float | None = None, commitment: str = "firm") -> dict:
    """A worked example's answer, with the parts most claims share filled in."""
    return {"confirms_earlier": False, "type": type, "claim_en": claim_en, "value": value, "commitment": commitment}


def listen(audio: Path, pack: dict) -> list[Utterance]:
    """Turn a recording into timed sentences, with the voices separated."""
    blocks, words = stt.transcribe_with_speakers(get_client, audio, pack["language"], 2, pack["keyterms"])
    return split_sentences(blocks, words)


def check(utterances: list[Utterance], paper: Path, pack: dict, case_id: str, files: dict[str, str],
          on_step: Callable[[str], None] = print, source: str = "recording") -> Case:
    """Compare what was said with the document. Lines that already have a role keep it."""
    on_step("Reading the document")
    parsed = docai.parse(get_client, paper, "en-IN")
    clauses = document.clauses_from_parse(parsed)
    fields = document.fields_from_extract(docai.extract(get_client, paper, "en-IN", pack["fields"]))

    on_step("Finding promises")
    if all(u.role == "unknown" for u in utterances):
        roles.label_roles(get_client, utterances)
    examples = [(f"LINE: {e['line']}", {"claims": [_claim(**c) for c in e["claims"]]}) for e in pack.get("examples", [])]
    found, notes = promises.find_promises(get_client, utterances, pack["promise_types"], examples)

    on_step("Comparing each promise with the document")
    dropped, trusted = list(notes), []
    for promise in found:
        if problem := verify.problem_with(promise, utterances):
            dropped.append(f"{promise.quote!r}: {problem}")
        else:
            trusted.append(promise)

    rate = real_return(fields)
    findings: list[Finding] = []
    for_model = []
    for promise in (p for p in trusted if p.commitment == "firm"):
        if check := checks.exact_check(promise, fields, rate):
            findings.append(Finding(promise_id=promise.id, verdict=check.verdict, method="exact",
                                    reason=check.reason, field_names=check.field_names))
        else:
            for_model.append(promise)

    complete = document.is_complete(parsed)
    claims = [(promise, claim) for promise in for_model for claim in [promise.claim_en, *promise.also]]
    nearest = retrieve.likely_clauses([claim for _, claim in claims], clauses)
    for promise in for_model:
        judged = [
            (clause, judge.judge_clause(get_client, claim, clause))
            for (owner, claim), likely in zip(claims, nearest) if owner.id == promise.id
            for clause in likely
        ]
        findings.append(judge.decide(promise, judged, complete))

    return Case(
        id=case_id, pack=pack["name"], created_at=datetime.now(timezone.utc).isoformat(timespec="seconds"),
        files={**files, paper.name: file_hash(paper)}, source=source,
        utterances=utterances, promises=trusted, clauses=clauses, fields=fields,
        findings=sorted(findings, key=lambda f: f.promise_id), real_return_percent=rate, dropped=dropped,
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
    parser.add_argument("--seller", help="speaker id of the seller, if you want to override the guess")
    args = parser.parse_args()

    case = run(args.folder / "pitch.mp3", args.folder / "policy.pdf",
               yaml.safe_load(args.pack.read_text()), args.folder.name, args.seller)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(case.model_dump_json(indent=1))
    report(case)
    print(f"\nReal guaranteed return: {case.real_return_percent}% a year. Saved to {args.out}")


if __name__ == "__main__":
    main()
