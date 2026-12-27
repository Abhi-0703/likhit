"""Read a document once, then judge any number of promises against it.

An uploaded case does both in one go. Live mode reads the paper before the talk starts, and
judges each promise as it is heard.
"""

from dataclasses import dataclass
from pathlib import Path

from engine import checks, document, judge, retrieve, returns
from engine.models import Clause, Field, Finding, Promise
from engine.sarvam import docai


def real_return(fields: list[Field]) -> float | None:
    known = {f.name: f.value for f in fields if f.value is not None and f.confidence >= checks.TRUSTED}
    needed = ["annual_premium", "premium_payment_years", "policy_term_years", "guaranteed_maturity_benefit"]
    if any(name not in known for name in needed):
        return None  # no number is better than a guessed one
    premium, premium_years, term, maturity = (known[name] for name in needed)
    return returns.yearly_return(premium, int(premium_years), int(term), maturity)


@dataclass
class Paper:
    clauses: list[Clause]
    fields: list[Field]
    complete: bool  # only a fully read paper lets us say something is not in it
    rate: float | None  # what the guaranteed amounts really work out to, a year


def read(get_client, path: Path, pack: dict) -> Paper:
    parsed = docai.parse(get_client, path, "en-IN")
    fields = document.fields_from_extract(docai.extract(get_client, path, "en-IN", pack["fields"]))
    return Paper(document.clauses_from_parse(parsed), fields, document.is_complete(parsed), real_return(fields))


def judge_promises(get_client, promises: list[Promise], paper: Paper) -> list[Finding]:
    """A verdict for each firm promise: from the figures where code can, from the model where not."""
    findings: list[Finding] = []
    for_model = []
    for promise in (p for p in promises if p.commitment == "firm"):
        if check := checks.exact_check(promise, paper.fields, paper.rate):
            findings.append(Finding(promise_id=promise.id, verdict=check.verdict, method="exact",
                                    reason=check.reason, field_names=check.field_names))
        else:
            for_model.append(promise)

    claims = [(promise, claim) for promise in for_model for claim in [promise.claim_en, *promise.also]]
    nearest = retrieve.likely_clauses([claim for _, claim in claims], paper.clauses)
    for promise in for_model:
        judged = [
            (clause, judge.judge_clause(get_client, claim, clause))
            for (owner, claim), likely in zip(claims, nearest) if owner.id == promise.id
            for clause in likely
        ]
        findings.append(judge.decide(promise, judged, paper.complete))
    return findings
