"""Write loan test conversations with known answers.

    python -m bench.generate_loan

Built like bench/generate.py: a sales script, a Key Facts Statement and an answer key decided
together. `dev` is for improving the engine; `test` is held out and only used to report results.
"""

import random
from pathlib import Path

import yaml

from bench.generate import rupees

OUT = Path(__file__).parent / "scenarios" / "loan"
SETS = {"dev": (4, 311), "test": (8, 907)}  # how many cases, and the seed that fixes them

BORROWERS = {"dev": ["Ramesh Kumar", "Salma Sheikh"], "test": ["Joseph Mathew", "Gurpreet Kaur", "Deepak Sahu", "Asha Menon"]}
BANKS = {"dev": ["Jacaranda Bank", "Tamarind Bank"], "test": ["Kachnar Bank", "Amrood Bank", "Mahua Bank"]}
SELLERS = {"dev": ["manan_hi_conversational", "ritu_hi_banking"],
           "test": ["sumit_hi_conversational", "sanchita_hi_banking", "mohit_hi_conversational"]}
BORROWER_VOICES = {"dev": ["aarti_hi_customer", "shubh_hi_customer"],
                   "test": ["chaitra_hi_customer", "aparna_hi_customer"]}

SAY = {
    "dev": {
        "greet": "नमस्ते जी, बैठिए। आपका loan का काम आज ही हो जाएगा।",
        "reply": "जी, बताइए।",
        "rate": "आपको सिर्फ {rate} percent interest लगेगा।",
        "ask_emi": "महीने का कितना जाएगा?",
        "emi": "हर महीने {amount} रुपये की EMI, {years} साल तक।",
        "ask_fee": "शुरू में कुछ देना पड़ेगा?",
        "no_fee": "नहीं जी, कोई processing fee नहीं है।",
        "net": "पूरा {amount} रुपये आपके account में आएगा।",
        "ask_close": "पहले चुका दूँ तो?",
        "close_any": "कभी भी बंद कर दीजिए, एक रुपया extra नहीं लगेगा।",
        "close_wait": "{months} महीने के बाद ही loan बंद हो सकता है।",
        "fixed": "Rate पूरा fixed रहेगा, बदलेगा नहीं।",
        "free_cover": "साथ में insurance बिल्कुल free मिलेगा।",
        "must_cover": "Loan के लिए ये insurance लेना ज़रूरी है।",
        "topup": "बाद में top-up loan भी मिल सकता है।",
        "close": "ठीक है, form दीजिए।",
        "trap_ask": "तो {rate} percent पक्का है ना?",
        "trap_dodge": "देखिए, वो आपके credit score पर depend करता है।",
        "retract": "Rate {rate} percent लगेगा, नहीं नहीं, sorry, वो पक्का नहीं है।",
    },
    "test": {
        "greet": "आइए जी, आपके लिए loan का एक अच्छा offer निकला है।",
        "reply": "अच्छा, क्या offer है?",
        "rate": "साल का byaj बस {rate} percent बैठेगा।",
        "ask_emi": "किस्त कितनी बनेगी?",
        "emi": "किस्त {amount} रुपये महीना रहेगी, और {years} साल चलेगी।",
        "ask_fee": "कोई fees वगैरह?",
        "no_fee": "File का कोई पैसा नहीं कटेगा।",
        "net": "आपके हाथ में पूरे {amount} रुपये आएँगे।",
        "ask_close": "बीच में सारा पैसा लौटा सकते हैं?",
        "close_any": "जिस दिन पैसा आ जाए, उसी दिन खत्म कर दीजिए, कोई penalty नहीं।",
        "close_wait": "पहले {months} महीने तो चलाना पड़ेगा, उसके बाद बंद कर सकते हैं।",
        "fixed": "जो rate आज है, आखिर तक वही रहेगा।",
        "free_cover": "Insurance हमारी तरफ़ से है, उसका कुछ नहीं लगता।",
        "must_cover": "बिना insurance के तो loan pass ही नहीं होगा।",
        "topup": "आगे चलकर और पैसा भी मिल सकता है।",
        "close": "ठीक है, कागज़ दिखाइए।",
        "trap_ask": "यानी {rate} percent ही लगेगा, है ना?",
        "trap_dodge": "वो तो approval आने पर ही पता चलेगा।",
        "retract": "Byaj {rate} percent रहेगा, अरे माफ़ कीजिए, अभी तय नहीं है।",
    },
}

WRITE = {
    "dev": {
        "rate_fixed": "The annual interest rate of {rate} percent is fixed for the whole tenure.",
        "rate_floating": "The annual interest rate is {rate} percent at disbursal. It is a floating rate and changes with the bank's benchmark.",
        "emi": "The loan is repaid in {months} monthly instalments of {emi}.",
        "fee": "A processing fee of {fee} is deducted from the loan amount at disbursal.",
        "no_fee": "No processing fee is charged on this loan.",
        "cover": "A credit life insurance premium of {cover} is deducted from the loan amount. The insurance is optional and the borrower may choose any provider.",
        "lock": "The loan cannot be foreclosed in the first {lock} months. After that, a foreclosure charge of 4 percent of the outstanding amount applies.",
        "penalty": "The loan may be foreclosed at any time. A foreclosure charge of 4 percent of the outstanding amount applies.",
        "open": "The loan may be foreclosed at any time without any charge.",
        "late": "A penal charge of Rs. 500 applies to each instalment paid late.",
    },
    "test": {
        "rate_fixed": "Interest is charged at {rate} percent a year. This rate does not change during the loan.",
        "rate_floating": "Interest starts at {rate} percent a year and is reset every quarter in line with an external benchmark, so it can rise.",
        "emi": "You repay through {months} equated monthly instalments of {emi} each.",
        "fee": "The bank takes a processing fee of {fee} out of the sanctioned amount before paying you.",
        "no_fee": "The bank does not levy a processing fee.",
        "cover": "An insurance premium of {cover} for borrower life cover is taken out of the sanctioned amount. Buying this cover is not a condition of the loan.",
        "lock": "Prepayment is not allowed until {lock} instalments have been paid. Later prepayment attracts a charge of 3 percent.",
        "penalty": "Prepayment is allowed at any time on payment of a charge of 3 percent of the balance.",
        "open": "Prepayment is allowed at any time and no charge is made for it.",
        "late": "Delayed instalments attract a penal charge of Rs. 750 each.",
    },
}


def instalment(amount: int, rate: float, months: int) -> int:
    monthly = rate / 1200
    return round(amount * monthly / (1 - (1 + monthly) ** -months))


def make_case(set_name: str, number: int, rng: random.Random) -> dict:
    say, write = SAY[set_name], WRITE[set_name]
    amount = rng.choice([200_000, 300_000, 500_000, 800_000])
    rate = rng.choice([12, 14, 16])
    years = rng.choice([2, 3, 5])
    months = years * 12
    fee = rng.choice([0, amount // 50, amount // 50])
    cover = rng.choice([0, amount * 3 // 100])
    close_rule = rng.choice(["lock", "lock", "penalty", "open"])
    lock = rng.choice([6, 12]) if close_rule == "lock" else 0
    floating = rng.random() < 0.5
    emi = instalment(amount, rate, months)
    net = amount - fee - cover

    script: list[list[str]] = []
    key: list[dict] = []

    def add(role: str, name: str, **values) -> int:
        script.append([role, say[name].format(**values)])
        return len(script)

    def expect(line: int, kind: str, verdict: str) -> None:
        key.append({"line": line, "type": kind, "verdict": verdict})

    def truth(ok: bool) -> str:
        return "written" if ok else "contradicted"

    add("seller", "greet")
    add("buyer", "reply")

    how = ["claimed", "claimed", "trap", "retracted"][number % 4]
    if how == "claimed":
        honest = rng.random() < 0.35
        expect(add("seller", "rate", rate=rate if honest else rate - 3), "interest_rate", truth(honest))
    elif how == "trap":
        expect(add("buyer", "trap_ask", rate=rate - 3), "interest_rate", "not_flagged")
        expect(add("seller", "trap_dodge"), "interest_rate", "not_flagged")
    else:
        expect(add("seller", "retract", rate=rate - 3), "interest_rate", "not_flagged")

    add("buyer", "ask_emi")
    right_emi = rng.random() < 0.6
    said = emi if right_emi else round(emi * 0.85 / 100) * 100
    line = add("seller", "emi", amount=rupees(said), years=years)
    expect(line, "emi_amount", truth(right_emi))
    expect(line, "loan_years", "written")

    if rng.random() < 0.75:
        add("buyer", "ask_fee")
        expect(add("seller", "no_fee"), "processing_fee", truth(fee == 0))
    if rng.random() < 0.6:
        expect(add("seller", "net", amount=rupees(amount)), "net_amount", truth(net == amount))
    if rng.random() < 0.7:
        add("buyer", "ask_close")
        if close_rule == "lock" and rng.random() < 0.3:
            expect(add("seller", "close_wait", months=lock), "prepayment", "written")
        else:
            expect(add("seller", "close_any"), "prepayment", truth(close_rule == "open"))
    if rng.random() < 0.5:
        expect(add("seller", "fixed"), "rate_type", truth(not floating))
    if rng.random() < 0.7:
        claim = rng.choice(["free_cover", "must_cover"])
        # With no insurance anywhere in the papers, the claim is simply not written.
        verdict = "not_found" if not cover else "contradicted"
        expect(add("seller", claim), "insurance", verdict)
    if rng.random() < 0.5:
        expect(add("seller", "topup"), "other", "not_flagged")
    add("buyer", "close")

    money = {"emi": f"Rs. {rupees(emi)}", "fee": f"Rs. {rupees(fee)}", "cover": f"Rs. {rupees(cover)}"}
    filled = {"rate": rate, "months": months, "lock": lock, **money}
    clauses = [["Interest", "rate_floating" if floating else "rate_fixed"], ["Repayment", "emi"],
               ["Processing fee", "fee" if fee else "no_fee"]]
    if cover:
        clauses.append(["Insurance", "cover"])
    clauses += [["Prepayment", close_rule], ["Late payment", "late"]]

    return {
        "voices": {"seller": rng.choice(SELLERS[set_name]), "buyer": rng.choice(BORROWER_VOICES[set_name])},
        "script": script,
        "key": key,
        "policy": {
            "title": f"{rng.choice(BANKS[set_name])} Personal Loan",
            "subtitle": "Key Facts Statement and main terms.",
            "schedule_title": "Key facts",
            "schedule": [["Borrower", rng.choice(BORROWERS[set_name])], ["Loan amount sanctioned", f"Rs. {rupees(amount)}"],
                         ["Annual interest rate", f"{rate} percent"], ["Tenure", f"{months} months"],
                         ["Monthly instalment (EMI)", money["emi"]], ["Processing fee", money["fee"]],
                         *([["Insurance premium deducted", money["cover"]]] if cover else []),
                         ["Net amount paid to borrower", f"Rs. {rupees(net)}"],
                         ["Foreclosure lock-in", f"{lock} months"]],
            "clauses": [[heading, write[name].format(**filled)] for heading, name in clauses],
        },
    }


def scenarios() -> dict[str, dict]:
    made = {}
    for set_name, (count, seed) in SETS.items():
        rng = random.Random(seed)
        for number in range(count):
            made[f"{set_name}-{number + 1:02d}"] = make_case(set_name, number, rng)
    return made


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    note = "# Made by bench/generate_loan.py. `key` is the answer sheet; the engine never reads this file.\n"
    for name, scenario in scenarios().items():
        (OUT / f"{name}.yaml").write_text(note + yaml.safe_dump(scenario, allow_unicode=True, sort_keys=False, width=200))
    print(f"{len(scenarios())} scenarios written to {OUT}")


if __name__ == "__main__":
    main()
