import ast
from pathlib import Path

import pytest

from engine.checks import exact_check, rupees
from engine.judge import Judgement, decide
from engine.models import Clause, Field, Promise, Utterance
from engine.promises import build_promises
from engine.returns import yearly_return
from engine.transcript import split_sentences
from engine.verify import numbers_in, problem_with


def promise(kind: str, value: float | None, **changes) -> Promise:
    values = dict(id=1, utterance_ids=[1], quote="q", claim_en="c", type=kind, value=value, commitment="firm")
    return Promise(**{**values, **changes})


def field(name: str, value: float, confidence: float = 0.99) -> Field:
    return Field(name=name, value=value, confidence=confidence)


def test_yearly_return_matches_a_known_answer():
    # 100 paid once, 121 back after two years, is 10% a year.
    assert yearly_return(100, 1, 2, 121) == 10.0
    assert yearly_return(100_000, 5, 15, 525_000) == pytest.approx(0.38, abs=0.01)
    assert yearly_return(100_000, 5, 15, 0) is None


def test_exact_checks():
    assert exact_check(promise("guaranteed_return", 12), [], 0.38).verdict == "contradicted"
    assert exact_check(promise("premium_term", 5), [field("premium_payment_years", 5)], None).verdict == "written"
    assert exact_check(promise("free_look", 45), [field("free_look_days", 30)], None).verdict == "contradicted"
    # A value the reader was unsure of is not used: the model decides instead.
    assert exact_check(promise("withdrawal", 0), [field("surrender_after_years", 2, confidence=0)], None) is None


def test_rupees_use_indian_grouping():
    assert rupees(1_000_000) == "Rs. 10,00,000"
    assert rupees(500) == "Rs. 500"


def test_numbers_are_read_with_lakh_and_commas():
    assert numbers_in("10 लाख and ₹1,00,000 for 5 साल") == {1_000_000, 100_000, 5}


def test_a_number_that_was_not_said_is_ignored():
    line = Utterance(id=1, speaker_id="0", start=0, end=1, text="साल का ₹10,00,000")
    claim = dict(confirms_earlier=False, type="premium_amount", claim_en="c", value=100_000, commitment="firm")

    promises, notes = build_promises({1: [claim]}, [line], "0")

    assert promises[0].value is None and promises[0].quote == line.text and notes


def test_a_promise_must_be_said_by_the_seller():
    buyer = Utterance(id=1, speaker_id="1", role="buyer", start=0, end=1, text="q")

    assert problem_with(promise("other", None), [buyer]) == "it was not said by the seller"


@pytest.mark.parametrize(
    "judged, complete, verdict",
    [
        ([("contradicts", 0.95), ("silent", 0.99)], True, "contradicted"),
        ([("supports", 0.95), ("contradicts", 0.95)], True, "unclear"),
        ([("silent", 0.99)], True, "not_found"),
        ([("silent", 0.99)], False, "unclear"),  # a page was not read, so we cannot say it is missing
        ([("contradicts", 0.7)], True, "unclear"),
    ],
)
def test_combining_clause_judgements(judged, complete, verdict):
    pairs = [(Clause(id=str(i), page=1, heading="", text="t"), Judgement(*j)) for i, j in enumerate(judged)]

    assert decide(promise("other", None), pairs, complete).verdict == verdict


def test_sentences_get_their_own_times():
    words = [{"text": "Hello.", "start": 0.0, "end": 0.5}, {"text": "Bye.", "start": 1.0, "end": 1.4}]
    blocks = [{"speaker_id": "0", "start": 0.0, "end": 1.4, "text": "Hello. Bye."}]

    assert [(u.text, u.start) for u in split_sentences(blocks, words)] == [("Hello.", 0.0), ("Bye.", 1.0)]


def test_the_engine_cannot_see_the_answer_keys():
    for path in Path("engine").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
                assert not any(n.split(".")[0] == "bench" for n in names), f"{path} imports bench"


def test_one_point_across_two_sentences_is_one_promise():
    lines = [Utterance(id=i, speaker_id="0", role="seller", start=i, end=i + 1, text=t)
             for i, t in ((1, "Health cover is free."), (2, "Hospital bills too."))]
    claim = dict(confirms_earlier=False, type="other_cover", claim_en="c", value=None, commitment="firm")

    promises, _ = build_promises({1: [claim], 2: [claim]}, lines, "0")

    assert [(p.utterance_ids, p.quote) for p in promises] == [([1, 2], "Health cover is free. Hospital bills too.")]
    assert problem_with(promises[0], lines) is None
