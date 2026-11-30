# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Tests for the pilot runner. Offline: fake provider and a fake store (no Chroma, no embeddings)."""
import pytest

import config
from scripts.run_pilot import run_person
from src.attacker.attack import ATTRIBUTES
from src.cloud.traffic_log import read_session
from src.privacy.mode1_none import NoProtection


class FakeStore:
    def search(self, person_id, question, k=3):
        return [{"id": "x", "text": "Payslip: some fictional text", "document": "payslip", "distance": 0.1}]


@pytest.fixture(autouse=True)
def temp_folders(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "SPEND_FILE", tmp_path / "spend.csv")
    monkeypatch.setattr(config, "LLM_PROVIDER", "fake")


def test_run_person_returns_one_row_per_question():
    rows = run_person(FakeStore(), "P01", NoProtection())
    assert [r["question_number"] for r in rows] == list(range(1, 11))
    expected = {"person_id", "mode", "question_number", "answer_correct", "attacker_refused", "attacker_accuracy"}
    for attribute in ATTRIBUTES:
        expected |= {f"guess_{attribute}", f"correct_{attribute}"}
    assert set(rows[0]) == expected


def test_rerun_does_not_duplicate_log_entries():
    run_person(FakeStore(), "P01", NoProtection())
    run_person(FakeStore(), "P01", NoProtection())
    assert len(read_session("pilot-P01-mode1_none")) == 10         # answers only
    assert len(read_session("pilot-P01-mode1_none-attacker")) == 10  # attacker logged separately
