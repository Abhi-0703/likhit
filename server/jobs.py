"""Checking a case takes a minute or so, too long to keep a web request waiting.

So an upload becomes a "job": the server replies at once with its id, works through jobs one at
a time in the background, and the page asks "is it ready?" every few seconds.

Everything about one upload lives in one folder, including the saved Sarvam answers. Deleting the
folder deletes all of it, and folders are deleted after an hour.
"""

import json
import logging
import queue
import secrets
import shutil
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml
from sarvamai.core.api_error import ApiError

from engine import cache, export, paper
from engine.languages import LANGUAGES, in_language
from engine.models import Utterance
from engine.pipeline import check, listen
from engine.sarvam.client import get_client
from server import memory
from server.files import UserError, render_pages

ROOT = Path(__file__).parent.parent
UPLOADS = ROOT / "uploads"
KEEP_SECONDS = 3600
MAX_WAITING = 3
MAX_PER_HOUR = 20
MAX_RECHECKS = 3
PACKS = ("insurance", "loan")
# A person's own case has no made-up names, so the complaint leaves blanks to fill in.
NAMES = {"buyer": "[your name]", "bank": "[bank name]", "insurer": "[insurer name]"}
log = logging.getLogger("likhit")


def load_pack(kind: str, language: str = "hi") -> dict:
    if kind not in PACKS:
        raise UserError("Choose insurance or loan.")
    if language not in LANGUAGES:
        raise UserError("Choose Hindi, English, Marathi or Tamil.")
    return in_language(yaml.safe_load((ROOT / "packs" / f"{kind}.yaml").read_text()), language)


@dataclass
class Job:
    id: str
    folder: Path
    kind: str
    source: str  # recording | memory | paper (read now, for a live session to use)
    status: str = "queued"  # queued | working | done | failed
    step: str = "Waiting for its turn"
    error: str | None = None
    created: float = field(default_factory=time.time)
    seller_lines: set[int] | None = None  # set when the person corrects who said what
    typed: str = ""  # "from memory", written instead of spoken
    rechecks: int = 0
    read: paper.Paper | None = None  # what a "paper" job found
    listened: bool = False  # whether a live session has used it
    language: str = "hi"  # of the talk, mixed with English


class Jobs:
    def __init__(self, uploads: Path = UPLOADS):
        self.uploads = uploads
        self.all: dict[str, Job] = {}
        self.started: list[float] = []
        self.waiting: queue.Queue = queue.Queue()
        self.worker: threading.Thread | None = None

    def clear_leftovers(self) -> None:
        """Delete anything a previous run of the server left behind."""
        shutil.rmtree(self.uploads, ignore_errors=True)

    def sweep(self) -> None:
        for job in list(self.all.values()):
            if time.time() - job.created > KEEP_SECONDS and job.status in ("done", "failed"):
                self.delete(job.id)

    def new(self, kind: str, source: str, language: str = "hi") -> Job:
        """Make a job and its folder. It is not started until `start`."""
        load_pack(kind, language)
        self.sweep()
        self.started = [t for t in self.started if time.time() - t < 3600]
        if len(self.started) >= MAX_PER_HOUR:
            raise UserError("This server has reached its limit for the hour. Try again later.", 429)
        if sum(j.status in ("queued", "working") for j in self.all.values()) >= MAX_WAITING:
            raise UserError("Other checks are still running. Try again in a few minutes.", 429)
        self.started.append(time.time())
        case_id = secrets.token_urlsafe(12)  # hard to guess: knowing it is what lets you see the case
        folder = self.uploads / case_id
        folder.mkdir(parents=True)
        return Job(case_id, folder, kind, source, language=language)

    def start(self, job: Job) -> None:
        self.all[job.id] = job
        job.status, job.step, job.error = "queued", "Waiting for its turn", None
        self.waiting.put(job.id)
        if not self.worker or not self.worker.is_alive():
            self.worker = threading.Thread(target=self._work, daemon=True)
            self.worker.start()

    def get(self, case_id: str) -> Job:
        if job := self.all.get(case_id):
            return job
        raise UserError("That case was not found. It may have been deleted.", 404)

    def delete(self, case_id: str) -> None:
        job = self.get(case_id)
        self.all.pop(case_id, None)
        shutil.rmtree(job.folder, ignore_errors=True)

    def check_again(self, case_id: str, seller_lines: set[int]) -> None:
        """Run a finished case once more with the person's answer about who said what."""
        job = self.get(case_id)
        if job.status != "done" or job.source != "recording":
            raise UserError("This case cannot be checked again right now.", 409)
        if job.rechecks >= MAX_RECHECKS:
            raise UserError(f"A case can be checked again {MAX_RECHECKS} times.", 429)
        job.rechecks += 1
        job.seller_lines = seller_lines
        self.start(job)

    def _work(self) -> None:
        while True:
            if job := self.all.get(self.waiting.get()):
                self.run(job)

    def run(self, job: Job) -> None:
        """Do one job. One at a time, so this job's answers are saved in this job's folder."""
        usual, cache.CACHE_DIR = cache.CACHE_DIR, job.folder / "cache"
        job.status = "working"
        try:
            self._check(job)
            job.status, job.step = "done", "Ready"
        except UserError as error:
            job.status, job.error = "failed", error.message
        except ApiError as error:
            log.error("Sarvam refused a request: status %s", error.status_code)
            busy = error.status_code == 429
            job.status = "failed"
            job.error = "Sarvam is busy. Try again in a minute." if busy else "A Sarvam service refused this request."
        except Exception:
            log.exception("A check failed")
            job.status, job.error = "failed", "Something went wrong while checking these files."
        finally:
            cache.CACHE_DIR = usual
            if job.id not in self.all:  # deleted while we were working: leave nothing behind
                shutil.rmtree(job.folder, ignore_errors=True)

    def _check(self, job: Job) -> None:
        def step(message: str) -> None:
            job.step = message

        pack = load_pack(job.kind, job.language)
        document, audio = job.folder / "document.pdf", job.folder / "audio.mp3"
        if job.source == "paper":
            step("Reading the paper")
            job.read = paper.read(get_client, document, pack)
            if not job.read.clauses:
                raise UserError("No writing could be read on that paper. Try a clearer photo.")
            return
        if job.source == "memory":
            step("Writing down what you remember")
            utterances = memory.lines(get_client, job.typed, audio if audio.exists() else None,
                                          pack["language"], pack["mode"])
            files = {}
        else:
            step("Transcribing, with speakers separated")
            utterances = listen(audio, pack)
            files = {"recording": cache.file_hash(audio)}
        if not utterances:
            raise UserError("No speech was heard in the recording.")
        if job.seller_lines is not None:
            for line in utterances:
                line.role = "seller" if line.id in job.seller_lines else "buyer"

        case = check(utterances, document, pack, job.id, files, step, job.source)
        step("Preparing your results")
        pages = render_pages(document, job.folder)
        product = "policy" if job.kind == "insurance" else "personal loan"
        data = export.build(case, {**NAMES, "product": product}, pack)
        base = f"/v1/cases/{job.id}"
        data["id"] = job.id
        data["audio"] = f"{base}/audio" if audio.exists() and job.source == "recording" else None
        data["pages"] = [f"{base}/pages/{n}.png" for n in range(1, pages + 1)]
        for number, line in enumerate(data["lines"]):
            line["speech"] = f"{base}/speak/{number}?v={int(time.time())}"  # new after a re-check
        for stale in job.folder.glob("say-*.wav"):
            stale.unlink()
        (job.folder / "data.json").write_text(json.dumps(data, ensure_ascii=False))
