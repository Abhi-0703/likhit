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


def question(promise: Promise, wording: dict, language: str = "hi") -> dict[str, str]:
    """The polite question to ask before signing, in English and in the language of the talk."""
    questions = wording["questions"]
    chosen = questions.get(promise.type, questions["default"])
    filled = {code: _fill(chosen[code], promise, None) for code in ("en", language)}
    if not all(filled.values()):
        filled = questions["default"]
    return {"en": filled["en"], "local": filled[language]}


# What differs between kinds of complaint. `rules` are only quoted where we have read them.
COMPLAINTS = {
    "insurance": {
        "to": "To: The Grievance Officer, {bank}\nCopy to: The Grievance Officer, {insurer}",
        "subject": "Complaint about how the {product} was sold to me",
        "number": "Policy number: [policy number]",
        "offered": "I was offered this policy at your bank",
        "paper": "policy document",
        "copy": "policy",
        "remedy": "if you find the policy was mis-sold, cancel the sale, refund the amount I paid and compensate any loss as your approved policy provides.",
        "rules": True,
    },
    "loan": {
        "to": "To: The Grievance Officer, {bank}",
        "subject": "Complaint about how the {product} was explained to me",
        "number": "Loan account number: [account number]",
        "offered": "I was offered this loan by your bank",
        "paper": "loan papers",
        "copy": "loan papers",
        "remedy": "correct the terms to what I was told, or let me close the loan without any charge and refund what was deducted.",
        "rules": False,
    },
}


def complaint(problems: list[dict], buyer: str, bank: str, insurer: str, product: str,
              kind: str = "insurance", from_memory: bool = False) -> str:
    """A complaint draft for after signing.

    `problems` holds only contradicted promises, each with `time`, `said` and `answer`.
    Unclear promises are left out: we do not accuse anyone on a guess.
    """
    words = COMPLAINTS[kind]
    if from_memory:
        told = [f"I remember being told: “{p['said']}”" for p in problems]
        evidence = (f"What I remember being told does not match the {words['paper']}. "
                    f"I did not record the conversation. I have a copy of the {words['copy']}.")
        proof = f"the {words['paper']} and your record of the sale"
    else:
        told = [f"At {p['time']} in the recording I was told: “{p['said']}”" for p in problems]
        evidence = (f"What I was told in the sales conversation does not match the {words['paper']}. "
                    f"I have a recording of the conversation and a copy of the {words['copy']}.")
        proof = f"the recording and the {words['copy']}"
    items = "\n\n".join(f"{n}. {line}\n   {p['answer']}" for n, (line, p) in enumerate(zip(told, problems), start=1))
    rules = (f"\n\nRules I refer to: {RBI_RULES['name']}, paragraphs {RBI_RULES['paragraphs']}. "
             f"They take effect on {RBI_RULES['starts']}, so they may not cover an earlier sale.") if words["rules"] else ""
    return f"""{words['to'].format(bank=bank, insurer=insurer)}
Date: [date]

Subject: {words['subject'].format(product=product)}
{words['number']}

I am {buyer}. {words['offered']}. {evidence}

{items}

I ask you to:
(a) check {proof}, and tell me your finding in writing;
(b) {words['remedy']}{rules}

Yours faithfully,
{buyer}
[address and phone number]"""
