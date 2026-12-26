from types import SimpleNamespace

import pytest

from engine.judge import Judgement, compare, decide
from engine.models import Clause, Promise

PROMISE = Promise(id=1, utterance_ids=[1], quote="q", claim_en="c", type="other_cover", value=None, commitment="firm")


def judged(name: str, relation: str, probability: float):
    return Clause(id=name, page=1, heading="", text=name, box=[]), Judgement(relation, probability)


def client_answering(choice, probabilities):
    answer = SimpleNamespace(choice=choice, probabilities=probabilities, confidence=0.0)
    create = lambda **_: SimpleNamespace(answers={"relation": answer})
    return SimpleNamespace(decisions=SimpleNamespace(create=create))


@pytest.mark.parametrize("probability, certain", [(0.95, True), (0.9, True), (0.89, False)])
def test_certainty_uses_the_option_probability(probability, certain):
    client = client_answering("contradicts", {"supports": 0.0, "contradicts": probability, "silent": 1 - probability})

    judgement = compare(client, "Withdraw any time", "No withdrawal for two years")

    assert judgement.relation == "contradicts"
    assert judgement.is_certain is certain


def test_a_fairly_sure_silence_on_every_clause_is_not_found():
    silent = [judged("a", "silent", 0.97), judged("b", "silent", 0.64)]

    assert decide(PROMISE, silent, True).verdict == "not_found"
