"""The test cases must be fixed, honest about who speaks, and split cleanly."""

import yaml

from bench import generate
from bench.noise import add_noise, rms
from engine.returns import yearly_return

MADE = generate.scenarios()


def test_the_committed_scenarios_are_what_the_generator_writes():
    for name, scenario in MADE.items():
        assert yaml.safe_load((generate.OUT / f"{name}.yaml").read_text()) == scenario


def test_only_the_sellers_claims_get_a_verdict():
    for scenario in MADE.values():
        for entry in scenario["key"]:
            role = scenario["script"][entry["line"] - 1][0]
            assert role == "seller" or entry["verdict"] == "not_flagged"


def test_the_held_out_set_shares_no_wording_with_the_development_set():
    for words in (generate.SAY, generate.WRITE):
        assert not set(words["dev"].values()) & set(words["test"].values())


def test_both_sets_use_their_own_voices():
    assert not set(generate.SELLERS["dev"]) & set(generate.SELLERS["test"])
    assert not set(generate.BUYER_VOICES["dev"]) & set(generate.BUYER_VOICES["test"])


def test_money_is_grouped_the_indian_way():
    assert generate.rupees(1_000_000) == "10,00,000"
    assert generate.rupees(900) == "900"


def test_a_return_claim_in_these_cases_is_never_true():
    """Every claimed yearly return (8% or more) is far above what these policies guarantee."""
    for scenario in MADE.values():
        schedule = dict(scenario["policy"]["schedule"])
        number = lambda key: int("".join(c for c in schedule[key].replace("Rs.", "") if c.isdigit()))
        real = yearly_return(number("Annual premium"), number("Premium payment term"),
                             number("Policy term"), number("Guaranteed maturity benefit"))
        assert real is not None and real < 7


def test_noise_is_as_quiet_as_asked():
    voice = [10_000 if (i // 50) % 2 else -10_000 for i in range(32_000)]
    added = [noisy - clean for noisy, clean in zip(add_noise(voice, 20), voice)]

    assert abs(rms(added) - 1_000) < 30  # 20 decibels quieter is a tenth as loud
