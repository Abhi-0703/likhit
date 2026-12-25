"""The yearly return that a policy's guaranteed amounts really work out to."""


def yearly_return(annual_premium: float, premium_years: int, term_years: int, maturity: float) -> float | None:
    """The interest rate, in percent, at which money paid in equals money received.

    Premiums are paid at the start of each year; the maturity amount arrives when the term ends.
    """
    if min(annual_premium, premium_years, term_years, maturity) <= 0 or premium_years > term_years:
        return None

    def gain(rate: float) -> float:
        """What the policy is worth today, minus what it costs today, at this interest rate."""
        cost = sum(annual_premium / (1 + rate) ** year for year in range(premium_years))
        return maturity / (1 + rate) ** term_years - cost

    low, high = -0.5, 1.0
    if gain(low) < 0 or gain(high) > 0:
        return None
    for _ in range(100):  # bisection: halve the range until it closes on the answer
        middle = (low + high) / 2
        low, high = (middle, high) if gain(middle) > 0 else (low, middle)
    return round(low * 100, 2)
