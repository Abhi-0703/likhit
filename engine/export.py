"""Turn a checked case into the one file the website reads.

    python -m engine.export results/savitri/case.json --demo web/demo.yaml --out web/case-data.js
"""

import argparse
import json
from pathlib import Path

import yaml

from engine import checks, letters
from engine.models import Case, Clause, Finding

NOT_FLAGGED = {
    "hedged": "It was a “maybe”, not a promise.",
    "question": "It was a question, not a promise.",
    "retracted": "The seller took it back.",
}
PADDING = 0.25  # seconds kept after a sentence, so its last sound is not cut off


def clock(seconds: float) -> str:
    return f"{int(seconds) // 60}:{int(seconds) % 60:02d}"


def holds(clause: Clause, page: int, box: list[float]) -> bool:
    """Is the middle of this box inside the clause?"""
    x, y = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
    left, top, right, bottom = clause.box
    return clause.page == page and left <= x <= right and top <= y <= bottom


def evidence(finding: Finding, case: Case) -> tuple[list[dict], list[Clause]]:
    """Where on the policy the answer is: boxes to highlight, and the passages they sit in."""
    if finding.clause_ids:
        by_id = {c.id: c for c in case.clauses}
        clauses = [by_id[i] for i in finding.clause_ids]
        return [{"page": c.page, "box": c.box} for c in clauses], clauses

    marks, clauses = [], []
    fields = {f.name: f for f in case.fields}
    for name in finding.field_names:
        field = fields.get(name)
        if not field or not field.box or field.confidence < checks.TRUSTED:
            continue
        clause = next((c for c in case.clauses if c.box and holds(c, field.page, field.box)), None)
        # Start the highlight at the left edge of the passage, so the label is marked with its number.
        left = clause.box[0] if clause else field.box[0]
        marks.append({"page": field.page, "box": [left, *field.box[1:]]})
        if clause and clause not in clauses:
            clauses.append(clause)
    return marks, clauses


def caption(verdict: str, clauses: list[Clause], paper: str = "policy") -> str:
    if not clauses:
        if verdict == "not_found":
            return f"We read all of the {paper} and found nothing about this."
        return "We found no clause about this, but not firmly enough to say there is none."
    numbered = [c.heading.split(". ", 1) for c in clauses if c.heading[:1].isdigit()]
    if len(numbered) == len(clauses) and len(clauses) > 1:
        where = "clauses " + " and ".join(number for number, _ in numbered)
    elif numbered:
        where = f"clause {numbered[0][0]}, {numbered[0][1]}"
    else:
        where = clauses[0].heading
    return f"Page {clauses[0].page} of the {paper}, {where}"


def how_decided(finding: Finding) -> str:
    if finding.method == "exact":
        return "Worked out in code from the figures in the policy"
    if finding.verdict == "not_found":
        return "Sarvam Prism found the nearest clauses silent on this"
    if finding.probability:
        return f"Judged by Sarvam Prism, {finding.probability:.0%} probability"
    return "Sarvam Prism was not sure enough either way"


def figures(case: Case) -> dict | None:
    """The money in and out, only if every number was read with enough confidence."""
    known = {f.name: f.value for f in case.fields if f.value is not None and f.confidence >= checks.TRUSTED}
    names = ["annual_premium", "premium_payment_years", "policy_term_years", "guaranteed_maturity_benefit"]
    if case.real_return_percent is None or any(name not in known for name in names):
        return None
    premium, premium_years, term, maturity = (known[name] for name in names)
    told = next((p.value for p in case.promises if p.type == "guaranteed_return" and p.commitment == "firm"), None)
    return {
        "premium": letters.money(premium),
        "premiumYears": int(premium_years),
        "termYears": int(term),
        "paid": letters.money(premium * premium_years),
        "back": letters.money(maturity),
        "rate": letters.plain_number(case.real_return_percent),
        "told": letters.plain_number(told) if told is not None else None,
    }


def answer_for_complaint(finding: Finding, promise_type: str, clauses: list[Clause], case: Case, paper: str) -> str:
    if promise_type == "guaranteed_return" and finding.method == "exact":
        return (f"The guaranteed amounts in the policy work out to about "
                f"{letters.plain_number(case.real_return_percent)}% a year. Bonuses are not guaranteed.")
    if finding.method == "exact":
        return finding.reason
    quoted = " ".join(f"“{c.text}”" for c in clauses)
    where = caption(finding.verdict, clauses, paper).replace("Page", "page", 1).replace(f" of the {paper}", "")
    return f"The {paper} says ({where}): {quoted}"


def build(case: Case, demo: dict, pack: dict) -> dict:
    wording = pack["wording"]
    paper = wording.get("paper", "policy")
    language = pack.get("local", "hi")
    local = {"headlines": wording[f"headlines_{language}"]}
    topics = wording[f"topics_{language}"]
    from_memory = case.source == "memory"
    utterances = {u.id: u for u in case.utterances}
    promises = {p.id: p for p in case.promises}

    lines, problems = [], []
    for finding in sorted(case.findings, key=lambda f: (utterances[promises[f.promise_id].utterance_ids[0]].start, f.promise_id)):
        promise = promises[finding.promise_id]
        start = utterances[promise.utterance_ids[0]].start
        marks, clauses = evidence(finding, case)
        lines.append({
            "said": promise.quote,
            "start": start,
            "end": round(utterances[promise.utterance_ids[-1]].end + PADDING, 3),
            "time": "" if from_memory else clock(start),
            "type": promise.type,
            "topic": wording["topics"].get(promise.type, wording["topics"]["other"]),
            "topicLocal": topics.get(promise.type, topics["other"]),
            "verdict": finding.verdict,
            "headline": letters.headline(promise, finding.verdict, case.real_return_percent, wording),
            "headlineLocal": letters.headline(promise, finding.verdict, case.real_return_percent, local),
            "how": how_decided(finding),
            "caption": caption(finding.verdict, clauses, paper),
            "passages": [c.text for c in clauses],
            "marks": marks,
            "ask": None if finding.verdict == "written" else letters.question(promise, wording, language),
        })
        if prefix := demo.get("speech"):  # where the spoken version of this result is
            lines[-1]["speech"] = f"{prefix}{len(lines) - 1}.mp3"
        if finding.verdict == "contradicted":
            problems.append({"time": clock(start), "said": promise.quote,
                             "answer": answer_for_complaint(finding, promise.type, clauses, case, paper)})

    return {
        "buyer": demo["buyer"],
        "language": language,  # of the talk, mixed with English
        "lines": lines,
        "notFlagged": [{"said": p.quote, "why": NOT_FLAGGED[p.commitment]}
                       for p in case.promises if p.commitment != "firm"],
        "source": case.source,
        "paper": paper,
        "transcript": [{"id": u.id, "time": "" if from_memory else clock(u.start), "who": u.role.title(),
                        "text": u.text} for u in case.utterances],
        "figures": figures(case),
        "complaint": letters.complaint(problems, demo["buyer"], demo["bank"], demo["insurer"], demo["product"],
                                       case.pack, from_memory),
        # The rules were read for products sold through a bank. None are quoted for loans.
        "rules": letters.RBI_RULES if case.pack == "insurance" else None,
        "files": case.files,
    }


def as_script(data: dict) -> str:
    body = json.dumps(data, ensure_ascii=False, indent=1)
    return f"// Made by engine/export.py from a checked case. Do not edit by hand.\nconst CASE = {body};\n"


def main() -> None:
    parser = argparse.ArgumentParser(description="Make the website's data file from a checked case.")
    parser.add_argument("case", type=Path)
    parser.add_argument("--demo", type=Path, required=True, help="names to show: buyer, bank, insurer, product")
    parser.add_argument("--pack", type=Path, default=Path("packs/insurance.yaml"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    data = build(Case.model_validate_json(args.case.read_text()),
                 yaml.safe_load(args.demo.read_text()), yaml.safe_load(args.pack.read_text()))
    args.out.write_text(as_script(data))
    print(f"{len(data['lines'])} promises written to {args.out}")


if __name__ == "__main__":
    main()
