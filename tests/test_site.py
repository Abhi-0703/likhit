"""The website must show exactly what the engine found."""

import re
from pathlib import Path

import yaml

from bench import publish
from engine import export, letters
from engine.cache import file_hash
from engine.languages import LANGUAGES, in_language
from engine.models import Case, Finding, Promise

ROOT = Path(__file__).parent.parent
CASE = Case.model_validate_json((ROOT / "results/savitri/case.json").read_text())
DEMO = yaml.safe_load((ROOT / "web/demo.yaml").read_text())
PACK = yaml.safe_load((ROOT / "packs/insurance.yaml").read_text())
DATA = export.build(CASE, DEMO, PACK)


def promise(kind: str, value: float | None) -> Promise:
    return Promise(id=1, utterance_ids=[1], quote="q", claim_en="c", type=kind, value=value, commitment="firm")


def test_the_site_data_is_up_to_date():
    """If this fails, run: python -m engine.export results/savitri/case.json --demo web/demo.yaml --out web/case-data.js"""
    assert (ROOT / "web/case-data.js").read_text() == export.as_script(DATA)


def test_the_site_plays_the_recording_that_was_checked():
    assert file_hash(ROOT / "web/media/pitch.mp3") == CASE.files["pitch.mp3"]


def test_every_line_quotes_the_recording():
    heard = " ".join(u.text for u in CASE.utterances)
    assert all(line["said"] in heard for line in DATA["lines"])


def test_a_problem_has_a_question_and_a_written_promise_does_not():
    for line in DATA["lines"]:
        assert (line["ask"] is None) == (line["verdict"] == "written")


def test_the_complaint_uses_only_contradicted_promises():
    for line in DATA["lines"]:
        assert (line["said"] in DATA["complaint"]) == (line["verdict"] == "contradicted")


def test_a_missing_number_falls_back_to_general_words():
    wording = PACK["wording"]
    assert letters.headline(promise("guaranteed_return", 12), "contradicted", None, wording) == "The policy says otherwise."
    assert "{" not in letters.question(promise("guaranteed_return", None), wording)["en"]


def test_money_is_grouped_the_indian_way():
    assert letters.money(1_000_000) == "₹10,00,000"


def test_a_not_found_result_is_not_described_as_unsure():
    finding = Finding(promise_id=1, verdict="not_found", method="model", reason="r")

    assert "not sure" not in export.how_decided(finding)


def test_the_results_page_shows_what_the_result_files_say():
    assert (ROOT / "web/results-data.js").read_text() == publish.as_script(publish.build())
    insurance = publish.build()["unseen"][0]
    home = (ROOT / "web/index.html").read_text()
    assert f"{insurance['claims_correct']} of {insurance['claims']}" in home
    assert f"{insurance['said_contradicted']} times" in home and f"{insurance['false_contradicted']} were wrong" in home


def test_every_result_has_its_spoken_version():
    for line in DATA["lines"]:
        assert (ROOT / "web" / line["speech"]).stat().st_size > 1000


def test_every_language_has_every_headline_topic_and_question():
    for kind in ("insurance", "loan"):
        pack = yaml.safe_load(Path(f"packs/{kind}.yaml").read_text())
        for code in LANGUAGES:
            wording = in_language(pack, code)["wording"]
            assert wording["headlines"].keys() == wording[f"headlines_{code}"].keys()
            assert wording["topics"].keys() == wording[f"topics_{code}"].keys()
            assert all(question[code] for question in wording["questions"].values())
            # A blank left out of a translation would drop a number from what the person reads.
            for key, english in wording["headlines"].items():
                assert set(re.findall(r"\{\w+\}", english)) == set(re.findall(r"\{\w+\}", wording[f"headlines_{code}"][key]))


def test_no_rule_is_quoted_for_a_loan_complaint():
    draft = letters.complaint([], "A", "B", "C", "personal loan", "loan")

    assert "Rules I refer to" not in draft and "Policy number" not in draft


def test_the_picture_that_shows_the_server_is_awake_exists():
    name = re.search(r"\$\{HOSTED\}(\S+?)\?", (ROOT / "web/common.js").read_text()).group(1)
    assert (ROOT / "web" / name).is_file()
