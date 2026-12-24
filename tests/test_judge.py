from types import SimpleNamespace

import pytest

from engine.judge import compare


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
