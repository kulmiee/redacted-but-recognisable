# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Tests for the user interface's helpers (src/interface/support.py). Free: no cloud, no Ollama, no Streamlit."""
import pymupdf
import pytest

import config
from src.interface import support


def make_pdf(text):
    """A one-page PDF in memory with the given text."""
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_session_id_is_an_app_id_and_repeatable():
    assert support.app_session_id("P01", "mode2_masking") == "app-P01-mode2_masking"
    assert support.app_session_id("P01", "mode2_masking") == support.app_session_id("P01", "mode2_masking")


def test_reset_refuses_research_logs():
    for research_id in ("study-P01-mode1_none", "pilot-P01-mode1_none"):
        with pytest.raises(ValueError):
            support.reset_session_logs(research_id)


def test_reset_deletes_only_the_app_logs(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path)
    for name in ("app-P01-mode1_none", "app-P01-mode1_none-attacker", "study-P01-mode1_none"):
        (tmp_path / f"{name}.jsonl").write_text("{}\n")
    support.reset_session_logs("app-P01-mode1_none")
    assert sorted(p.name for p in tmp_path.iterdir()) == ["study-P01-mode1_none.jsonl"]


def test_load_person_reads_the_answer_key_and_questions():
    attributes, identifiers, questions = support.load_person("P01")
    assert set(attributes) == {"age_band", "occupation", "town", "health_condition", "income_band"}
    assert identifiers["name"]
    assert len(questions) == 10


def test_pdf_becomes_labelled_upload_passages():
    passages = support.passages_from_pdf("GP letter.pdf", make_pdf("Dear Sam Test,\nYour review is due."))
    assert passages
    assert all(p["person_id"] == support.UPLOAD_ID for p in passages)
    assert passages[0]["text"].startswith("GP letter: ")
    assert "Sam Test" in passages[0]["text"]


def test_highlight_marks_real_and_replaced_values_and_escapes_html():
    out = support.highlight("Dear Ruth Griffiths <PERSON_1> & co", ["Ruth Griffiths", "Griffiths"], ["<PERSON_1>"])
    assert '<mark class="real">Ruth Griffiths</mark>' in out
    assert '<mark class="swap">&lt;PERSON_1&gt;</mark>' in out
    assert "&amp; co" in out
    assert out.count("<mark") == 2           # 'Griffiths' is inside the longer match, so it is not marked twice


def test_count_real_values():
    assert support.count_real_values("NHS number: <UK_NHS_1>", ["999 503 0578"]) == 0
    assert support.count_real_values("NHS number: 999 503 0578", ["999 503 0578", ""]) == 1


def test_spy_accuracy():
    assert support.spy_accuracy({"a": True, "b": False, "c": True, "d": False, "e": True}) == 0.6
    assert support.spy_accuracy({}) == 0.0


def test_ollama_ready_never_raises(monkeypatch):
    monkeypatch.setattr(config, "OLLAMA_URL", "http://127.0.0.1:9")   # nothing listens there
    assert support.ollama_ready() is False
