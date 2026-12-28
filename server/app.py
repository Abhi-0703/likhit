"""The web server.

    python -m uvicorn server.app:app --port 8000

It serves the website, and the few addresses the website needs for people's own cases.
"""

import asyncio
import json
import shutil
from contextlib import asynccontextmanager
from urllib.parse import urlsplit

from fastapi import FastAPI, File, Form, Request, UploadFile, WebSocket
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from engine.languages import LANGUAGES
from engine.pipeline import VERSION
from engine.sarvam.client import get_client
from engine.sarvam.speech import speak
from server import files, limits, live
from server.files import UserError
from server.jobs import ROOT, Job, Jobs, load_pack
from server.memory import MAX_CLIP_SECONDS, MAX_TYPED

MAX_REQUEST_BYTES = files.MAX_AUDIO_BYTES + files.MAX_DOCUMENT_BYTES + 100_000  # all files and the form around them
jobs = Jobs()
live_sessions: set[WebSocket] = set()


async def sweep_forever() -> None:
    """Delete cases older than an hour, even if nobody else comes along."""
    while True:
        await asyncio.sleep(300)
        jobs.sweep()


@asynccontextmanager
async def lifespan(app: FastAPI):
    jobs.clear_leftovers()  # from a run that was stopped suddenly
    sweeping = asyncio.create_task(sweep_forever())
    yield
    sweeping.cancel()
    jobs.clear_leftovers()


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None)


def fail(message: str, status: int, code: str) -> JSONResponse:
    return JSONResponse({"error": {"code": code, "message": message}}, status_code=status)


@app.exception_handler(UserError)
async def user_error(request: Request, error: UserError):
    return fail(error.message, error.status, "refused")


def same_site(origin: str | None, host: str | None) -> bool:
    """Browsers say which website a request came from. Only our own pages may spend credits here."""
    return origin is None or urlsplit(origin).netloc == host


@app.middleware("http")
async def only_our_pages(request: Request, call_next):
    if not same_site(request.headers.get("origin"), request.headers.get("host")):
        return fail("This request came from another website.", 403, "origin")
    # Refuse a huge upload from its stated size, before any of it is saved. A browser always states it.
    size = request.headers.get("content-length", "")
    if request.method == "POST" and not (size.isdigit() and int(size) <= MAX_REQUEST_BYTES):
        return fail("The upload is too large.", 413, "refused")
    return await call_next(request)


async def read(upload: UploadFile, limit: int) -> bytes:
    """Read a file, stopping as soon as it is too big."""
    data = await upload.read(limit + 1)
    if len(data) > limit:
        raise UserError(f"The file is larger than {limit // 1_000_000} MB.", 413)
    return data


async def read_document(uploads: list[UploadFile]) -> list[bytes]:
    """Read a PDF, or the photos of a document's pages, within the limit for all of them together."""
    if len(uploads) > files.MAX_PAGES:
        raise UserError(f"Please send no more than {files.MAX_PAGES} photos.")
    parts: list[bytes] = []
    for upload in uploads:
        parts.append(await read(upload, files.MAX_PHOTO_BYTES))
        if sum(map(len, parts)) > files.MAX_DOCUMENT_BYTES:
            raise UserError("The photos are too large together.", 413)
    return parts


@app.get("/health")
def health(request: Request) -> dict:
    return {"ok": True, "version": VERSION, "left": limits.left(limits.visitor(request))}


@app.post("/v1/cases", status_code=202)
async def new_case(request: Request, kind: str = Form(), audio: UploadFile = File(),
                   document: list[UploadFile] = File(), language: str = Form("hi")) -> dict:
    job = jobs.new(kind, "recording", language)
    try:
        files.save_document(await read_document(document), job.folder)
        files.save_audio(await read(audio, files.MAX_AUDIO_BYTES), job.folder)
        limits.spend(limits.visitor(request))
    except Exception:
        shutil.rmtree(job.folder, ignore_errors=True)
        raise
    jobs.start(job)
    return {"id": job.id}


@app.post("/v1/memory", status_code=202)
async def from_memory(request: Request, kind: str = Form(), document: list[UploadFile] = File(), text: str = Form(""),
                      audio: UploadFile | None = File(None), language: str = Form("hi")) -> dict:
    if not text.strip() and not audio:
        raise UserError("Say or type what you were promised.")
    if len(text) > MAX_TYPED:
        raise UserError(f"Please keep it under {MAX_TYPED} characters.")
    job = jobs.new(kind, "memory", language)
    job.typed = text
    try:
        files.save_document(await read_document(document), job.folder)
        if audio:
            files.save_audio(await read(audio, files.MAX_AUDIO_BYTES), job.folder, MAX_CLIP_SECONDS)
        limits.spend(limits.visitor(request))
    except Exception:
        shutil.rmtree(job.folder, ignore_errors=True)
        raise
    jobs.start(job)
    return {"id": job.id}


@app.post("/v1/papers", status_code=202)
async def new_paper(request: Request, kind: str = Form(), document: list[UploadFile] = File()) -> dict:
    """Read the paper before a live talk, so promises can be checked as they are heard."""
    job = jobs.new(kind, "paper")
    try:
        files.save_document(await read_document(document), job.folder)
        limits.spend(limits.visitor(request))
    except Exception:
        shutil.rmtree(job.folder, ignore_errors=True)
        raise
    jobs.start(job)
    return {"id": job.id}


@app.get("/v1/papers/{paper_id}")
def paper_status(paper_id: str) -> dict:
    job = paper_job(paper_id)
    return {"status": job.status, "step": job.step, "error": job.error}


def paper_job(paper_id: str) -> Job:
    job = jobs.get(paper_id)
    if job.source != "paper":
        raise UserError("That paper was not found.", 404)
    return job


def case_job(case_id: str) -> Job:
    job = jobs.get(case_id)
    if job.source == "paper":
        raise UserError("That case was not found. It may have been deleted.", 404)
    return job


@app.get("/v1/cases/{case_id}")
def case(case_id: str) -> dict:
    job = case_job(case_id)
    data = json.loads((job.folder / "data.json").read_text()) if job.status == "done" else None
    return {"status": job.status, "step": job.step, "error": job.error, "data": data}


class SellerLines(BaseModel):
    seller_lines: list[int]


@app.post("/v1/cases/{case_id}/roles", status_code=202)
def correct_roles(case_id: str, chosen: SellerLines, request: Request) -> dict:
    """The person says which lines were the seller's, and the case is checked again."""
    limits.spend(limits.visitor(request))
    jobs.check_again(case_id, set(chosen.seller_lines))
    return {"id": case_id}


def ready_file(case_id: str, name: str, media_type: str) -> FileResponse:
    path = jobs.get(case_id).folder / name
    if not path.exists():
        raise UserError("Not found.", 404)
    return FileResponse(path, media_type=media_type)


@app.get("/v1/cases/{case_id}/audio")
def case_audio(case_id: str) -> FileResponse:
    return ready_file(case_id, "audio.mp3", "audio/mpeg")


@app.get("/v1/cases/{case_id}/pages/{number}.png")
def case_page(case_id: str, number: int) -> FileResponse:
    return ready_file(case_id, f"page{number}.png", "image/png")


@app.get("/v1/cases/{case_id}/speak/{number}")
def read_aloud(case_id: str, number: int) -> FileResponse:
    """Say one result in the language of the talk. Only our own result text is ever voiced, never text sent to us."""
    job = case_job(case_id)
    if job.status != "done":
        raise UserError("Not ready yet.", 409)
    lines = json.loads((job.folder / "data.json").read_text())["lines"]
    if not 0 <= number < len(lines):
        raise UserError("Not found.", 404)
    path = job.folder / f"say-{number}.wav"
    if not path.exists():
        line = lines[number]
        text = " ".join(filter(None, [line["headlineLocal"], line["ask"] and line["ask"]["local"]]))
        language = LANGUAGES[job.language]
        path.write_bytes(speak(get_client(), text, language["voice"], language["sarvam"]))
    return FileResponse(path, media_type="audio/wav")


@app.delete("/v1/cases/{case_id}")
def delete_case(case_id: str) -> dict:
    jobs.delete(case_id)
    return {"deleted": True}


@app.websocket("/v1/live")
async def live_mode(socket: WebSocket, kind: str = "insurance", paper: str = "", language: str = "hi"):
    if not same_site(socket.headers.get("origin"), socket.headers.get("host")) or kind not in ("insurance", "loan") or language not in LANGUAGES:
        await socket.close(code=1008)
        return
    await socket.accept()
    try:
        if live_sessions:
            raise UserError("Another live session is running.", 429)
        ready = paper_job(paper) if paper else None
        if ready and (ready.status != "done" or ready.kind != kind):
            raise UserError("The paper is not ready. Choose it again.", 409)
        # Reading a paper was already counted, and covers the first talk that uses it.
        if not ready or ready.listened:
            limits.spend(limits.visitor(socket))
        if ready:
            ready.listened = True
    except UserError as error:
        await socket.send_json({"event": "error", "message": error.message})
        await socket.close()
        return
    live_sessions.add(socket)
    try:
        await live.relay(socket, load_pack(kind, language), ready.read if ready else None,
                         ready.folder / "cache" if ready else None)
    finally:
        live_sessions.discard(socket)
        try:
            await socket.close()
        except RuntimeError:
            pass  # already closed by the browser


app.mount("/", StaticFiles(directory=ROOT / "web", html=True))
