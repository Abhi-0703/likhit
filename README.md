# Likhit लिखित

**They said it. Is it in writing?**

People sign financial agreements because of what a salesperson says, but only what is written counts. Likhit listens to the sales pitch, reads the document, and shows which promises are actually in it.

The name comes from "लिखित में दो": give it to me in writing.

> **Status:** early build, started 25 December 2026 for the Sarvam Year-End Hackathon. So far it checks one spoken promise against one written clause. The full design is in [architecture.md](architecture.md).

## What it will do

1. Take a recording of a sales pitch, in Hindi-English or English.
2. Pull out each promise the seller made.
3. Read the policy or loan document and find the matching clause.
4. Mark each promise as written, contradicted, not found or unclear, with the exact words and the exact clause side by side.
5. Suggest what to ask before signing.

It starts with insurance and loans sold through banks.

## Run the first check

You need Python 3.12 and a [Sarvam API key](https://indus.sarvam.ai/key-management).

```bash
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env          # then add your key
.venv/bin/python -m engine.first_check
```

It voices one line with Bulbul, transcribes it with Saaras, and asks Sarvam Prism whether the clause supports or contradicts it. This makes three paid API calls.

Output from a real run on 25 December 2026:

```
Said:    Madam, ये बिलकुल FD जैसा है, जब चाहें पैसा निकाल सकती हैं।
Written: The policy acquires a surrender value only after two full years' premiums have been paid. No amount is payable on withdrawal before that date.
Result:  contradicts, probability 0.96
```

This is one hand-written example with clean, generated audio. It shows the pieces connect, not how accurate Likhit is.

Run the tests, which need no key:

```bash
.venv/bin/pytest
```

## Limits

Likhit is not legal or financial advice. All people, companies and documents in this repo are fictional.

## License

[MIT](LICENSE)
