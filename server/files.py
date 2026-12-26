"""Check what people upload before anything reads it, and tidy it into known formats."""

import subprocess
from pathlib import Path

import pypdfium2 as pdfium

MAX_AUDIO_BYTES = 25_000_000
MAX_PDF_BYTES = 5_000_000
MAX_SECONDS = 600
MAX_PAGES = 10


class UserError(Exception):
    """Something the person can act on. The message is shown to them as it is."""

    def __init__(self, message: str, status: int = 400):
        super().__init__(message)
        self.message, self.status = message, status


def audio_format(data: bytes) -> str:
    """Name the format from the first bytes of the file, never from its file name.

    ffmpeg is then told which reader to use. Left to guess, it would also accept "playlist" files
    that tell it to open other files or web addresses, which an upload must never be able to do.
    """
    if data[:4] == b"RIFF" and data[8:12] == b"WAVE":
        return "wav"
    if data[:3] == b"ID3" or (len(data) > 1 and data[0] == 0xFF and data[1] & 0xE6 in (0xE2, 0xE0)):
        return "mp3"
    if data[4:8] == b"ftyp":
        return "mp4"
    if data[:4] == b"OggS":
        return "ogg"
    if data[:4] == b"\x1a\x45\xdf\xa3":
        return "webm"
    if data[:4] == b"fLaC":
        return "flac"
    if len(data) > 1 and data[0] == 0xFF and data[1] & 0xF6 == 0xF0:
        return "aac"
    raise UserError("That does not look like a recording. Use WAV, MP3, M4A, OGG, WebM, FLAC or AAC.")


def seconds_of(path: Path) -> float:
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, timeout=60)
    try:
        return float(out.stdout.strip())
    except ValueError:
        raise UserError("That recording could not be read.")


def save_audio(data: bytes, folder: Path, limit: float = MAX_SECONDS) -> Path:
    """Convert to a plain one-channel MP3, dropping any hidden notes such as where it was recorded."""
    kind = audio_format(data)
    raw, clean = folder / "original", folder / "audio.mp3"
    raw.write_bytes(data)
    try:
        result = subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-protocol_whitelist", "file", "-f", kind, "-i", str(raw),
             "-vn", "-map_metadata", "-1", "-ac", "1", "-t", str(limit + 1), "-b:a", "64k", str(clean)],
            capture_output=True, timeout=180)
    finally:
        raw.unlink(missing_ok=True)
    if result.returncode != 0:
        raise UserError("That recording could not be read.")
    if seconds_of(clean) > limit + 0.5:
        raise UserError(f"The recording is too long. The limit here is {int(limit // 60) or int(limit)} "
                        f"{'minutes' if limit >= 120 else 'seconds'}.")
    return clean


def save_document(data: bytes, folder: Path) -> Path:
    if data[:5] != b"%PDF-":
        raise UserError("The document must be a PDF.")
    path = folder / "document.pdf"
    path.write_bytes(data)
    try:
        pages = len(pdfium.PdfDocument(path))
    except pdfium.PdfiumError:
        raise UserError("That PDF could not be opened. Is it locked with a password?")
    if pages > MAX_PAGES:
        raise UserError(f"The document has {pages} pages. The limit here is {MAX_PAGES}.")
    return path


def render_pages(pdf: Path, folder: Path) -> int:
    """A picture of each page, so the website can highlight the clause on it."""
    document = pdfium.PdfDocument(pdf)
    for number, page in enumerate(document, start=1):
        page.render(scale=1.6).to_pil().save(folder / f"page{number}.png")
    return len(document)
