# Likhit's API

The website's upload pages use this API, and a bank could too. Start the server:

```bash
.venv/bin/python -m uvicorn server.app:app --port 8000
```

A complete client is [examples/bank_check.py](../examples/bank_check.py):

```bash
.venv/bin/python examples/bank_check.py talk.mp3 policy.pdf --kind insurance
```

## 1. Send the recording and the document

```bash
curl -F kind=insurance -F audio=@talk.mp3 -F document=@policy.pdf http://localhost:8000/v1/cases
```

`kind` is `insurance` or `loan`. `language` is what was spoken: `hi` (the default), `en` for English only, `mr` or `ta`. All but `en` may be mixed with English. `document` is one PDF, or photos of its pages (JPG or PNG): repeat the field once for each page, in order.

```bash
curl -F kind=insurance -F audio=@talk.mp3 -F document=@page1.jpg -F document=@page2.jpg http://localhost:8000/v1/cases
```

The reply comes at once, with status 202:

```json
{"id": "a-long-random-id"}
```

## 2. Ask until it is done

```bash
curl http://localhost:8000/v1/cases/a-long-random-id
```

`status` goes from `queued` to `working` to `done`, or `failed` with an `error`. A finished case, cut down to one promise from the made-up demo:

```json
{
  "status": "done",
  "step": "Ready",
  "error": null,
  "data": {
    "language": "hi",
    "lines": [
      {
        "said": "इसमें आपको 12% guaranteed return मिलेगा हर साल।",
        "start": 16.215,
        "end": 24.829,
        "time": "0:16",
        "type": "guaranteed_return",
        "topic": "Yearly return",
        "topicLocal": "सालाना return",
        "verdict": "contradicted",
        "headline": "About 0.38% a year is guaranteed, not 12%.",
        "headlineLocal": "पक्का सिर्फ़ लगभग 0.38% सालाना है, 12% नहीं।",
        "how": "Worked out in code from the figures in the policy",
        "caption": "Page 1 of the policy, Policy schedule",
        "passages": [
          "Policyholder: Savitri Sharma ; Age at entry: 62 years ; Annual premium: Rs. 1,00…"
        ],
        "marks": [
          {
            "page": 1,
            "box": [
              0.13180169286577992,
              0.27060548779662136,
              0.4647427173564647,
              0.28159267410057703
            ]
          },
          {
            "page": 1,
            "box": [
              0.13180169286577992,
              0.29198595825724455,
              0.37883293049471534,
              0.3029731445612003
            ]
          },
          {
            "page": 1,
            "box": [
              0.13180169286577992,
              0.3133664287178678,
              0.38817314212106113,
              0.32435361502182347
            ]
          },
          {
            "page": 1,
            "box": [
              0.13180169286577992,
              0.35612736963911423,
              0.4647427173564647,
              0.36711455594306996
            ]
          }
        ],
        "ask": {
          "local": "12% कहाँ लिखा है? दिखाइए।",
          "en": "Where is 12% written? Show me."
        }
      }
    ],
    "figures": {
      "premium": "₹1,00,000",
      "premiumYears": 5,
      "termYears": 15,
      "paid": "₹5,00,000",
      "back": "₹5,25,000",
      "rate": "0.38",
      "told": "12"
    }
  }
}
```

| Field | Meaning |
|---|---|
| `verdict` | `written`, `contradicted`, `not_found` or `unclear` |
| `said` | The exact words, copied from the transcript |
| `start`, `end` | Where they are in the recording, in seconds |
| `marks` | Where to highlight on the document: page, and a box as fractions of the page |
| `how` | Whether code or a model decided |
| `ask` | The question to put to the seller, or `null` if the promise is written |

The full reply also holds the transcript, the complaint draft and the files' fingerprints.

## 3. Delete it

```bash
curl -X DELETE http://localhost:8000/v1/cases/a-long-random-id
```

Otherwise it is deleted after an hour.

## Other addresses

| Method and path | Purpose |
|---|---|
| `POST /v1/memory` | `kind`, `language`, `document`, and `text` or a short `audio` clip |
| `POST /v1/cases/{id}/roles` | `{"seller_lines": [1, 2]}`: correct who said what and check again |
| `GET /v1/cases/{id}/audio`, `/pages/1.png`, `/speak/0` | The recording, a page of the document, a result read aloud in the language of the talk |
| `POST /v1/papers` | `kind` and `document`: read the paper before a live talk |
| `GET /v1/papers/{id}` | `status`, `step`, `error` |
| `WS /v1/live?kind=insurance&language=hi&paper={id}` | Send 16 kHz mono 16-bit sound, receive words, questions and results. `paper` is optional |
| `GET /health` | Is it running? |

Errors always look like `{"error": {"code": "...", "message": "..."}}`, with a message a person can act on.

## Live messages

Send the text `stop` when the talk is over. The server sends JSON, told apart by `event`:

| `event` | Meaning |
|---|---|
| `ready` | Start sending sound |
| `partial`, `line` | Words so far, then the finished stretch of speech |
| `card` | A promise was heard: `id`, `heard`, `topic`, `topicLocal`, `ask` (`en` and `local`), and `checking` (true if a result will follow) |
| `checked` | For the card `id`: `results`, each with `verdict`, `headline`, `headlineLocal`, `caption`, `passage`; or a `note` saying why there is none; `maybe` is true if the sentence only asked or said it might happen |
| `withdrawn` | The card `id` was taken back by the next sentence |
| `done`, `error` | The end, or a `message` saying what went wrong |

Nobody is named in these, because live transcription does not say who is speaking.

## Limits on a public server

The hosted server is at `https://likhit-mvvc.onrender.com`; give the example `--server` with that address.

No key or sign-in is needed. Each visitor, told apart by network address, may start a set number of checks and live sessions in 24 hours, and so may everybody together. Reading a paper counts as one, and covers the first live session that uses it. Over either limit the reply is `429`. `GET /health` says how many you have left in `left` (`null` when nothing is limited).

## Before a bank could really use it

This is a prototype. It has **no sign-in or API keys**: the limits above only slow misuse down, since a network address can be changed. A bank would need authentication, a proper job queue, storage rules agreed with the bank, masking of personal details, and testing on real recordings.
