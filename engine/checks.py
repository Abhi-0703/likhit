"""Promises that plain code can settle from the document's numbers, without a model."""

from dataclasses import dataclass

from engine.models import Field, Promise
from engine.returns import loan_cost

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
    # Loans. A type or field that a document does not have simply never matches.
    if promise.type == "interest_rate" and (rate := known.get("annual_interest_rate")) is not None:
        reason = f"The document says the interest rate is {rate:g}% a year."
        needed = ["net_amount_paid", "monthly_instalment", "tenure_months"]
        if all(name in known for name in needed):
            cost = loan_cost(known["net_amount_paid"], known["monthly_instalment"], int(known["tenure_months"]))
            if cost is not None and cost > rate + 0.5:
                reason += f" With what is taken out first, the loan really costs about {cost:g}% a year."
        return result(value >= rate, reason, "annual_interest_rate")
    if promise.type == "emi_amount" and (emi := known.get("monthly_instalment")) is not None:
        return result(value >= emi - 1, f"The document says the monthly instalment is {rupees(emi)}.", "monthly_instalment")
    if promise.type == "loan_years" and (months := known.get("tenure_months")) is not None:
        return result(value * 12 == months, f"The document says the loan runs for {months:g} months.", "tenure_months")
    if promise.type == "processing_fee" and (fee := known.get("processing_fee")) is not None:
        return result(value == fee, f"The document says the processing fee is {rupees(fee)}.", "processing_fee")
    if promise.type == "net_amount" and (net := known.get("net_amount_paid")) is not None:
        return result(value <= net, f"The document says {rupees(net)} reaches you.", "net_amount_paid")
    if promise.type == "prepayment" and (months := known.get("foreclosure_lock_in_months")) is not None and value < months:
        return Check("contradicted", f"The loan cannot be closed early in the first {months:g} months.",
                     ["foreclosure_lock_in_months"])
    # Only the clear case is decided here: taking money out sooner than the document allows.
    if promise.type == "withdrawal" and (years := known.get("surrender_after_years")) is not None and value < years:
        return Check("contradicted", f"Nothing can be withdrawn until {years:g} years of premiums are paid.",
                     ["surrender_after_years"])
    return None
