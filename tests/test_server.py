"""The server must refuse what it should, and leave nothing behind. No test here calls Sarvam."""

import asyncio
import io
import wave

import pypdfium2 as pdfium
import pytest
from fastapi.testclient import TestClient
from PIL import Image
from reportlab.pdfgen.canvas import Canvas

from engine import cache
from server import app as server
from server import files, limits
from server.files import UserError
from server.jobs import Jobs, load_pack
from server.live import check_sentence, own_claims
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
    (silence(1), b"hello", "must be one PDF"),
    (silence(1), pdf(files.MAX_PAGES + 1), "pages"),
])
def test_a_wrong_file_is_refused_and_nothing_is_kept(client, audio, document, message):
    reply = upload(client, audio, document)

    assert reply.status_code == 400
    assert message in reply.json()["error"]["message"]
    assert list(server.jobs.uploads.iterdir()) == []


def photo(width: int = 600, height: int = 800, turned: bool = False) -> bytes:
    out = io.BytesIO()
    picture = Image.new("RGB", (width, height), "white")
    exif = picture.getexif()
    if turned:
        exif[0x0112] = 6  # "turn me a quarter to the right", as a phone held sideways writes
    picture.save(out, "JPEG", exif=exif)
    return out.getvalue()


def test_photos_of_the_pages_become_one_pdf_the_right_way_up(tmp_path):
    path = files.save_document([photo(), photo(800, 600, turned=True)], tmp_path)

    pages = pdfium.PdfDocument(path)
    assert len(pages) == 2
    assert all(page.get_width() < page.get_height() for page in pages)


@pytest.mark.parametrize("parts, message", [
    ([photo(), pdf()], "must be one PDF"),
    ([pdf(), pdf()], "must be one PDF"),
    ([b"\xff\xd8\xff not really a photo"], "could not be opened"),
])
def test_a_mix_or_a_broken_photo_is_refused(tmp_path, parts, message):
    with pytest.raises(UserError, match=message):
        files.save_document(parts, tmp_path)


def test_photos_can_be_uploaded(client):
    reply = client.post("/v1/cases", data={"kind": "insurance"},
                        files=[("audio", ("a.wav", silence(1))), ("document", ("1.jpg", photo())),
                               ("document", ("2.jpg", photo()))])

    assert reply.status_code == 202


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


def test_an_abbreviation_does_not_split_a_sentence():
    assert sentences("Mr. Sharma, you pay Rs. 1 lakh a year. No charges.") == [
        "Mr. Sharma, you pay Rs. 1 lakh a year.", "No charges."]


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


def test_claims_copied_from_earlier_in_a_talk_are_dropped():
    claims = [{"type": "product_nature"}, {"type": "premium_amount"}, {"type": "premium_term"}, {"type": "other"}]

    kept = own_claims(claims, "premium_amount", earlier={"product_nature", "premium_amount"})

    assert [c["type"] for c in kept] == ["premium_amount", "premium_term"]


@pytest.mark.parametrize("commitment, expected", [("hedged", True), ("question", True), (None, False)])
def test_live_says_when_a_line_was_only_a_maybe(monkeypatch, commitment, expected):
    claim = {"confirms_earlier": False, "type": "bonus", "claim_en": "c", "value": None, "commitment": commitment}
    monkeypatch.setattr("server.live.claims_in", lambda *args: [claim] if commitment else [])
    monkeypatch.setattr("server.live.judge_promises", lambda *args: [])

    pack = load_pack("insurance")
    _, results, only_maybe = check_sentence(None, ["bonus मिल सकता है"], pack, None, "bonus", set())

    # No claim at all is not the same as a "maybe": the line stays on the slip.
    assert results == [] and only_maybe is expected


def hear_live(monkeypatch, *talk):
    """Run sentences through live mode. Each comes with what the paper would say: a verdict and a clause."""
    answers = {sentence: (verdict, clause) for sentence, verdict, clause in talk}

    def judged(client_of, heard, *rest):
        verdict, clause = answers[heard[-1]]
        return {"charges"}, [{"verdict": verdict, "headline": verdict, "passage": clause}], False

    monkeypatch.setattr("server.live.get_client", lambda: None)
    monkeypatch.setattr("server.live.spot", lambda *args: "charges")
    monkeypatch.setattr("server.live.check_sentence", judged)
    sent = []

    class Browser:
        async def send_json(self, message):
            sent.append(message)

    async def run():
        session = server.live.Talk(Browser(), load_pack("insurance"), "a paper")
        for sentence, _, _ in talk:
            await session.hear([sentence])
        await asyncio.gather(*session.checking)

    asyncio.run(run())
    heard = {m["id"]: m["heard"] for m in sent if m["event"] == "card"}
    return [(heard[m["id"]], m["results"][0]["verdict"]) for m in sent if m["event"] == "checked"]


def test_small_talk_cannot_hide_a_later_promise_on_the_same_topic(monkeypatch):
    shown = hear_live(monkeypatch,
                      ("यहाँ चाय बिल्कुल free है।", "not_found", ""),
                      ("इसमें कोई charges नहीं हैं।", "contradicted", "A charge is deducted every year."))

    assert shown == [("यहाँ चाय बिल्कुल free है।", "not_found"), ("इसमें कोई charges नहीं हैं।", "contradicted")]


def test_live_does_not_show_the_same_point_twice(monkeypatch):
    clause = "A charge is deducted every year."
    shown = hear_live(monkeypatch,
                      ("इसमें कोई charges नहीं हैं।", "contradicted", clause),
                      ("कोई भी charge नहीं कटता।", "contradicted", clause),
                      ("इसमें कोई charges नहीं हैं।", "contradicted", clause))

    assert shown == [("इसमें कोई charges नहीं हैं।", "contradicted")]


def send_paper(client, document: bytes = b"", **headers):
    return client.post("/v1/papers", data={"kind": "insurance"}, headers=headers,
                       files=[("document", ("d.pdf", document or pdf()))])


def test_a_paper_is_accepted_but_is_not_a_case(client):
    paper_id = send_paper(client).json()["id"]

    assert client.get(f"/v1/papers/{paper_id}").json()["status"] == "queued"
    assert client.get(f"/v1/cases/{paper_id}").status_code == 404
    assert server.jobs.get(paper_id).source == "paper"


def test_live_refuses_a_paper_that_has_not_been_read(client):
    paper_id = send_paper(client).json()["id"]

    with client.websocket_connect(f"/v1/live?kind=insurance&paper={paper_id}") as socket:
        assert "not ready" in socket.receive_json()["message"]


def test_reading_a_paper_covers_the_first_talk_only(client, monkeypatch):
    monkeypatch.setenv("LIKHIT_VISITOR_LIMIT", "2")
    heard_with = []

    async def relay(socket, pack, paper=None, folder=None):
        heard_with.append(paper)
        await socket.send_json({"event": "ready"})

    monkeypatch.setattr(server.live, "relay", relay)
    paper_id = send_paper(client).json()["id"]
    server.jobs.get(paper_id).status = "done"
    server.jobs.get(paper_id).read = "the paper"

    replies = []
    for _ in range(3):
        with client.websocket_connect(f"/v1/live?kind=insurance&paper={paper_id}") as socket:
            replies.append(socket.receive_json()["event"])

    # One of the two for reading, one for the second talk; the third is refused.
    assert replies == ["ready", "ready", "error"]
    assert heard_with == ["the paper", "the paper"]
