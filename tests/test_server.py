"""The server must refuse what it should, and leave nothing behind. No test here calls Sarvam."""

import io
import wave

import pytest
from fastapi.testclient import TestClient
from reportlab.pdfgen.canvas import Canvas

from engine import cache
from server import app as server
from server import files, limits
from server.files import UserError
from server.jobs import Jobs
from server.memory import sentences


def silence(seconds: float) -> bytes:
    """A WAV file holding nothing but quiet."""
    out = io.BytesIO()
    with wave.open(out, "wb") as recording:
        recording.setnchannels(1)
        recording.setsampwidth(2)
        recording.setframerate(8000)
        recording.writeframes(bytes(int(8000 * seconds) * 2))
    return out.getvalue()


def pdf(pages: int = 1) -> bytes:
    out = io.BytesIO()
    canvas = Canvas(out)
    for _ in range(pages):
        canvas.drawString(72, 720, "Made-up document")
        canvas.showPage()
    canvas.save()
    return out.getvalue()


@pytest.fixture
def client(tmp_path, monkeypatch):
    """The server with an empty uploads folder, and no worker: jobs are queued but never run."""
    jobs = Jobs(tmp_path / "uploads")
    monkeypatch.setattr(jobs, "start", lambda job: jobs.all.__setitem__(job.id, job))
    monkeypatch.setattr(server, "jobs", jobs)
    for setting in ["LIKHIT_VISITOR_LIMIT", "LIKHIT_DAILY_LIMIT", "LIKHIT_VISITOR_HEADER"]:
        monkeypatch.delenv(setting, raising=False)
    monkeypatch.setattr(limits, "spent", [])
    return TestClient(server.app)


def upload(client, audio: bytes, document: bytes, kind: str = "insurance", **headers):
    return client.post("/v1/cases", data={"kind": kind}, headers=headers,
                       files={"audio": ("a.wav", audio), "document": ("d.pdf", document)})


def test_an_upload_is_accepted_and_tidied(client):
    reply = upload(client, silence(1), pdf())

    job = server.jobs.get(reply.json()["id"])
    assert reply.status_code == 202
    assert sorted(p.name for p in job.folder.iterdir()) == ["audio.mp3", "document.pdf"]


@pytest.mark.parametrize("audio, document, message", [
    (b"hello", pdf(), "does not look like a recording"),
    (b"#EXTM3U\nhttp://example.com/a.mp3\n", pdf(), "does not look like a recording"),
    (silence(1), b"hello", "must be a PDF"),
    (silence(1), pdf(files.MAX_PAGES + 1), "pages"),
])
def test_a_wrong_file_is_refused_and_nothing_is_kept(client, audio, document, message):
    reply = upload(client, audio, document)

    assert reply.status_code == 400
    assert message in reply.json()["error"]["message"]
    assert list(server.jobs.uploads.iterdir()) == []


def test_a_recording_over_the_time_limit_is_refused(tmp_path):
    with pytest.raises(UserError, match="too long"):
        files.save_audio(silence(3), tmp_path, limit=2)


def test_another_website_cannot_spend_our_credits(client):
    reply = upload(client, silence(1), pdf(), origin="https://elsewhere.example")

    assert reply.status_code == 403


def test_a_huge_upload_is_refused_from_its_size(client, monkeypatch):
    monkeypatch.setattr(server, "MAX_REQUEST_BYTES", 1000)

    assert upload(client, silence(1), pdf()).status_code == 413


def test_an_unknown_case_is_not_found(client):
    assert client.get("/v1/cases/nope").status_code == 404
    assert client.get("/v1/cases/nope/audio").status_code == 404


def test_delete_removes_the_files(client):
    case_id = upload(client, silence(1), pdf()).json()["id"]

    client.delete(f"/v1/cases/{case_id}")

    assert list(server.jobs.uploads.iterdir()) == []


def test_a_case_deleted_during_a_check_leaves_nothing(tmp_path, monkeypatch):
    jobs = Jobs(tmp_path / "uploads")
    job = jobs.new("insurance", "recording")
    jobs.all[job.id] = job

    def delete_then_save(running):
        jobs.delete(running.id)
        cache.cached("late", {}, lambda: {"text": "private"})  # recreates the folder

    monkeypatch.setattr(jobs, "_check", delete_then_save)
    jobs.run(job)

    assert not job.folder.exists()
    assert cache.CACHE_DIR.name == "api"  # put back for everyone else


def test_a_case_cannot_be_checked_again_without_end(tmp_path, monkeypatch):
    jobs = Jobs(tmp_path / "uploads")
    monkeypatch.setattr(jobs, "start", lambda job: None)
    job = jobs.new("insurance", "recording")
    jobs.all[job.id], job.status = job, "done"
    for _ in range(3):
        jobs.check_again(job.id, {1})

    with pytest.raises(UserError, match="3 times"):
        jobs.check_again(job.id, {1})


def test_a_decimal_point_does_not_split_a_sentence():
    assert sentences("Rate 8.5 percent है। कोई charge नहीं. पक्का?") == ["Rate 8.5 percent है।", "कोई charge नहीं.", "पक्का?"]


def test_the_person_can_correct_who_said_what(client):
    case_id = upload(client, silence(1), pdf()).json()["id"]
    server.jobs.get(case_id).status = "done"

    reply = client.post(f"/v1/cases/{case_id}/roles", json={"seller_lines": [2, 3]})

    assert reply.status_code == 202 and server.jobs.get(case_id).seller_lines == {2, 3}


def from_address(client, address: str):
    return upload(client, silence(1), pdf(), **{"cf-connecting-ip": address})


def test_nothing_is_limited_unless_set(client):
    assert client.get("/health").json()["left"] is None


def test_one_visitor_cannot_use_more_than_their_share(client, monkeypatch):
    monkeypatch.setenv("LIKHIT_VISITOR_LIMIT", "1")
    monkeypatch.setenv("LIKHIT_VISITOR_HEADER", "cf-connecting-ip")

    first, second, other = (from_address(client, a) for a in ["203.0.113.5", "203.0.113.5", "203.0.113.9"])

    assert [first.status_code, second.status_code, other.status_code] == [202, 429, 202]
    assert len(list(server.jobs.uploads.iterdir())) == 2  # the refused upload left nothing
    assert client.get("/health", headers={"cf-connecting-ip": "203.0.113.5"}).json()["left"] == 0


def test_a_header_is_believed_only_when_the_host_is_said_to_write_it(client, monkeypatch):
    monkeypatch.setenv("LIKHIT_VISITOR_LIMIT", "1")

    first, pretending = from_address(client, "203.0.113.5"), from_address(client, "198.51.100.7")

    assert (first.status_code, pretending.status_code) == (202, 429)


def test_new_addresses_from_one_connection_count_as_one_visitor(client, monkeypatch):
    monkeypatch.setenv("LIKHIT_VISITOR_LIMIT", "1")
    monkeypatch.setenv("LIKHIT_VISITOR_HEADER", "cf-connecting-ip")

    first, second = from_address(client, "2001:db8:1:2::1"), from_address(client, "2001:db8:1:2:ffff::9")

    assert (first.status_code, second.status_code) == (202, 429)


def test_everybody_together_has_a_limit_too(client, monkeypatch):
    monkeypatch.setenv("LIKHIT_DAILY_LIMIT", "1")
    monkeypatch.setenv("LIKHIT_VISITOR_HEADER", "cf-connecting-ip")

    first, second = from_address(client, "203.0.113.5"), from_address(client, "203.0.113.9")

    assert (first.status_code, second.status_code) == (202, 429)


def test_a_live_session_counts_too(client, monkeypatch):
    monkeypatch.setenv("LIKHIT_VISITOR_LIMIT", "0")

    with client.websocket_connect("/v1/live?kind=insurance") as socket:
        assert socket.receive_json()["message"].startswith("You have used")
