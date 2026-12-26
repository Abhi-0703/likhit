"""The shapes of the data that moves through Likhit. Every other module uses these."""

from typing import Literal

from pydantic import BaseModel

Verdict = Literal["written", "contradicted", "not_found", "unclear"]
Commitment = Literal["firm", "hedged", "question", "retracted"]


class Utterance(BaseModel):
    """One stretch of speech by one person."""

    id: int
    speaker_id: str
    role: str = "unknown"  # seller | buyer | other | unknown
    start: float  # seconds
    end: float
    text: str


class Promise(BaseModel):
    id: int
    utterance_ids: list[int]
    quote: str
    claim_en: str  # the same promise in plain English
    also: list[str] = []  # other ways it was put, each judged on its own
    type: str
    value: float | None = None
    commitment: Commitment


class Clause(BaseModel):
    id: str
    page: int
    heading: str
    text: str
    box: list[float] = []  # left, top, right, bottom, each from 0 to 1


class Field(BaseModel):
    """A key number read from the document, with how sure the reader was."""

    name: str
    value: float | None
    confidence: float
    page: int | None = None
    box: list[float] = []


class Finding(BaseModel):
    promise_id: int
    verdict: Verdict
    method: Literal["exact", "model"]
    reason: str
    clause_ids: list[str] = []
    field_names: list[str] = []
    probability: float | None = None


class Case(BaseModel):
    id: str
    pack: str
    created_at: str
    files: dict[str, str]  # file name -> fingerprint
    utterances: list[Utterance]
    promises: list[Promise]
    clauses: list[Clause]
    fields: list[Field]
    findings: list[Finding]
    real_return_percent: float | None = None
    dropped: list[str] = []  # things removed because they could not be verified
    source: str = "recording"  # recording | memory
