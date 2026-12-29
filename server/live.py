"""Live mode: hear the pitch as it happens, ask the right question, and check it against the paper.

The browser sends sound to us, we pass it to Sarvam's live transcription, and each finished
sentence is checked for a promise. If the person gave us the paper first, each promise is also
compared with it. Live transcription does not say who is speaking, so nobody is accused: a
result says what the paper says IF that sentence was the seller's.
"""

import asyncio
import base64
import json
import logging
from pathlib import Path

from fastapi import WebSocket, WebSocketDisconnect
from sarvamai import AsyncSarvamAI, RealtimeAudioInput, RealtimeEnd

from engine import cache, export, letters
from engine.models import Promise, Utterance
from engine.paper import Paper, judge_promises
from engine.pipeline import examples_of
from engine.promises import build_promises, claims_in
from engine.sarvam.client import get_client, get_key
from engine.verify import numbers_in, takes_back
from server.memory import sentences

MAX_SECONDS = 600
BYTES_PER_SECOND = 16_000 * 2  # 16,000 samples a second, 2 bytes each
CERTAIN = 0.6
CONTEXT = 8  # how many earlier sentences help to understand the newest one
MAX_CHECKS = 25  # sentences compared with the paper in one session, to bound what it can cost
WORST_FIRST = ["contradicted", "not_found", "unclear", "written"]
PAUSE_MS = "300"  # a pause this long ends a block of speech, so its cards come sooner
NOTHING = "No promise about money, returns, withdrawal, fees or cover"
log = logging.getLogger("likhit")


def spot(client, line: str, types: dict[str, str]) -> str | None:
    """Ask Sarvam Prism what kind of promise this sentence makes, if any."""
    response = client.decisions.create(
        model="sarvam-prism",
        state={"sales_line": line},
        questions={"kind": {"type": "choice", "instructions": "Which kind of promise does this line make?",
                            "criteria": {**types, "none": NOTHING}}},
    )
    answer = response.answers["kind"]
    return answer.choice if answer.choice != "none" and answer.probabilities[answer.choice] >= CERTAIN else None


def card(kind: str, line: str, wording: dict, language: str = "hi") -> dict:
    numbers = numbers_in(line)
    value = next(iter(numbers)) if len(numbers) == 1 else None
    promise = Promise(id=1, utterance_ids=[1], quote=line, claim_en="", type=kind, value=value, commitment="firm")
    return {"event": "card", "heard": line, "topic": wording["topics"].get(kind, wording["topics"]["other"]),
            "topicLocal": wording[f"topics_{language}"].get(kind, wording[f"topics_{language}"]["other"]),
            "ask": letters.question(promise, wording, language)}


def own_claims(claims: list[dict], kind: str | None, earlier: set[str]) -> list[dict]:
    """Drop claims the model has copied from earlier in the talk onto the newest sentence.

    It reads the talk to understand a sentence, and often lists an earlier claim again. Those
    repeat a topic that already has its own card, and are not what this sentence was about.
    """
    named = any(c["type"] == kind for c in claims)
    # A copy sometimes arrives filed under "other", so that is not believed beside the real thing.
    return [c for c in claims if c["type"] == kind or (c["type"] not in earlier and not (named and c["type"] == "other"))]


def check_sentence(client_of, heard: list[str], pack: dict, paper: Paper, kind: str | None,
                   earlier: set[str]) -> tuple[set[str], list[dict], bool]:
    """Compare the newest sentence with the paper.

    Returns the kinds of claim it makes, each result, and whether it only asked or said "maybe",
    which is not something to ask anyone to sign.
    """
    # Who is speaking is unknown, so every line is offered as the seller's. A question or a "maybe"
    # is recognised as such by the model and is not judged.
    lines = [Utterance(id=n, speaker_id="0", role="seller", start=0, end=0, text=text)
             for n, text in enumerate(heard, start=1)][-CONTEXT:]
    claims = claims_in(client_of, lines, lines[-1], pack["promise_types"], examples_of(pack),
                       pack.get("language_name", "Hindi"))
    if kind:  # a correction with no card of its own keeps everything, to know what it corrects
        claims = own_claims(claims, kind, earlier)
    promises, _ = build_promises({lines[-1].id: claims}, lines)

    wording = pack["wording"]
    local = {"headlines": wording[f"headlines_{pack.get('local', 'hi')}"]}
    results = []
    for finding in judge_promises(client_of, promises, paper):
        promise = next(p for p in promises if p.id == finding.promise_id)
        _, clauses = export.evidence(finding, paper)
        results.append({
            "verdict": finding.verdict,
            "headline": letters.headline(promise, finding.verdict, paper.rate, wording),
            "headlineLocal": letters.headline(promise, finding.verdict, paper.rate, local),
            "caption": export.caption(finding.verdict, clauses, wording.get("paper", "policy")),
            "passage": clauses[0].text if clauses else "",
        })
    results = list({(r["verdict"], r["headline"], r["passage"]): r for r in results}.values())  # say each thing once
    results.sort(key=lambda r: WORST_FIRST.index(r["verdict"]))
    only_maybe = bool(promises) and all(p.commitment != "firm" for p in promises)
    return {c["type"] for c in claims}, results, only_maybe


def point(result: dict, sentence: str) -> tuple:
    """What makes two answers from the paper the same point: the same verdict resting on the same clause.

    With no clause there is nothing to show they are the same, so each sentence stands on its own.
    """
    return result["verdict"], result["headline"], result["passage"] or sentence


class Talk:
    """One live session: what has been heard, and the cards shown for it."""

    def __init__(self, browser: WebSocket, pack: dict, paper: Paper | None):
        self.browser, self.pack, self.paper = browser, pack, paper
        self.heard: list[str] = []
        self.shown: set[tuple] = set()  # ask each thing once
        self.answered: set[tuple] = set()  # what the paper has already said, so it is not repeated
        self.cards: list[dict] = []  # id, which sentence, what kind
        self.checking: list[asyncio.Task] = []
        self.sending = asyncio.Lock()  # several checks may finish at once

    async def send(self, message: dict) -> None:
        async with self.sending:
            await self.browser.send_json(message)

    async def hear(self, sentences_said: list[str]) -> None:
        """Show a card for each promise at once, then fill in what the paper says."""
        # The Prism calls wait for the network, so run them aside and keep listening.
        kinds = await asyncio.gather(
            *(asyncio.to_thread(spot, get_client(), sentence, self.pack["promise_types"]) for sentence in sentences_said))
        for kind, sentence in zip(kinds, sentences_said):
            new_words = sentence not in self.heard
            self.heard.append(sentence)
            position = len(self.heard)
            card_id, repeat = None, None
            if kind:
                suggestion = card(kind, sentence, self.pack["wording"], self.pack.get("local", "hi"))
                key = (kind, *sorted(numbers_in(sentence))) if self.paper else (kind, suggestion["ask"]["en"])
                if key not in self.shown:
                    self.shown.add(key)
                    card_id = await self.show(suggestion, kind, position)
                elif self.paper and new_words:
                    # Same topic, other words. It gets a card only if the paper has something new to say:
                    # otherwise a passing remark ("the tea is free") would hide a later promise about charges.
                    repeat = suggestion
            # A correction is looked at even without a card, to take back what it corrects.
            if not (self.paper and (card_id or repeat or takes_back(sentence))):
                continue
            if len(self.checking) < MAX_CHECKS:
                topic = kind if card_id or (repeat and not takes_back(sentence)) else None
                self.checking.append(asyncio.create_task(
                    self.check(position, card_id, topic, repeat, list(self.checking))))
                continue
            if repeat:
                card_id = await self.show(repeat, kind, position)
            if card_id:
                await self.send({"event": "checked", "id": card_id, "results": [], "note": "Not checked: too many."})

    async def show(self, suggestion: dict, kind: str, position: int) -> int:
        """Put a new card on the page and return its number."""
        card_id = len(self.cards) + 1
        self.cards.append({"id": card_id, "position": position, "kind": kind})
        await self.send({**suggestion, "id": card_id, "checking": self.paper is not None})
        return card_id

    async def check(self, position: int, card_id: int | None, kind: str | None, repeat: dict | None,
                    earlier_checks: list[asyncio.Task]) -> None:
        """Compare one sentence with the paper. A `repeat` has no card yet, and earns one only with news."""
        heard = self.heard[:position]
        note, only_maybe = "", False
        try:
            earlier = {c["kind"] for c in self.cards if c["position"] < position}
            kinds, results, only_maybe = await asyncio.to_thread(
                check_sentence, get_client, heard, self.pack, self.paper, kind, earlier)
        except Exception:
            log.exception("A live check failed")
            kinds, results, note = set(), [], "This one could not be checked."
        if repeat and earlier_checks:
            await asyncio.wait(earlier_checks)  # to know everything the paper has already said
        if takes_back(heard[-1]):
            for old in self.cards:
                if old["position"] == position - 1 and old["kind"] in kinds:
                    await self.send({"event": "withdrawn", "id": old["id"]})
        if repeat:
            results = [r for r in results if point(r, heard[-1]) not in self.answered]
            if not results and not note:
                return  # nothing the person has not already been told
        self.answered.update(point(r, heard[-1]) for r in results)
        if repeat:
            card_id = await self.show(repeat, kind, position)
        if card_id:
            note = note or ("" if results else "Not checked: it sounded like a question or a maybe.")
            await self.send({"event": "checked", "id": card_id, "results": results, "note": note,
                             "maybe": only_maybe})


async def from_browser(browser: WebSocket, sarvam) -> None:
    """Pass sound on to Sarvam until the person presses stop, or the time limit is reached."""
    received = 0
    try:
        while received < MAX_SECONDS * BYTES_PER_SECOND:
            message = await browser.receive()
            if message["type"] == "websocket.disconnect" or message.get("text") == "stop":
                break
            if chunk := message.get("bytes"):
                received += len(chunk)
                await sarvam.send_realtime_audio_input(RealtimeAudioInput(audio=base64.b64encode(chunk).decode()))
    finally:
        await sarvam.send_realtime_end(RealtimeEnd())


async def from_sarvam(talk: Talk, sarvam) -> None:
    """Show each sentence as it arrives, and a card if it makes a promise."""
    async for message in sarvam:
        if message.event == "transcript.partial":
            await talk.send({"event": "partial", "text": message.text})
        elif message.event == "transcript.final" and message.text.strip():
            await talk.send({"event": "line", "text": message.text})
            # One block of talk can hold several sentences. A question is not a promise.
            await talk.hear([s for s in sentences(message.text) if not s.endswith("?") and len(s.split()) > 2])
        elif message.event == "error":
            log.error("Live transcription error: %s", message.code)
            await talk.send({"event": "error", "message": "Live transcription stopped."})
            if message.is_fatal:
                break
        elif message.event == "session.end":
            break


async def relay(browser: WebSocket, pack: dict, paper: Paper | None = None, folder: Path | None = None) -> None:
    cache.own_folder.set(folder)  # what is heard is saved beside the paper, and deleted with it
    talk = Talk(browser, pack, paper)
    client = AsyncSarvamAI(api_subscription_key=get_key())
    try:
        async with client.speech_to_text_realtime_streaming.connect(
            language_code=pack["language"], model="saaras:v4", mode=pack.get("mode", "codemix"),
            keyterms=json.dumps(pack["keyterms"]), silence_duration_ms=PAUSE_MS,
        ) as sarvam:
            await browser.send_json({"event": "ready"})
            sending = asyncio.create_task(from_browser(browser, sarvam))
            try:
                await from_sarvam(talk, sarvam)
            finally:
                sending.cancel()
        await asyncio.gather(*talk.checking)  # let the last checks arrive before saying we are done
        await talk.send({"event": "done"})
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("Live mode failed")
        try:
            await browser.send_json({"event": "error", "message": "Live mode could not reach Sarvam."})
        except Exception:
            pass
