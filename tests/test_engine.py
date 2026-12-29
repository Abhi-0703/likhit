import ast
from pathlib import Path

import pytest

from engine.checks import exact_check, rupees
from engine.judge import Judgement, decide
from engine.models import Clause, Field, Promise, Utterance
from engine.promises import build_promises
from engine.returns import yearly_return
from engine.roles import keep_corrections_with_the_seller
from engine.transcript import split_sentences
from engine.verify import numbers_in, problem_with, takes_back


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
    line = Utterance(id=1, speaker_id="0", role="seller", start=0, end=1, text="साल का ₹10,00,000")
    claim = dict(confirms_earlier=False, type="premium_amount", claim_en="c", value=100_000, commitment="firm")

    promises, notes = build_promises({1: [claim]}, [line])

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


@pytest.mark.parametrize("da, za, fa", [("\u095c", "\u095b", "\u095e"), ("\u0921\u093c", "\u091c\u093c", "\u092b\u093c")])
def test_dotted_hindi_letters_are_read_however_they_are_stored(da, za, fa):
    """ड़, ज़ and फ़ look the same as one character or as a letter and a dot."""
    assert numbers_in(f"2 करो{da}") == {20_000_000}
    assert numbers_in(f"5 ह{za}ार") == {5_000}
    assert takes_back(f"मा{fa} कीजिए")


def test_the_engine_cannot_see_the_answer_keys():
    for path in Path("engine").rglob("*.py"):
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [node.module or ""] if isinstance(node, ast.ImportFrom) else [a.name for a in node.names]
                assert not any(n.split(".")[0] == "bench" for n in names), f"{path} imports bench"


@pytest.mark.parametrize("line, taken_back", [
    ("That was wrong, the return is not fixed.", True),
    ("My mistake, there are charges.", True),
    ("You cannot go wrong with this plan.", False),
])
def test_an_english_correction_is_noticed(line, taken_back):
    assert takes_back(line) is taken_back


@pytest.mark.parametrize("line, numbers", [
    ("You will get twelve percent every year.", {12}),
    ("Return it within thirty days, or pay for twenty-five years.", {30, 25}),
    ("Ten lakh rupees, and one more thing.", {1_000_000}),
])
def test_english_number_words_before_a_unit_are_read(line, numbers):
    assert numbers_in(line) == numbers


def test_one_point_across_two_sentences_is_one_promise():
    lines = [Utterance(id=i, speaker_id="0", role="seller", start=i, end=i + 1, text=t)
             for i, t in ((1, "Health cover is free."), (2, "Hospital bills too."))]
    claim = dict(confirms_earlier=False, type="other_cover", claim_en="c", value=None, commitment="firm")

    promises, _ = build_promises({1: [claim], 2: [claim]}, lines)

    assert [(p.utterance_ids, p.quote) for p in promises] == [([1, 2], "Health cover is free. Hospital bills too.")]
    assert problem_with(promises[0], lines) is None


def claim(kind: str, value: float | None) -> dict:
    return {"confirms_earlier": False, "type": kind, "claim_en": kind, "value": value, "commitment": "firm"}


def seller(number: int, text: str) -> Utterance:
    return Utterance(id=number, speaker_id="0", role="seller", start=number, end=number + 1, text=text)


def test_a_claim_borrowed_from_another_line_is_dropped():
    lines = [seller(1, "return market पर depend करता है।"), seller(2, "family को ₹40,00,000 मिलेंगे।")]
    found, notes = build_promises({1: [claim("other_cover", 4_000_000)]}, lines)

    assert found == [] and "another line" in notes[0]


def test_a_sum_of_money_is_not_a_yearly_return():
    line = seller(1, "20 साल बाद आपको ₹8,70,000 पक्के मिलेंगे।")
    found, _ = build_promises({1: [claim("maturity_amount", 870_000), claim("guaranteed_return", 870_000)]}, [line])

    assert [(p.type, p.value) for p in found] == [("maturity_amount", 870_000)]


def test_the_buyers_lines_make_no_promises():
    line = Utterance(id=1, speaker_id="0", role="buyer", start=0, end=1, text="11% पक्का है ना?")

    assert build_promises({1: [claim("guaranteed_return", 11)]}, [line]) == ([], [])


def test_taking_a_claim_back_cancels_it():
    lines = [seller(1, "इसमें 11% guaranteed है।"), seller(2, "नहीं नहीं, sorry, guaranteed नहीं।")]
    back = {**claim("guaranteed_return", None), "commitment": "retracted"}
    found, _ = build_promises({1: [claim("guaranteed_return", 11)], 2: [back]}, lines)

    assert [p.commitment for p in found] == ["retracted"]


def test_a_correction_in_words_replaces_the_line_before():
    lines = [seller(1, "12 percent guaranteed है।"), seller(3, "sorry, 12 नहीं, 4 percent।")]
    found, _ = build_promises({1: [claim("guaranteed_return", 12)], 3: [claim("guaranteed_return", 4)]}, lines)

    assert [(p.value, p.commitment) for p in found] == [(12, "retracted"), (4, "firm")]


def test_an_apology_about_something_else_changes_nothing():
    lines = [seller(1, "साल का 50,000।"), seller(2, "sorry, देर हो गई। कोई charge नहीं।")]
    found, _ = build_promises({1: [claim("premium_amount", 50000)], 2: [claim("charges", None)]}, lines)

    assert [p.commitment for p in found] == ["firm", "firm"]


def test_a_correction_labelled_as_the_customers_goes_back_to_the_seller():
    lines = [seller(1, "पूरा पैसा कभी भी।"), seller(2, "माफ़ कीजिए, 3 साल बाद।"), seller(3, "गलत तो नहीं?")]
    lines[1].role = lines[2].role = "buyer"
    keep_corrections_with_the_seller(lines)

    assert [u.role for u in lines] == ["seller", "seller", "buyer"]


def test_a_lone_word_right_after_a_sentence_stays_with_it():
    blocks = [{"speaker_id": "0", "start": 0.0, "end": 2.0, "text": "guaranteed नहीं।"},
              {"speaker_id": "1", "start": 2.1, "end": 2.3, "text": "है।"},
              {"speaker_id": "1", "start": 3.0, "end": 3.4, "text": "अच्छा।"}]

    assert [u.text for u in split_sentences(blocks, [])] == ["guaranteed नहीं। है।", "अच्छा।"]


def test_no_charge_for_closing_early_is_one_point():
    line = seller(1, "कभी भी बंद कर दीजिए, एक रुपया extra नहीं लगेगा।")
    found, _ = build_promises({1: [claim("prepayment", 0), claim("charges", None)]}, [line])

    assert [p.type for p in found] == ["prepayment"]
