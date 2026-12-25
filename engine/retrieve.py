"""Pick the few clauses most likely to be about a promise, so the judge reads only those."""

import math

from engine.models import Clause
from engine.sarvam.embed import embed

TOP = 5


def similarity(a: list[float], b: list[float]) -> float:
    """Cosine similarity: 1 means the two point the same way."""
    size = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return sum(x * y for x, y in zip(a, b)) / size if size else 0.0


def likely_clauses(claims: list[str], clauses: list[Clause]) -> list[list[Clause]]:
    """For each claim, the closest clauses. The prefixes are the ones the model was trained with."""
    if not claims:
        return []
    vectors = embed(
        [f"title: {c.heading or 'none'} | text: {c.text}" for c in clauses]
        + [f"task: search result | query: {claim}" for claim in claims]
    )
    documents, queries = vectors[: len(clauses)], vectors[len(clauses):]
    return [
        [clause for clause, _ in sorted(zip(clauses, documents), key=lambda p: -similarity(query, p[1]))[:TOP]]
        for query in queries
    ]
