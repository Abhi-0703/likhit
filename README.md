# Likhit लिखित

**They said it. Is it in writing?**

People sign financial agreements because of what a salesperson says, but only what is written counts. Likhit listens to the sales pitch, reads the document, and shows which promises are actually in it.

The name comes from "लिखित में दो": give it to me in writing.

> **Status:** early build, started 25 December 2026 for the Sarvam Year-End Hackathon. The engine checks one whole recorded sales pitch against its policy document, and a website shows the result for that one case. Uploading your own is not built yet. The design is in [architecture.md](architecture.md).

## See it

The website is plain HTML, CSS and JavaScript in [web/](web). It needs no key and no build step:

```bash
python3 -m http.server --directory web 8000
```

Then open http://localhost:8000. You can hear each promise, see the clause that answers it, take a short tour, and open an evidence pack with questions to ask and a complaint draft.

## What it does today

```
recording -> who said what -> promises -> compared with the policy -> case.json
  PDF     -> clauses and key numbers  --^
```

| Step | Sarvam product |
|---|---|
| Transcribe, with the two speakers separated and every word timed | Saaras (batch) |
| Read the policy into clauses with their place on the page, and pull out key numbers | Document AI: Parse and Extract |
| Find the seller's claims, one line at a time | Sarvam 105B |
| Pick the clauses most likely to matter | EmbeddingGemma 2 on Token Factory |
| Decide whether a clause supports, contradicts or ignores a claim | Sarvam Prism |
| Voice the test conversation | Sarvam's latest TTS model (the code uses Bulbul unless told otherwise) |

Numbers and dates are settled by plain code, not by a model. Quotes are copied from the transcript by code, so a model cannot reword what was said. When Likhit is not sure, it says **unclear**.

## Result on the first case

A fictional one-minute conversation in Hindi and English, and a fictional two-page policy. The expected answers are in [bench/scenarios/savitri.yaml](bench/scenarios/savitri.yaml), and the engine cannot read them.

| What the seller said | Likhit's verdict |
|---|---|
| It is just like an FD | Contradicted |
| 12% guaranteed every year | Contradicted: the guaranteed amounts work out to about 0.38% a year |
| Withdraw all of it whenever you like | Contradicted |
| One lakh a year, for five years only | Written |
| Ten lakh to your family | Written |
| Free health cover, hospital bills included | Unclear (the policy never mentions it, so "not found" was expected) |
| No charges | Contradicted |
| Return it within 30 days | Written |
| You may get a bonus | Not flagged: it was a "may", not a promise |

**9 of 10 expected results.** This is the single case Likhit was developed against, with clean generated voices. It shows the pipeline works, not how accurate it is. Testing on unseen conversations and noisy audio comes next.

## Run it

You need Python 3.12 and a [Sarvam API key](https://indus.sarvam.ai/key-management).

```bash
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env          # then add your key
.venv/bin/python -m engine.pipeline bench/cases/savitri --out results/savitri/case.json
.venv/bin/python -m bench.score savitri
```

A first run makes paid calls (a few rupees). Answers are saved in `.cache/`, so later runs are free. The output is [results/savitri/case.json](results/savitri/case.json).

Tests need no key:

```bash
.venv/bin/pytest
```

To rebuild the test recording and PDF: `.venv/bin/python -m bench.make_case savitri` (needs ffmpeg). The committed recording used Sarvam's latest TTS model; a rebuild uses two Bulbul voices, so it will sound different.

To rebuild the website's data after a new run (a test fails if you forget):

```bash
.venv/bin/python -m engine.export results/savitri/case.json --demo web/demo.yaml --out web/case-data.js
```

## Limits

Likhit is not legal or financial advice. It handles Hindi-English insurance conversations between two people. All people, companies and documents in this repo are fictional.

## License

[MIT](LICENSE). The photograph in `web/img/scene.jpg` is by Justin Snyder on [Unsplash](https://unsplash.com/license), under the Unsplash licence, not MIT.
