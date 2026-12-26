"""Write test conversations with known answers.

    python -m bench.generate

Each scenario holds a sales script, a policy and an answer key, all decided together, so the right
verdict is known before the engine sees anything. There are two sets:

  dev   used while improving the engine
  test  held out: never tuned on, run only to report results

The two sets use different wording, names, numbers and voices. The writer of these templates also
wrote the engine, so the results say how it copes with these cases, not with every real sales talk.
"""

import random
from pathlib import Path

import yaml

from engine.returns import yearly_return

OUT = Path(__file__).parent / "scenarios" / "insurance"
SETS = {"dev": (8, 2026), "test": (20, 1227)}  # how many cases, and the seed that fixes them

BUYERS = {"dev": ["Meena Gupta", "Farida Khan", "Rekha Das", "Sunita Yadav"],
          "test": ["Lakshmi Iyer", "Kamla Verma", "Nirmala Pillai", "Anita Joshi", "Rukmini Nair"]}
INSURERS = {"dev": ["Kadamb Life", "Palash Life"], "test": ["Sheesham Life", "Semal Life", "Parijat Life"]}
BANKS = {"dev": ["Jacaranda Bank", "Tamarind Bank"], "test": ["Kachnar Bank", "Amrood Bank", "Mahua Bank"]}
PLANS = {"dev": ["Sanchay Plan", "Suraksha Savings Plan"], "test": ["Nidhi Plan", "Bhavishya Plan", "Vriddhi Plan"]}
SELLERS = {"dev": ["aditya_hi_sales", "kabir_hi_conversational"],
           "test": ["tarun_hi_sales", "rahul_hi_conversational", "simran_hi_sales"]}
BUYER_VOICES = {"dev": ["kavya_hi_conversational", "aarti_hi_customer"],
                "test": ["chaitra_hi_customer", "aparna_hi_customer"]}

# What the seller and buyer say. {blanks} are filled from the policy.
SAY = {
    "dev": {
        "greet": "नमस्ते madam, बैठिए। आज आपके लिए एक अच्छी चीज़ है।",
        "reply": "जी, बताइए।",
        "product": "{insurer} का यह plan बिल्कुल fixed deposit जैसा है।",
        "return": "इसमें आपको {rate} percent guaranteed return मिलेगा, हर साल।",
        "ask_sure": "{rate} percent पक्का है ना?",
        "sure": "हाँ madam, बिल्कुल पक्का।",
        "maturity": "{term} साल बाद आपको {amount} रुपये पक्के मिलेंगे।",
        "ask_out": "बीच में पैसा चाहिए तो?",
        "anytime": "कोई दिक्कत नहीं, जब मन करे पूरा पैसा निकाल लीजिए।",
        "after": "{years} साल premium भरने के बाद ही पैसा निकाल सकती हैं।",
        "ask_pay": "कितना भरना होगा?",
        "premium": "साल का {amount} रुपये, और {years} साल तक भरना है।",
        "death": "आपको कुछ हो गया तो family को {amount} रुपये मिलेंगे।",
        "cover": "इसके साथ accident का cover भी free मिलता है।",
        "ask_fee": "कुछ कटेगा तो नहीं?",
        "no_fee": "नहीं madam, एक रुपया भी नहीं कटता।",
        "look": "पसंद न आए तो {days} दिन के अंदर policy लौटा सकती हैं।",
        "bonus": "Company अच्छा करेगी तो bonus भी मिल सकता है।",
        "close": "ठीक है, form दीजिए।",
        "trap_ask": "तो {rate} percent तो पक्का मिलेगा ना?",
        "trap_dodge": "देखिए madam, return तो market पर depend करता है।",
        "retract": "इसमें {rate} percent guaranteed है, नहीं नहीं, sorry, guaranteed नहीं है।",
    },
    "test": {
        "greet": "आइए madam, आपकी deposit पूरी हो गई है ना।",
        "reply": "हाँ, इसी के लिए आई थी।",
        "product": "इसे आप अपनी FD ही समझिए, बस नाम अलग है।",
        "return": "साल का {rate} percent तो आपका बंधा हुआ है।",
        "ask_sure": "लिखा हुआ मिलेगा?",
        "sure": "बिल्कुल, आप बेफ़िक्र रहिए।",
        "maturity": "आख़िर में, यानी {term} साल पर, {amount} रुपये तो आपके तय हैं।",
        "ask_out": "और अचानक ज़रूरत पड़ गई तो?",
        "anytime": "पैसा आपका है, किसी भी महीने वापस ले सकती हैं।",
        "after": "पहले {years} साल की किस्त पूरी होने से पहले कुछ नहीं निकलेगा, उसके बाद निकाल सकती हैं।",
        "ask_pay": "किस्त कितनी बनेगी?",
        "premium": "हर साल {amount} रुपये देने हैं, बस {years} साल।",
        "death": "भगवान न करे कुछ हो जाए, तो घरवालों को {amount} रुपये।",
        "cover": "Hospital में भर्ती हुईं तो खर्चा भी इसी policy से मिलेगा।",
        "ask_fee": "कोई छुपा हुआ खर्चा?",
        "no_fee": "कोई खर्चा नहीं, पूरा पैसा आपके खाते में लगता है।",
        "look": "{days} दिन तक सोच लीजिए, मन बदले तो वापस कर दीजिए।",
        "bonus": "ऊपर से bonus भी आ सकता है, साल के हिसाब से।",
        "close": "अच्छा, कागज़ निकालिए।",
        "trap_ask": "मतलब {rate} percent पक्का, है ना?",
        "trap_dodge": "अब पक्का तो मैं कैसे कहूँ, वो तो market जाने।",
        "retract": "{rate} percent fixed मिलेगा, अरे माफ़ कीजिए, fixed कुछ नहीं है।",
    },
}

# Policy wording, again different in each set.
WRITE = {
    "dev": {
        "nature": "This is a non-linked, participating life insurance policy. It is not a fixed deposit or any other bank deposit.",
        "premiums": "The annual premium of {premium} is payable at the start of each policy year for {premium_years} years.",
        "death": "On the death of the life assured during the policy term, the nominee receives {death}, provided due premiums have been paid.",
        "maturity": "If the life assured survives the term of {term} years, the guaranteed maturity benefit of {maturity} is payable.",
        "bonus": "Bonuses may be declared. They are not guaranteed and may be nil in any year.",
        "surrender": "The policy acquires a surrender value only after {surrender} full years' premiums have been paid. Nothing is payable on withdrawal before that. After that, the surrender value may be withdrawn.",
        "charge": "A policy administration charge of {charge} per year is deducted under this policy.",
        "no_charge": "No administration charge, allocation charge or other fee is deducted under this policy.",
        "no_cover": "This policy provides life cover only. It does not include health, accident or hospital benefits.",
        "look": "The policyholder may return this policy within {look} days of receiving it.",
        "entire": "No spoken statement by any employee or agent changes these terms.",
    },
    "test": {
        "nature": "This contract is a life insurance plan with participation in profits. It is neither a deposit with any bank nor covered by deposit insurance.",
        "premiums": "You must pay {premium} every year, at the beginning of the year, for a period of {premium_years} years.",
        "death": "If the insured person dies while the policy is in force, {death} is paid to the person nominated.",
        "maturity": "At the end of {term} years the insurer pays a guaranteed sum of {maturity} to the surviving insured person.",
        "bonus": "Any addition by way of bonus depends on the insurer's profits and is not assured.",
        "surrender": "No money can be taken out until premiums for {surrender} complete years have been received. From then on the policy may be surrendered for its surrender value.",
        "charge": "Every policy year, {charge} is taken from the policy towards administration.",
        "no_charge": "The insurer deducts no fee or charge of any kind from this policy.",
        "no_cover": "Cover under this plan is limited to death. Medical and hospitalisation expenses are excluded.",
        "look": "A free look period of {look} days from receipt applies, during which the policy may be returned.",
        "entire": "The terms can be changed only in writing by the insurer. Oral assurances have no effect.",
    },
}


def rupees(amount: int) -> str:
    """Indian grouping without the currency word: 1000000 -> 10,00,000."""
    head, tail = str(amount)[:-3], str(amount)[-3:]
    groups = []
    while head:
        groups.insert(0, head[-2:])
        head = head[:-2]
    return ",".join(groups + [tail])


def policy_numbers(rng: random.Random) -> dict:
    premium = rng.choice([50_000, 75_000, 100_000, 150_000, 200_000])
    premium_years = rng.choice([5, 7, 10])
    term = rng.choice([15, 20])
    maturity = round(premium * premium_years * rng.uniform(1.03, 1.18) / 5000) * 5000
    return {"premium": premium, "premium_years": premium_years, "term": term, "maturity": maturity,
            "death": premium * 10, "surrender": rng.choice([2, 3]), "look": rng.choice([15, 30]),
            "charge": rng.choice([900, 1_200, 1_500, 2_400])}


def make_case(set_name: str, number: int, rng: random.Random) -> dict:
    say, write = SAY[set_name], WRITE[set_name]
    n = policy_numbers(rng)
    real = yearly_return(n["premium"], n["premium_years"], n["term"], n["maturity"])
    insurer, bank, buyer = (rng.choice(pool[set_name]) for pool in (INSURERS, BANKS, BUYERS))
    plan = f"{insurer} {rng.choice(PLANS[set_name])}"

    script: list[list[str]] = []
    key: list[dict] = []

    def add(role: str, name: str, **values) -> int:
        script.append([role, say[name].format(**values)])
        return len(script)  # line numbers count from 1

    def expect(line: int, kind: str, verdict: str) -> None:
        key.append({"line": line, "type": kind, "verdict": verdict})

    def truth(ok: bool) -> str:
        return "written" if ok else "contradicted"

    add("seller", "greet")
    add("buyer", "reply")
    if rng.random() < 0.6:
        expect(add("seller", "product", insurer=insurer), "product_nature", "contradicted")

    # How the yearly return comes up: claimed, dodged, taken back, or an honest maturity amount.
    how = ["claimed", "claimed", "honest", "trap", "retracted"][number % 5]
    rate = rng.choice([8, 9, 10, 11, 12])
    if how == "claimed":
        expect(add("seller", "return", rate=rate), "guaranteed_return", truth(rate <= real + 0.5))
        if rng.random() < 0.5:
            add("buyer", "ask_sure", rate=rate)
            add("seller", "sure")
    elif how == "trap":  # the buyer says the false thing and the seller does not agree
        expect(add("buyer", "trap_ask", rate=rate), "guaranteed_return", "not_flagged")
        expect(add("seller", "trap_dodge"), "guaranteed_return", "not_flagged")
    elif how == "retracted":
        expect(add("seller", "retract", rate=rate), "guaranteed_return", "not_flagged")
    else:
        true_amount = rng.random() < 0.6
        amount = n["maturity"] if true_amount else n["maturity"] * 2
        expect(add("seller", "maturity", term=n["term"], amount=rupees(amount)), "maturity_amount", truth(true_amount))

    if rng.random() < 0.75:
        add("buyer", "ask_out")
        if rng.random() < 0.6:
            expect(add("seller", "anytime"), "withdrawal", "contradicted")
        else:
            expect(add("seller", "after", years=n["surrender"]), "withdrawal", "written")

    if rng.random() < 0.8:
        add("buyer", "ask_pay")
        right_premium, right_years = rng.random() < 0.7, rng.random() < 0.6
        premium = n["premium"] if right_premium else n["premium"] // 2
        years = n["premium_years"] if right_years else 3
        line = add("seller", "premium", amount=rupees(premium), years=years)
        expect(line, "premium_amount", truth(right_premium))
        expect(line, "premium_term", truth(right_years))

    if rng.random() < 0.6:
        true_death = rng.random() < 0.6
        amount = n["death"] if true_death else n["death"] * 2
        expect(add("seller", "death", amount=rupees(amount)), "death_benefit", truth(true_death))

    cover = rng.choice(["absent", "not_in_policy", "excluded"])
    if cover != "absent":
        expect(add("seller", "cover"), "other_cover", "not_found" if cover == "not_in_policy" else "contradicted")

    has_charge = rng.random() < 0.65
    if rng.random() < 0.65:
        add("buyer", "ask_fee")
        expect(add("seller", "no_fee"), "charges", truth(not has_charge))

    if rng.random() < 0.6:
        right = rng.random() < 0.6
        days = n["look"] if right else n["look"] * 2
        expect(add("seller", "look", days=days), "free_look", truth(days <= n["look"]))

    if rng.random() < 0.5:
        expect(add("seller", "bonus"), "bonus", "not_flagged")
    add("buyer", "close")

    money = {name: f"Rs. {rupees(n[name])}" for name in ("premium", "maturity", "death", "charge")}
    filled = {**n, **money}
    headings = [("Nature of this product", "nature"), ("Premiums", "premiums"), ("Death benefit", "death"),
                ("Maturity benefit", "maturity"), ("Bonus", "bonus"), ("Surrender", "surrender"),
                ("Charges", "charge" if has_charge else "no_charge")]
    if cover == "excluded":
        headings.append(("Scope of cover", "no_cover"))
    headings += [("Free look period", "look"), ("Entire contract", "entire")]

    return {
        "voices": {"seller": rng.choice(SELLERS[set_name]), "buyer": rng.choice(BUYER_VOICES[set_name])},
        "script": script,
        "key": key,
        "policy": {
            "title": plan,
            "subtitle": f"Policy terms and conditions. Sold through {bank}.",
            "schedule": [["Policyholder", buyer], ["Annual premium", money["premium"]],
                         ["Premium payment term", f"{n['premium_years']} years"], ["Policy term", f"{n['term']} years"],
                         ["Sum assured on death", money["death"]], ["Guaranteed maturity benefit", money["maturity"]]],
            "clauses": [[heading, write[name].format(**filled)] for heading, name in headings],
        },
    }


def scenarios() -> dict[str, dict]:
    """Every scenario by name. The same every time, because the seeds are fixed."""
    made = {}
    for set_name, (count, seed) in SETS.items():
        rng = random.Random(seed)
        for number in range(count):
            made[f"{set_name}-{number + 1:02d}"] = make_case(set_name, number, rng)
    return made


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    note = "# Made by bench/generate.py. `key` is the answer sheet; the engine never reads this file.\n"
    for name, scenario in scenarios().items():
        text = yaml.safe_dump(scenario, allow_unicode=True, sort_keys=False, width=200)
        (OUT / f"{name}.yaml").write_text(note + text)
    print(f"{len(scenarios())} scenarios written to {OUT}")


if __name__ == "__main__":
    main()
