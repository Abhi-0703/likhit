# Likhit: architecture

This is the planned design, written on 25 December 2026 before any code. API details come from Sarvam's docs on that date and have not been tested yet. Where the docs and the real API disagree, trust the API and update this file.

## 1. Principles

1. **One case file.** The engine produces one JSON file per case. The website only displays it. Demo, upload and live mode all end in the same format.
2. **Exact checks first.** Numbers, dates and returns are decided in code. Models handle language only.
3. **No quote, no flag.** Code verifies every quote and clause before a finding is kept.
4. **Unsure is a result.** Low confidence becomes `unclear`, never a guess.
5. **The demo needs no server.** It is static files. If every API is down, it still works.
6. **Agreement types are data.** Insurance and loans are packs: settings, not separate code paths.

Built so far: `packs/insurance.yaml` and `packs/loan.yaml`; `bench/generate.py`, `generate_loan.py`, `make_case.py`, `evaluate.py`, `noise.py`, `compare.py`, `publish.py`; results in `results/eval`, shown by `web/results.html`.

## 2. Overview

```mermaid
flowchart LR
    subgraph Input
        R["Recording"]
        M["From memory"]
        L["Live microphone"]
        D["Document<br/>PDF or photos"]
    end
    R --> STT["Saaras batch<br/>speakers separated"]
    L --> RT["Saaras realtime<br/>provisional cards"]
    L -->|"full audio when the meeting ends"| STT
    M --> DIC["Dictate"]
    STT --> ROLE["Decide who said each line"]
    ROLE --> EX["Extract promises<br/>Sarvam 105B"]
    DIC --> EX
    D --> PARSE["Document AI Parse<br/>clauses"]
    D --> FIELDS["Document AI Extract<br/>key values"]
    EX --> CMP{"Compare"}
    PARSE --> IDX["Find likely clauses<br/>embeddings and keywords"]
    IDX --> CMP
    FIELDS --> CMP
    CMP -->|"numbers and dates"| RULE["Exact checks in code"]
    CMP -->|"meaning"| PRISM["Sarvam Prism"]
    RULE --> VERIFY["Verify quote and clause"]
    PRISM --> VERIFY
    VERIFY --> CASE[("case.json")]
    CASE --> WEB["Website"]
```

## 3. Stack

| Part | Choice | Why |
|---|---|---|
| Engine | Python 3.12, Pydantic, official `sarvamai` SDK | Best SDK support; typed data |
| API server | FastAPI, only for uploads and live mode | Keeps the key off the browser |
| Website | Plain HTML, CSS and JavaScript, no build step (changed from Next.js on 26 December) | Instant and free to host; nothing to install; every line can be read |
| Storage | Files on disk, no database | Nothing here needs one |
| Audio tools | ffmpeg | Conversion and noise mixing |
| Tests | pytest; Playwright for the demo path | Protects the parts judges see |
| Hosting | A static host for the website; the server runs on the developer's machine for now | The demo does not depend on the server |

Python 3.12 is installed on the development machine as `python3.12`. The default `python3` there is 3.15, so create the environment with 3.12 explicitly.

## 4. Repository layout

```
engine/
  models.py          data types, the contract for everything else
  sarvam/            one small client per product: stt, docai, llm, speech, embed
  cache.py           saves API responses by a hash of the request
  transcript.py      turns the speech result into numbered lines
  roles.py           decides which lines were the seller's
  promises.py        find promises in the transcript
  document.py        clauses and key values
  retrieve.py        find likely clauses for a promise
  checks.py          exact checks: returns, lock-in, premium term, bundling
  returns.py         the yearly-return sum
  judge.py           Prism questions and thresholds
  verify.py          quote and clause verification
  languages.py       the languages a talk can be in
  paper.py           reads a document once, then judges promises against it
  pipeline.py        runs everything, writes case.json
  first_check.py     the small first script from Stage 1
  letters.py         headlines, question to ask, complaint draft, from fixed templates
  export.py          turns case.json into the file the website reads
packs/
  insurance.yaml     promise types, fields, checks, wording
  loan.yaml
server/
  app.py             the web addresses, and the limits on them
  limits.py          daily limits per visitor and in total, for a public server
  files.py           checks and tidies uploads
  jobs.py            runs one check at a time, deletes old ones
  memory.py          the "from memory" way in
  live.py            relays live speech, suggests questions and checks them against the paper
web/                 index.html (landing page and case), case-data.js (generated), evidence.html,
                     results.html, and check.html, case.html, live.html for your own cases, slip.html to sign, languages.js (words in each language)
bench/
  scenarios/         scripts and answer keys
  generate*.py       make fictional talks and documents
  make_case.py       voice a script into a recording, and make its document
  evaluate.py score.py noise.py compare.py
                     run the engine on the talks and count what it got right
  publish.py         turns result files into the numbers the website shows
  voice_site.py      makes the Hindi read-aloud for the demo
  pitch.py video.py  make the one-page pitch and the demo video
Dockerfile           how a host builds the server; render.yaml describes it to Render
examples/            bank_check.py: how a bank would call the API
docs/                api.md, screenshots, the pitch PDF and the demo video
results/             scored results used by the website
tests/
```

`bench/` may import from `engine/`. `engine/` must never import from `bench/`. A test enforces this, so the engine cannot see answer keys.

## 5. Data model

```python
Utterance   id, speaker_id, role, start, end, text
            role: seller | buyer | other | unknown

Promise     id, utterance_ids, quote, type, value, unit,
            commitment, source
            commitment: firm | hedged | question | retracted
            source: recording | memory | live

Clause      id, page, heading, text, box
Field       name, value, confidence, page, box

Finding     promise_id, verdict, method, clause_ids, field_names,
            probability, reason_key, money, rule_refs
            verdict: written | contradicted | not_found | unclear
            method: exact | model

Case        id, pack, created_at, files (name, sha256), utterances,
            promises, clauses, fields, findings, next_steps, engine_version
```

Times are in seconds. Money is in whole rupees, stored as integers. Boxes are normalised from 0 to 1, as Document AI returns them. All text keeps its original script; translations are stored beside it, never in place of it.

## 6. Pipeline

### 6.1 Transcribe
- Saaras batch job: `model="saaras:v4"`, `mode="codemix"`, `with_diarization=True`, `num_speakers=2`, or the real number when known.
- `keyterms` come from the pack, such as product terms, "guaranteed", "lock-in" and "surrender".
- Output used: `diarized_transcript.entries` with `speaker_id`, start and end times.
- Batch is the only Saaras API with speaker separation. It takes up to 2 hours per file. Poll no faster than every 5 seconds.
- **To test:** whether speaker separation, keyterms and word timestamps work together in one job.

### 6.2 Who said each line
The language model reads the whole conversation and picks the seller's lines (`engine/roles.py`). Saaras also separates speakers by voice, but it mixed them up in three of the first five test recordings. `--seller` still overrides with a voice. Planned: the user confirms by listening. Buyer lines blamed on the seller are counted separately in testing.

### 6.3 Find promises
- `sarvam-105b`, one call per line of the transcript, with the whole conversation as context and a few worked examples. Output per claim: type, plain-English restatement, value, commitment, and whether it only confirms an earlier claim.
- JSON mode, checked in code with retries. The worked examples are what matter: on the first case, claims found went from 5 of 10 (strict schema) or 3 of 10 (JSON mode) to 10 of 10 with either format once examples were added.
- The quote is the transcript line itself, copied by code. A number the model reports is used only if it appears in that line.
- Claims are listed only for the seller's lines. A claim whose number belongs to another line is dropped. Claims of the same kind in neighbouring sentences become one promise, and each phrasing is judged on its own.
- Only the seller's `firm` promises can be contradicted. Questions, hedges ("may give up to") and corrected statements are kept but not flagged.
- A line that says "sorry" or "wrong" (`takes_back` in `engine/verify.py`) is given to the seller if the previous line was theirs, and cancels what that line claimed about the same thing. Plain code, so it behaves the same every time.
- If the buyer asks "12% guaranteed?" and the seller says "yes", the promise is the seller's, and it links to both lines.

**Promise types**

| Type | Example | How it is checked |
|---|---|---|
| `guaranteed_return` | "12% guaranteed" | Exact |
| `maturity_amount` | "You get 25 lakh" | Exact |
| `withdrawal` | "Take it out anytime" | Exact, against lock-in and surrender terms |
| `premium_term` | "Pay for only 3 years" | Exact |
| `charges` | "No charges at all" | Exact if listed, otherwise model |
| `product_nature` | "It's just like an FD" | Model |
| `death_benefit` | "Your family gets 10 lakh" | Exact |
| `other_cover` | "Health cover is free" | Model |
| `bundling` | "The loan needs this policy" | Conduct check, RBI 85V; no clause required, but the quote is |

### 6.4 Read the document
- A PDF is used as it is. Photos (JPG or PNG, one a page) are turned the right way up, shrunk to 1800 pixels and drawn into one PDF, which also drops notes a phone hides in them, such as where they were taken.
- **Parse** for clauses: JSON output with layout boxes, 20 pages per request. Split longer PDFs and join them in page order.
- **Extract** for key values, with a schema from the pack. Each value has a confidence and a place on the page. A missing value comes back as `null` with confidence 0.
- If any page fails, the document is incomplete, and `not_found` is not allowed.

### 6.5 Compare

```
for each firm promise by the seller:
    if an exact check exists and its fields are confident enough:
        verdict = result of the check
    else:
        clauses = top 5 by embeddings
        ask Prism: supports | contradicts | silent, for each clause
        contradicts, above the threshold  -> contradicted
        supports, above the threshold     -> written
        all more likely silent than not, and document complete -> not_found
        otherwise                         -> unclear
```

- Starting threshold: 0.9 on the option's **probability**, not Prism's rescaled `confidence` value. Tune on the development set only.
- If one clause supports and another contradicts, the verdict is `unclear`, and both are shown.
- Sarvam reports that about 38% of Prism's Indian-language answers reach 0.9, against about 68% in English. We will test the original text against an English translation and use the better one.
- Embeddings use `embeddinggemma-2` through `/v2/embeddings`, with the task prefixes from the docs.

### 6.6 Calculate the real return
- Inputs: premium, number of premiums, dates, and guaranteed payouts from the document.
- Method: the yearly rate at which all payments in and out balance to zero (IRR), solved by bisection. Premiums are paid at the start of each year unless the document says otherwise.
- Guaranteed and non-guaranteed amounts are never mixed. Show both, labelled.
- The assumptions appear beside the number. If an input is missing, show no number.
- "12% guaranteed" can be misheard or can mean 12% of the premium. If the basis is not clear, say so.

### 6.7 Verify
Before a finding is saved, code checks that:
1. The quote matches the transcript, after normalising spaces and punctuation.
2. The utterance belongs to the seller.
3. The clause exists on the stated page and contains the cited text.
4. The verdict is allowed for that promise type.

A failed check removes the finding and records why.

### 6.8 Next steps
- **Before signing:** one short, polite question per problem.
- **After signing:** a complaint draft using only verified findings, neutral wording, and rule references from a fixed table in code. The model never writes legal references.

### 6.9 Languages
- A talk is in English, or in Hindi, Marathi or Tamil mixed with English (`engine/languages.py`). The person chooses; it is not detected.
- The choice sets the transcription language, the name of the language in the two prompts, the wording and the reading voice.
- English alone is transcribed in Saaras's `transcribe` mode, the others in `codemix`: on long English recordings `codemix` wrote numbers as words, and the number checks read digits. English number words before a unit ("twelve percent") are read too, for typed memories.
- Claims are written in English, so finding clauses, exact checks and judging are the same for all four.
- Every headline, topic and question has its wording in each language in the pack (English is the pack's own wording), and a test fails if one or a number's blank is missing.
- Words that mark a correction, and the words for lakh and crore, are listed for all four in `engine/verify.py`.
- The paper is read as English.

## 7. Live mode

```
paper (optional) -> our server -> Parse + Extract, once
browser microphone -> 16 kHz mono PCM -> our server -> Saaras realtime
                   <- words, question cards <-       <- finished sentences
                   <- what the paper says   <- claims (105B) -> exact checks, or Prism
```

- The browser never receives the Sarvam key; our server relays the audio.
- A pause of 300 ms ends a block of speech. Each sentence in it that is not a question gets one Sarvam Prism choice: which kind of promise is this, or none. A card needs 60% probability.
- The card is shown at once. If a paper was given, the sentence then goes through the same claim finding and judging as an upload, with the last 8 sentences to understand it by. Several checks can run at once, and at most 25 in a session.
- Live transcription does not separate speakers, so a result never says who said it. The page words it as: if the seller said this.
- The model sometimes lists an earlier claim again. A claim whose topic already has its own card is dropped unless it is what this sentence is about.
- A sentence that apologises or says something was wrong marks the card before it as taken back.
- What is heard and worked out is saved in the paper's folder and deleted with it. The server keeps no audio. The browser keeps it, and afterwards can send it through the normal check.
- One live session at a time, ten minutes at most.
- Live mode has not been measured the way uploads have.

## 8. Server API

| Method and path | Purpose |
|---|---|
| `POST /v1/cases` | Upload a recording and a document, returns a case ID |
| `POST /v1/memory` | Upload a document with typed or spoken memory |
| `GET /v1/cases/{id}` | The step it is on, then the finished case |
| `POST /v1/cases/{id}/roles` | Correct which lines the seller said, and check again |
| `GET /v1/cases/{id}/audio`, `/pages/{n}.png`, `/speak/{n}` | The recording, the document's pages, a result read aloud |
| `DELETE /v1/cases/{id}` | Delete everything about the case |
| `POST /v1/papers`, `GET /v1/papers/{id}` | Read a paper before a live talk |
| `WS /v1/live` | Live mode, checked against a paper if one is named |
| `GET /health` | Is it running, and how many checks has this visitor left? |

The server replies to an upload at once and works through jobs one at a time, so the page asks every two seconds how far it has got.

Limits: recordings of 10 minutes and 25 MB, documents of 10 pages (a PDF of 5 MB, or photos of 8 MB each and 20 MB together), 20 new cases an hour, 3 waiting, 3 re-checks a case. Requests from other websites are refused. On a public server there is no sign-in; instead each visitor (by network address) and everybody together have a daily limit on checks and live sessions (`server/limits.py`). The counts are kept in memory, so they restart when the server does. The format of a recording is read from its first bytes and ffmpeg is told which reader to use, so an upload cannot make it open other files or addresses. Errors use plain language and one shape: `{"error": {"code", "message"}}`.

## 9. Website

- The demo loads `case-data.js` (made from `case.json` by `engine/export.py`), compressed audio and page images from static files. A test fails if it is out of date.
- Verdict states use an icon, a word and a colour together.
- The headline and main content are in the HTML and visible before any script runs.
- The results page is built from `results/*.json`, so numbers cannot be typed by hand.
- Visual direction is decided before any screen is coded.

## 10. Evaluation

**Test set, about 40 pitches**
- About 28 insurance and 12 loan. A held-out set of about 24 is never used for tuning.
- Scripts and answer keys are written first. Audio comes from Sarvam text to speech, with two voices mixed as one room recording.
- Documents are generated by us for fictional companies, and look like real benefit illustrations.
- Honest pitches are included, plus hard cases: the buyer says the false thing, the seller corrects themselves, the seller hedges, a true promise in unusual words.
- `hard` (6 cases) triggers known mistakes and is used for fixing; `fresh` (8 cases) was written before the fix and run once after it. Both run without audio: `python -m bench.evaluate hard --typed`.

**Conditions:** clean, then room noise at 20, 10 and 5 dB, with the two speakers at different distances.

**What we measure**

| Question | Measure |
|---|---|
| Did we find the promises? | Precision and recall |
| Were the verdicts right? | Accuracy per verdict, on held-out pitches |
| Did we accuse wrongly? | False `contradicted` count. The most important number |
| Did we blame the wrong person? | Share of buyer lines treated as the seller's |
| Is Prism's confidence honest? | Stated probability against actual accuracy |
| What did each part add? | Prism, a plain LLM judge and keywords, on the same transcripts |

**Trick test:** about 20 lines, half promises without obvious words, half harmless lines that contain them.

Small counts are reported as counts ("22 of 24"), not only percentages. Every mistake is listed with a one-sentence reason.

## 11. Cost estimate

At Sarvam's listed pay-as-you-go prices, before tax:

| Item | Basis | Estimate |
|---|---|---|
| Voicing 40 pitches | About 60 minutes, 50,000 characters at ₹2 per 1,000 | ₹100 |
| Transcribing | 60 minutes × 4 conditions at ₹0.59 a minute | ₹142 |
| Documents | About 100 pages, Parse and Extract at ₹1.50 a page | ₹150 |
| Language models | Low volume | Under ₹50 |

One full run is about ₹450.

**Budget: 1,000 hackathon credits**, assumed to equal ₹1,000 (Sarvam prices credits in rupees; confirm on the dashboard).

| Use | Limit |
|---|---|
| API tests and building the first case | ₹150 |
| One full evaluation run | ₹450 |
| Re-running only what changed | ₹200 |
| Reserve for live mode, the video and judges trying uploads | ₹200 |

Run a 5-pitch trial before any full run. Saved responses mean repeat runs cost little.

## 12. Privacy and safety

- The public demo contains only fictional people, companies and audio.
- Ask for consent before recording. State clearly that rules on recording vary by situation.
- Each upload, and every saved Sarvam answer about it, sits in one folder. It is deleted after an hour, on request, or when the server stops. Copies sent to Sarvam are handled under Sarvam's terms.
- Not built yet: masking phone numbers, account numbers and IDs before text goes to a language model.
- Never log transcripts, documents or keys.
- Text inside a document or transcript is data. It can never change the engine's instructions.
- Always show: "This is not legal or financial advice."

## 13. Configuration

| Variable | Use |
|---|---|
| `SARVAM_API_KEY` | Required for the engine and server |
| `LIKHIT_VISITOR_LIMIT` | Checks and live sessions one visitor may start in 24 hours; no limit if unset |
| `LIKHIT_DAILY_LIMIT` | The same for everybody together |
| `LIKHIT_VISITOR_HEADER` | The header the host's front door writes with the visitor's address |
| `TTS_MODEL` | Voice model; defaults to `bulbul:v4-flash` |
| `MOCK=1` | Uses saved responses, with no API calls. Never used for results |

`.env` is never committed. `.env.example` lists names only.

## 14. Questions checked on 25 December 2026

Each answer comes from one short fictional case with generated voices, so treat it as a first reading.

| Question | Answer |
|---|---|
| Can one batch job combine speaker separation, keyterms and word timestamps? | Yes |
| How well does speaker separation work on one-microphone audio? | Correct on every line, but the voices were generated and did not overlap |
| Does `sarvam-105b` follow a strict JSON schema on Hindi-English text? | Yes, though once it stalled until the length limit before a required field. We use JSON mode |
| Are Parse's boxes precise enough to highlight one clause? | They arrive per block; not yet drawn on the page |
| Is Prism better on the original text or an English translation? | Not tested. We currently send English |
| Does the key have access to every product we plan to use? | Yes for those used so far |
