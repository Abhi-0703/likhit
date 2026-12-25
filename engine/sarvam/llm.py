"""Ask Sarvam's language model for a JSON answer, and check the answer before using it."""

import json
import time
from typing import TypeVar

from pydantic import BaseModel, ValidationError
from sarvamai.errors import TooManyRequestsError

from engine.cache import cached

MODEL = "sarvam-105b"
# A reply is sometimes broken or the wrong shape. A little randomness on a retry usually fixes it.
RETRY_TEMPERATURES = (0, 0.3, 0.6)

Answer = TypeVar("Answer", bound=BaseModel)


def complete(get_client, request: dict, attempts: int = 8):
    """One chat call. If we are calling too often (HTTP 429), wait and try again."""
    for attempt in range(attempts):
        try:
            return get_client().chat.completions_v2(**request)
        except TooManyRequestsError:
            if attempt == attempts - 1:
                raise
            time.sleep(min(2 ** attempt, 20))


def ask_json(get_client, instructions: str, content: str, shape: type[Answer], examples: list = ()) -> Answer:
    """Return the model's reply as a `shape` object.

    We use JSON mode and check the shape here. With a strict schema the model once printed blank
    space until it ran out of room, when it wanted to stop before a required field. What mattered
    for finding claims was the examples, not the format: both formats found all of them.

    `examples` are (question, ideal answer) pairs shown to the model before the real question.
    """
    shown = []
    for question, ideal in examples:
        shown.append({"role": "user", "content": question})
        shown.append({"role": "assistant", "content": json.dumps(ideal, ensure_ascii=False)})
    request = {
        "model": MODEL,
        "messages": [{"role": "system", "content": instructions}, *shown, {"role": "user", "content": content}],
        "response_format": {"type": "json_object"},
        "temperature": 0,  # as repeatable as the model can be
        "reasoning_effort": None,
        "max_tokens": 1500,
    }

    def call() -> dict:
        for temperature in RETRY_TEMPERATURES:
            response = complete(get_client, {**request, "temperature": temperature})
            try:
                reply = json.loads(response.choices[0].message.content)
                return shape.model_validate(reply).model_dump()
            except (json.JSONDecodeError, TypeError, ValidationError):
                continue
        raise RuntimeError(f"{MODEL} did not return a usable answer after {len(RETRY_TEMPERATURES)} tries.")

    return shape.model_validate(cached("llm", request, call))
