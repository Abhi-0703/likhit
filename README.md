# Likhit लिखित

**They said it. Is it in writing?**

People sign financial agreements because of what a salesperson says, but only what is written counts. Likhit listens to the sales pitch, reads the document, and shows which promises are actually in it.

The name comes from "लिखित में दो": give it to me in writing.

![A promise of 12% beside the policy's own figures, which work out to 0.38% a year](docs/screenshots/case-12-percent.jpg)

*Savitri, 62, is told "12% guaranteed". The policy's own figures guarantee about 0.38% a year. Savitri, the bank and the insurer are made up.*

**Live at [abhi-0703.github.io/likhit](https://abhi-0703.github.io/likhit/)**: try the made-up case, no login.  
**[Check your own files](https://abhi-0703.github.io/likhit/check.html)**: runs on a free server, so the first visit can take a minute to wake.

[One-page pitch](docs/likhit-pitch.pdf) · [Demo video, 3 minutes](https://abhi-0703.github.io/likhit/media/likhit-demo.mp4) · [Product video, 97 seconds](https://abhi-0703.github.io/likhit/media/likhit.mp4) · [How well it works](#result-on-20-conversations-it-had-not-seen) · [API for a bank](docs/api.md)

> **Status:** a prototype, started 25 December 2026 for the Sarvam Year-End Hackathon. The website shows one prepared case with no server. A small server, hosted on Render, also checks your own recording, what you remember, or a talk as it happens. The design is in [architecture.md](architecture.md).

## See it

The website is plain HTML, CSS and JavaScript in [web/](web). It needs no key and no build step:

```bash
python3 -m http.server --directory web 8000
```

Then open http://localhost:8000. You can hear each promise, see the clause that answers it, take a short tour, and open an evidence pack with questions to ask and a complaint draft.

| | |
|---|---|
| ![The clause about surrender, highlighted](docs/screenshots/case-withdrawal.jpg) "Take it out any time": the clauses say otherwise | ![A promised cover that the policy never mentions](docs/screenshots/case-not-found.jpg) A promised cover the policy never mentions |
| ![The same result in Hindi](docs/screenshots/case-hindi.jpg) The result in Hindi, which can also be read aloud | ![Paid in, guaranteed back and yearly return](docs/screenshots/money.jpg) The money, worked out in code |
| ![A complaint draft](docs/screenshots/complaint.jpg) A complaint draft from the contradicted promises only | ![Question cards in live mode](docs/screenshots/live.jpg) Live mode suggests a question to ask |

## Check your own

```bash
.venv/bin/pip install -e ".[server]"
.venv/bin/python -m uvicorn server.app:app --port 8000
```

Then open http://localhost:8000/check.html. This needs your Sarvam key in `.env` (see [Run it](#run-it)) and ffmpeg, and spends credits.

| Way in | What happens | How much to trust it |
|---|---|---|
| **A recording** and the document | The same engine as the example. You can then say which lines the seller spoke and check again | The strongest |
| **From memory**, typed or spoken | Your sentences are compared with the document and labelled "from memory" everywhere | Weak: your memory against their paper |
| **Listen live** | Each sentence is written down as it is said, and a promise brings up a question to ask. Show it the paper first and each card also says what the paper says, a few seconds later. Afterwards you can run the full check on the recording | A prompt to look and ask. It cannot tell voices apart, and it has not been measured |

The talk can be in **English**, or in **Hindi, Marathi or Tamil** mixed with English. Choose which, and the results can be read in that language or English, and heard aloud. The paper is read as English. See [Other languages](#other-languages) for how far they have been tried.

**The paper** can be a PDF, or photos of its pages taken with a phone (up to 10). The browser shrinks each photo and the server turns them into one PDF, so everything after that is the same. So far they have been tried on computer-made imitations, and with a real phone's camera on the demo policy only: not on other papers, or in bad light.

**Put it in writing.** Anything the paper does not clearly say can be put on one page, in the language of the talk and English, with a box to tick beside each sentence and a line to sign. Print it, or send it as a message. It accuses nobody: it asks the seller to put their own words on paper before you sign theirs.

Your files are sent to Sarvam's services to be read. Our server deletes them after an hour, when you press delete, or when it stops. Live mode and spoken memory need the browser's microphone, which browsers allow only on `localhost` or a secure (`https`) address.

### Hosting it

The [Dockerfile](Dockerfile) builds the server, and [render.yaml](render.yaml) describes it to [Render](https://render.com) (New > Blueprint). Set these on the host:

There is no sign-in, so that anyone can try it. Instead each visitor and the server as a whole have a daily limit.

| Setting | Use |
|---|---|
| `SARVAM_API_KEY` | Your key |
| `LIKHIT_VISITOR_LIMIT` | Checks and live sessions one visitor may start in 24 hours |
| `LIKHIT_DAILY_LIMIT` | The most for everybody together in 24 hours |
| `LIKHIT_VISITOR_HEADER` | The header the host writes with the visitor's address (`cf-connecting-ip` on Render) |

A free server sleeps when nobody is using it, takes about a minute to wake, and forgets all cases when it does.

## What it does today

```
recording -> who said what -> promises -> compared with the policy -> case.json
  PDF     -> clauses and key numbers  --^
```

| Step | Sarvam product |
|---|---|
| Transcribe, with the two speakers separated and every word timed | Saaras (batch) |
| Read the policy into clauses with their place on the page, and pull out key numbers | Document AI: Parse and Extract |
| Decide which lines the seller said, from the words | Sarvam 105B |
| Find the seller's claims, one line at a time | Sarvam 105B |
| Pick the clauses most likely to matter | EmbeddingGemma 2 on Token Factory |
| Decide whether a clause supports, contradicts or ignores a claim | Sarvam Prism |
| Write down a spoken memory | Dictate |
| Write down speech as it happens, in live mode | Saaras (realtime) |
| Read a result aloud | Bulbul |
| Voice the test conversation | Sarvam's latest TTS model (the code uses Bulbul unless told otherwise) |

Numbers and dates are settled by plain code, not by a model. Quotes are copied from the transcript by code, so a model cannot reword what was said. When Likhit is not sure, it says **unclear**.

## Result on the demo case

A fictional one-minute conversation in Hindi and English, and a fictional two-page policy. The expected answers are in [bench/scenarios/savitri.yaml](bench/scenarios/savitri.yaml), and the engine cannot read them.

| What the seller said | Likhit's verdict |
|---|---|
| It is just like an FD | Contradicted |
| 12% guaranteed every year | Contradicted: the guaranteed amounts work out to about 0.38% a year |
| Withdraw all of it whenever you like | Contradicted |
| One lakh a year, for five years only | Written |
| Ten lakh to your family | Written |
| Free health cover, hospital bills included | Not found: the policy never mentions it |
| No charges | Contradicted |
| Return it within 30 days | Written |
| You may get a bonus | Not flagged: it was a "may", not a promise |

**10 of 10 expected results.** Likhit was built against this case, so this shows the steps work together, not how accurate it is.

## Other languages

The same made-up conversation, translated, voiced with Bulbul and checked against the same policy and answer key ([English](bench/scenarios/savitri-en.yaml), [Marathi](bench/scenarios/savitri-mr.yaml), [Tamil](bench/scenarios/savitri-ta.yaml)).

| Language | Expected results | What differed |
|---|---|---|
| English only | 8 of 10, and 1 extra | Two sentences were heard as one line, so the death benefit (marked written) was looked for on the other one. Health cover came out unclear instead of not found |
| Marathi | 9 of 10 | Two sentences were heard as one line, so the scorer looked for the charges claim on the other one. It was marked contradicted |
| Tamil | 9 of 10, and 2 extra | "Better than an FD" was judged apart from "like an FD" (not found), and the FD claim was repeated onto a later sentence |

This is **one conversation in each, in computer voices**, so it shows that the steps work, not how accurate they are. In one live run each of Marathi and Tamil, one true statement got no card. In one of English, a pause cut a sentence in two and the death benefit came out unclear, and a remark about the matured deposit got a card of its own. The Marathi and Tamil wording has not yet been checked by a native speaker.

## Result on 20 conversations it had not seen

`bench/generate.py` makes sales talks, policies and answer keys together, voiced with Bulbul. Eight are for improving the engine. Twenty were held back and run once, on 26 December, with no change to the engine afterwards.

| Measure | Held-back result |
|---|---|
| Promises found | 108 of 119 (91%) |
| Right verdict | 92 of 119 (77%) |
| Contradictions caught | 48 of 66 (73%) |
| "Contradicted" verdicts that were right | 48 of 53 (91%) |
| Traps left alone (the buyer says it, the seller hedges or takes it back) | 22 of 23 |
| Buyer lines taken as the seller's | 6 of 92 |

That run describes the engine as it was on 26 December.

### Change of 27 December: corrections

A seller who said a figure, then "sorry" and the right one, could still be accused of the first. Code now cancels it. We wrote 8 new conversations full of corrections and awkward comparisons before making the change, and ran them once on both versions, as typed text (no audio):

| Measure | Before | After |
|---|---|---|
| Right verdict | 15 of 27 | 18 of 27 |
| Wrong "contradicted" | 4 | 3 |
| Take-back traps left alone | 1 of 3 | 3 of 3 |

These are deliberately hard, and typed text skips the listening step, so they are not comparable with the table above.

Where it fails (26 December run):

- **The seller's lines taken as the buyer's.** This caused 9 of the 11 missed promises.
- **"Think of it as your FD."** All 10 times this came out unclear instead of contradicted.
- **Taking a claim back** in the same breath can still be flagged. A correction in a new sentence that says "sorry" or "wrong" now cancels it.
- **Different answers on different runs.** The language model is not fully repeatable.

The twenty talks share sentence templates, so one weakness repeats many times. The scripts were written by the author of the engine, the voices are generated and nobody talks over anybody. Treat the numbers as an upper bound for this stage, not as accuracy on real sales calls. Full results: [results/eval/insurance-test.json](results/eval/insurance-test.json). The eight practice cases scored 46 of 46, which mostly shows they were tuned on.

## Loans

`packs/loan.yaml` checks a bank's personal loan against its Key Facts Statement: interest rate, instalment, fee, the money that actually reaches you, closing early and insurance sold with it. Code also works out what the loan really costs a year once the fee and insurance are taken out. On 8 held-back conversations: 42 of 46 promises found, 40 of 46 right, 23 of 28 "contradicted" verdicts right. The website's demo case is still insurance only.

## Noise, and why Prism judges

Six held-back insurance talks, with a steady rumble added:

| | No added noise | 10 dB | 5 dB |
|---|---|---|---|
| Right verdict | 25 of 33 | 25 of 33 | 27 of 33 |
| Wrong accusations | 1 | 2 | 2 |
| Findings nobody asked for | 3 | 10 | 6 |

This is a small set and a simple kind of noise. It does not show how a real branch sounds.

The same 20 insurance talks, changing only who judges the promises that code cannot settle:

| Judge | Right verdict | False promises caught | Wrong accusations |
|---|---|---|---|
| Sarvam Prism | 92 of 119 | 48 of 66 | 5 |
| Sarvam 105B alone | 103 of 119 | 58 of 66 | 14 |
| Keyword matching | 73 of 119 | 35 of 66 | 4 |

The language model alone is right more often but accuses wrongly almost three times as often. A wrong accusation is the worst thing Likhit can do, so Prism judges.

To run it all yourself (needs ffmpeg, and costs credits the first time):

```bash
.venv/bin/python -m bench.evaluate test
.venv/bin/python -m bench.evaluate test --kind loan
.venv/bin/python -m bench.evaluate test --limit 6 --snr 10
.venv/bin/python -m bench.evaluate test --limit 6 --snr 5
.venv/bin/python -m bench.compare
.venv/bin/python -m bench.publish
```

## What we learned about Sarvam's APIs

Observed while building, on small made-up tests. None of this is a benchmark.

| Product | What happened | What we did |
|---|---|---|
| Saaras batch | Word timestamps, keyterms and speaker separation worked in one job. But it mixed the two voices up in 3 of 5 trial recordings, although the voices differ clearly in pitch | Decide who is selling from the words, with Sarvam 105B, and let the person correct it |
| Saaras realtime | On our audio the finished text arrived in blocks of about 13 seconds | `silence_duration_ms="300"` (a string in the Python SDK) gave it sentence by sentence |
| Sarvam 105B | With a strict JSON schema it once wrote four of five required fields, then newlines until it ran out of room | JSON mode, and check the shape in code |
| Sarvam 105B | Instructions alone often returned no claims from Hindi-English lines | Four worked examples: 3 to 5 of 10 claims found became 10 of 10 on that case |
| Sarvam 105B | While copying a quote it once turned ₹10,00,000 into ₹10,0000 | Code copies quotes; the model only points at lines |
| Sarvam Prism | As the judge it was right less often than Sarvam 105B alone (92 against 103 of 119) but accused wrongly far less (5 against 14) | Prism judges, because a wrong accusation is the worst mistake |
| Sarvam Prism | It rarely said "silent" with very high confidence, even when no clause was relevant | "Not found" needs every nearest clause to be more likely silent than not, in a fully read document |
| Document AI Extract | A number written in words ("two full years") came back correct, with confidence 0 | Low confidence sends the promise to the model judge |
| Dictate | Spoken "बारह percent" was written as "12%" | Used for "from memory", where digits are what the checks need |

## Run it

You need Python 3.12 and a [Sarvam API key](https://indus.sarvam.ai/key-management).

```bash
python3.12 -m venv .venv
.venv/bin/pip install -e ".[dev]"
cp .env.example .env          # then add your key
.venv/bin/python -m engine.pipeline bench/cases/savitri --out results/savitri/case.json
.venv/bin/python -m bench.score savitri
```

For another language, voice it and say which it is:

```bash
.venv/bin/python -m bench.make_case savitri-ta
.venv/bin/python -m engine.pipeline bench/cases/savitri-ta --language ta --out results/savitri-ta/case.json
.venv/bin/python -m bench.score savitri-ta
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

## Rebuild the pitch and the video

```bash
.venv/bin/python -m bench.pitch
.venv/bin/python -m bench.video
```

The live demo is the `web/` folder, served by GitHub Pages from the `gh-pages` branch. After changing the website, publish it again:

```bash
git subtree push --prefix web origin gh-pages
```

The video needs `ffmpeg` and a Sarvam key, for the voice-over. It uses macOS's Helvetica font.

## Limits

Likhit is not legal or financial advice. It handles conversations in English, or in Hindi, Marathi or Tamil mixed with English, between two people, about life insurance or a personal loan. All people, companies and documents in this repo are fictional.

## License

[MIT](LICENSE). The photograph in `web/img/scene.jpg` is by Justin Snyder on [Unsplash](https://unsplash.com/license), under the Unsplash licence, not MIT.
