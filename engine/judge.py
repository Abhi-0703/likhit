"""Ask Sarvam Prism whether one clause backs up one spoken promise."""

from dataclasses import dataclass

from engine.cache import cached
from engine.models import Clause, Finding, Promise

THRESHOLD = 0.9
# Saying a clause is silent accuses nobody, so it only needs to be likelier than not.
SILENT_THRESHOLD = 0.5

RELATIONS = {
    "supports": "The clause confirms the promise",
    "contradicts": "The clause says something that cannot be true if the promise is true",
    "silent": "The clause does not address the promise",
}


@dataclass(frozen=True)
class Judgement:
    relation: str
    probability: float

    @property
    def is_certain(self) -> bool:
        return self.probability >= THRESHOLD


def compare(client, promise: str, clause: str) -> Judgement:
    response = client.decisions.create(
        model="sarvam-prism",
        state={"spoken_promise": promise, "written_clause": clause},
        questions={
            "relation": {
                "type": "choice",
                "instructions": "How does the written clause relate to the spoken promise?",
                "criteria": RELATIONS,
            }
        },
    )
    answer = response.answers["relation"]
    # Use the option's own probability. `answer.confidence` is rescaled and reads lower.
    return Judgement(answer.choice, answer.probabilities[answer.choice])


def decide(promise: Promise, judged: list[tuple[Clause, Judgement]], document_complete: bool) -> Finding:
    """Combine the judgements on several clauses into one verdict."""
    def certain(relation: str) -> list[tuple[Clause, Judgement]]:
        return [(c, j) for c, j in judged if j.relation == relation and j.is_certain]

    def finding(verdict: str, reason: str, pairs: list[tuple[Clause, Judgement]]) -> Finding:
        return Finding(
            promise_id=promise.id, verdict=verdict, method="model", reason=reason,
            clause_ids=list(dict.fromkeys(c.id for c, _ in pairs)),  # each clause once, in order
            probability=round(max(j.probability for _, j in pairs), 3) if pairs else None,
        )

    supports, contradicts = certain("supports"), certain("contradicts")
    if supports and contradicts:
        return finding("unclear", "One clause seems to support this and another to deny it.", contradicts + supports)
    if contradicts:
        return finding("contradicted", "A clause in the document says otherwise.", contradicts)
    if supports:
        return finding("written", "The document says this.", supports)
    if document_complete and judged and all(j.relation == "silent" and j.probability > SILENT_THRESHOLD for _, j in judged):
        return finding("not_found", "No clause we read mentions this.", [])
    leaning = sorted((p for p in judged if p[1].relation != "silent"), key=lambda p: -p[1].probability)[:2]
    return finding("unclear", "We are not sure enough either way. Ask for it in writing.", leaning)


def judge_clause(get_client, claim: str, clause: Clause) -> Judgement:
    """Ask Prism about one clause, remembering the answer."""
    text = f"{clause.heading}: {clause.text}" if clause.heading else clause.text

    def call() -> dict:
        judgement = compare(get_client(), claim, text)
        return {"relation": judgement.relation, "probability": judgement.probability}

    return Judgement(**cached("prism", {"claim": claim, "clause": text, "relations": RELATIONS}, call))
