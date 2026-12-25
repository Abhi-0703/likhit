"""Promises that plain code can settle from the document's numbers, without a model."""

from dataclasses import dataclass

from engine.models import Field, Promise

TRUSTED = 0.8  # the least confidence at which we rely on a value read from the document


@dataclass(frozen=True)
class Check:
    verdict: str
    reason: str
    field_names: list[str]


def rupees(amount: float) -> str:
    """Indian digit grouping: 1000000 -> Rs. 10,00,000."""
    digits = str(int(round(amount)))
    head, tail = digits[:-3], digits[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return "Rs. " + ",".join(groups + [tail])


def exact_check(promise: Promise, fields: list[Field], real_return: float | None) -> Check | None:
    """Return a verdict, or None when code cannot decide and a model should."""
    value = promise.value
    if value is None:
        return None
    known = {f.name: f.value for f in fields if f.value is not None and f.confidence >= TRUSTED}

    def result(ok: bool, reason: str, *names: str) -> Check:
        return Check("written" if ok else "contradicted", reason, list(names))

    if promise.type == "guaranteed_return" and real_return is not None:
        return result(
            value <= real_return + 0.5,
            f"You were told {value:g}% a year. The guaranteed amounts in the document work out to about "
            f"{real_return:g}% a year. Bonuses are not guaranteed and are not counted.",
            "annual_premium", "premium_payment_years", "policy_term_years", "guaranteed_maturity_benefit",
        )
    if promise.type == "premium_term" and (years := known.get("premium_payment_years")) is not None:
        return result(value == years, f"The document says premiums are paid for {years:g} years.", "premium_payment_years")
    if promise.type == "premium_amount" and (amount := known.get("annual_premium")) is not None:
        return result(value == amount, f"The document says the yearly premium is {rupees(amount)}.", "annual_premium")
    if promise.type == "death_benefit" and (amount := known.get("sum_assured_on_death")) is not None:
        return result(value <= amount, f"The document says {rupees(amount)} is paid on death.", "sum_assured_on_death")
    if promise.type == "maturity_amount" and (amount := known.get("guaranteed_maturity_benefit")) is not None:
        return result(value <= amount, f"The document guarantees {rupees(amount)} at the end.", "guaranteed_maturity_benefit")
    if promise.type == "free_look" and (days := known.get("free_look_days")) is not None:
        return result(value <= days, f"The document gives {days:g} days to return the policy.", "free_look_days")
    # Only the clear case is decided here: taking money out sooner than the document allows.
    if promise.type == "withdrawal" and (years := known.get("surrender_after_years")) is not None and value < years:
        return Check("contradicted", f"Nothing can be withdrawn until {years:g} years of premiums are paid.",
                     ["surrender_after_years"])
    return None
