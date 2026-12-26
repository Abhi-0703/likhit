"""The things we hand to other people: the bank example and the one-page pitch. No test here calls Sarvam."""

import json

import pypdfium2

from bench import pitch
from examples import bank_check
from server import app as server
from tests.test_server import client, pdf, silence  # noqa: F401  (client is a fixture)

FINDINGS = {"lines": [{"verdict": "written"}, {"verdict": "contradicted"}]}


def test_the_bank_example_gets_the_findings_and_leaves_nothing_behind(client, tmp_path, monkeypatch):  # noqa: F811
    def finish_at_once(job):
        server.jobs.all[job.id] = job
        (job.folder / "data.json").write_text(json.dumps(FINDINGS))
        job.status = "done"

    monkeypatch.setattr(server.jobs, "start", finish_at_once)
    (tmp_path / "talk.wav").write_bytes(silence(1))
    (tmp_path / "paper.pdf").write_bytes(pdf())

    found = bank_check.check(client, tmp_path / "talk.wav", tmp_path / "paper.pdf", "insurance")

    assert found == FINDINGS
    assert list(server.jobs.uploads.iterdir()) == []


def test_the_pitch_is_one_page_and_says_what_it_must(tmp_path):
    out = pitch.build(link="https://example.test/likhit", out=tmp_path / "pitch.pdf")

    document = pypdfium2.PdfDocument(out)
    words = " ".join(document[0].get_textpage().get_text_range().split())
    assert len(document) == 1
    for needed in ["The problem", "Savitri", "Who it is for", "Results", "Try it in two minutes",
                   "Not legal or financial advice", "fictional"]:
        assert needed in words
