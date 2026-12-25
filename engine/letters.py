"""The words Likhit writes: headlines, questions to ask and a complaint draft.

All of it comes from fixed templates. No model writes here, so nothing can be invented.
"""

from engine.checks import rupees
from engine.models import Promise, Verdict

# Legal references are fixed text, read from RBI's own page on 26 December 2026.
RBI_RULES = {
    "name": "Reserve Bank of India (Commercial Banks - Responsible Business Conduct) "
            "Second Amendment Directions, 2026 (RBI/2026-27/115)",
    "paragraphs": "4(20A), 85N(9), 85N(10) and 85Z",
    "starts": "1 January 2027",
    "url": "https://www.rbi.org.in/Scripts/NotificationUser.aspx?Id=13485&Mode=0",
}


def money(amount: float) -> str:
    return rupees(amount).replace("Rs. ", "₹")


def plain_number(value: float) -> str:
    return str(int(value)) if value == int(value) else str(value)


def _fill(template: str, promise: Promise, rate: float | None) -> str | None:
    """Put the case's numbers into a template, or return None if a number it needs is missing."""
    needs_value = "{value}" in template or "{money}" in template
    if (needs_value and promise.value is None) or ("{rate}" in template and rate is None):
        return None
    return template.format(
        value=plain_number(promise.value) if promise.value is not None else "",
        money=money(promise.value) if promise.value is not None else "",
        rate=plain_number(rate) if rate is not None else "",
    )


def headline(promise: Promise, verdict: Verdict, rate: float | None, wording: dict) -> str:
    """One line saying what the document does with this promise."""
    headlines = wording["headlines"]
    special = headlines.get(f"{promise.type}.{verdict}")
    return (special and _fill(special, promise, rate)) or headlines[verdict]


def question(promise: Promise, wording: dict) -> dict[str, str]:
    """The polite question to ask before signing, in Hindi and English."""
    questions = wording["questions"]
    chosen = questions.get(promise.type, questions["default"])
    filled = {language: _fill(text, promise, None) for language, text in chosen.items()}
    return filled if all(filled.values()) else questions["default"]


def complaint(problems: list[dict], buyer: str, bank: str, insurer: str, product: str) -> str:
    """A complaint draft for after signing.

    `problems` holds only contradicted promises, each with `time`, `said` and `answer`.
    Unclear promises are left out: we do not accuse anyone on a guess.
    """
    items = "\n\n".join(
        f"{number}. At {p['time']} in the recording I was told: “{p['said']}”\n   {p['answer']}"
        for number, p in enumerate(problems, start=1)
    )
    return f"""To: The Grievance Officer, {bank}
Copy to: The Grievance Officer, {insurer}
Date: [date]

Subject: Complaint about how the {product} was sold to me
Policy number: [policy number]

I am {buyer}. I was offered this policy at your bank. What I was told in the sales conversation does not match the policy document. I have a recording of the conversation and a copy of the policy.

{items}

I ask you to:
(a) check the recording and the policy, and tell me your finding in writing;
(b) if you find the policy was mis-sold, cancel the sale, refund the amount I paid and compensate any loss as your approved policy provides.

Rules I refer to: {RBI_RULES['name']}, paragraphs {RBI_RULES['paragraphs']}. They take effect on {RBI_RULES['starts']}, so they may not cover an earlier sale.

Yours faithfully,
{buyer}
[address and phone number]"""
