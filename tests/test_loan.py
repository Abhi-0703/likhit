"""The loan checks, the real cost of a loan, and the loan test cases."""

import pytest
import yaml

from bench import generate_loan
from engine.checks import exact_check
from engine.models import Field, Promise
from engine.returns import loan_cost

MADE = generate_loan.scenarios()


def promise(kind: str, value: float) -> Promise:
    return Promise(id=1, utterance_ids=[1], quote="q", claim_en="c", type=kind, value=value, commitment="firm")


def fields(**values: float) -> list[Field]:
    return [Field(name=name, value=value, confidence=0.99) for name, value in values.items()]


def test_loan_cost_matches_a_known_answer():
    # 100000 at 12% a year over 12 months costs 8884.88 a month.
    assert loan_cost(100_000, 8884.88, 12) == pytest.approx(12, abs=0.01)
    # The same instalments, when only 95000 reached you, cost far more.
    assert loan_cost(95_000, 8884.88, 12) > 21
    assert loan_cost(100_000, 100, 12) is None


def test_a_true_rate_still_shows_what_the_loan_really_costs():
    check = exact_check(promise("interest_rate", 12), fields(
        annual_interest_rate=12, net_amount_paid=95_000, monthly_instalment=8885, tenure_months=12), None)

    assert check.verdict == "written" and "really costs" in check.reason
    assert exact_check(promise("interest_rate", 9), fields(annual_interest_rate=12), None).verdict == "contradicted"


def test_loan_checks():
    assert exact_check(promise("loan_years", 3), fields(tenure_months=36), None).verdict == "written"
    assert exact_check(promise("processing_fee", 0), fields(processing_fee=4000), None).verdict == "contradicted"
    assert exact_check(promise("net_amount", 200_000), fields(net_amount_paid=190_000), None).verdict == "contradicted"
    assert exact_check(promise("prepayment", 0), fields(foreclosure_lock_in_months=6), None).verdict == "contradicted"
    # No lock-in does not mean no charge, so a model reads the clause.
    assert exact_check(promise("prepayment", 0), fields(foreclosure_lock_in_months=0), None) is None


def test_the_committed_loan_scenarios_are_what_the_generator_writes():
    for name, scenario in MADE.items():
        assert yaml.safe_load((generate_loan.OUT / f"{name}.yaml").read_text()) == scenario


def test_loan_answer_keys_only_judge_the_seller():
    for scenario in MADE.values():
        for entry in scenario["key"]:
            assert scenario["script"][entry["line"] - 1][0] == "seller" or entry["verdict"] == "not_flagged"


def test_the_two_loan_sets_share_no_wording_or_voices():
    for words in (generate_loan.SAY, generate_loan.WRITE):
        assert not set(words["dev"].values()) & set(words["test"].values())
    for voices in (generate_loan.SELLERS, generate_loan.BORROWER_VOICES):
        assert not set(voices["dev"]) & set(voices["test"])
