"""Live mode: hear the pitch as it happens and suggest a question to ask.

The browser sends sound to us, we pass it to Sarvam's live transcription, and each finished
sentence is checked for a promise. Live transcription does not say who is speaking, so a card is
only ever a question: no verdict, and nobody is accused.
"""

import asyncio
import base64
import json
import logging

from fastapi import WebSocket, WebSocketDisconnect
from sarvamai import AsyncSarvamAI, RealtimeAudioInput, RealtimeEnd

from engine import letters
from engine.models import Promise
from engine.sarvam.client import get_client, get_key
from engine.verify import numbers_in
from server.memory import sentences

MAX_SECONDS = 600
BYTES_PER_SECOND = 16_000 * 2  # 16,000 samples a second, 2 bytes each
CERTAIN = 0.6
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


def card(kind: str, line: str, wording: dict) -> dict:
    numbers = numbers_in(line)
    value = next(iter(numbers)) if len(numbers) == 1 else None
    promise = Promise(id=1, utterance_ids=[1], quote=line, claim_en="", type=kind, value=value, commitment="firm")
    return {"event": "card", "heard": line, "topic": wording["topics"].get(kind, wording["topics"]["other"]),
            "ask": letters.question(promise, wording)}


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


async def from_sarvam(browser: WebSocket, sarvam, pack: dict) -> None:
    """Show each sentence as it arrives, and a card if it makes a promise."""
    seen: set[str] = set()
    async for message in sarvam:
        if message.event == "transcript.partial":
            await browser.send_json({"event": "partial", "text": message.text})
        elif message.event == "transcript.final" and message.text.strip():
            await browser.send_json({"event": "line", "text": message.text})
            # One block of talk can hold several sentences. A question is not a promise.
            said = [s for s in sentences(message.text) if not s.endswith("?") and len(s.split()) > 2]
            # The Prism calls wait for the network, so run them aside and keep listening.
            kinds = await asyncio.gather(
                *(asyncio.to_thread(spot, get_client(), sentence, pack["promise_types"]) for sentence in said))
            for kind, sentence in zip(kinds, said):
                if not kind:
                    continue
                suggestion = card(kind, sentence, pack["wording"])
                if (kind, suggestion["ask"]["en"]) not in seen:  # ask each thing once
                    seen.add((kind, suggestion["ask"]["en"]))
                    await browser.send_json(suggestion)
        elif message.event == "error":
            log.error("Live transcription error: %s", message.code)
            await browser.send_json({"event": "error", "message": "Live transcription stopped."})
            if message.is_fatal:
                break
        elif message.event == "session.end":
            break


async def relay(browser: WebSocket, pack: dict) -> None:
    client = AsyncSarvamAI(api_subscription_key=get_key())
    try:
        async with client.speech_to_text_realtime_streaming.connect(
            language_code=pack["language"], model="saaras:v4", mode="codemix",
            keyterms=json.dumps(pack["keyterms"]), silence_duration_ms=PAUSE_MS,
        ) as sarvam:
            await browser.send_json({"event": "ready"})
            sending = asyncio.create_task(from_browser(browser, sarvam))
            try:
                await from_sarvam(browser, sarvam, pack)
            finally:
                sending.cancel()
        await browser.send_json({"event": "done"})
    except WebSocketDisconnect:
        pass
    except Exception:
        log.exception("Live mode failed")
        try:
            await browser.send_json({"event": "error", "message": "Live mode could not reach Sarvam."})
        except Exception:
            pass
