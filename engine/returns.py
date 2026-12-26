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


def loan_cost(received: float, instalment: float, months: int) -> float | None:
    """What a loan really costs a year, in percent, counting what was taken out before you got it.

    `received` is the money that reached the borrower; one instalment is paid at the end of each month.
    This is the monthly rate times 12, the way a Key Facts Statement states its yearly rate.
    """
    if min(received, instalment, months) <= 0 or instalment * months <= received:
        return None

    def value(rate: float) -> float:
        """What all the instalments are worth today at this monthly interest rate."""
        return sum(instalment / (1 + rate) ** month for month in range(1, months + 1))

    low, high = 0.0, 1.0
    if value(high) > received:
        return None
    for _ in range(100):
        middle = (low + high) / 2
        low, high = (middle, high) if value(middle) > received else (low, middle)
    return round(low * 12 * 100, 2)
