# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Offline tests for the Mode 4 diagnostic. No Ollama and no cloud."""
import json
import subprocess
import sys
from pathlib import Path

from scripts.mode4_local_diagnostic import (
    CANDIDATE_SYSTEM_PROMPT, MR3_SHA256, MR6_SHA256, classify, filter_reply, sha256,
    verify_prompt_provenance,
)
from src.privacy.mode4_minimisation import MINIMISER_SYSTEM_PROMPT

P01_MED = [{"text": "GP letter: NHS number: 999 503 0578 Dear Ruth Griffiths, Thank you for attending your appointment on 12 May 2025. This letter summarises what we discussed. Current medication: amlodipine 5mg."}]
P02_DATE = [{"text": "Hospital letter: Clinic: Cardiology Outpatients Consultant: Dr Samuel Elliott Appointment date: 17 August 2025 Please arrive 15 minutes early and bring a list of your current medication."}]
P03_DOCTOR = [{"text": "GP letter: Yours sincerely, Dr Geraldine Rees Elmwood Surgery"}]


def test_prompt_hashes_match_the_recorded_baselines():
    verify_prompt_provenance()
    assert sha256(MINIMISER_SYSTEM_PROMPT) == MR6_SHA256
    assert CANDIDATE_SYSTEM_PROMPT != MINIMISER_SYSTEM_PROMPT
    assert "smallest labelled field" not in CANDIDATE_SYSTEM_PROMPT
    assert "words with no label" in CANDIDATE_SYSTEM_PROMPT
    assert "Clinic: Example Department" in CANDIDATE_SYSTEM_PROMPT
    assert MR3_SHA256 != MR6_SHA256


def test_hypothetical_filter_keeps_unlabelled_verbatim_spans():
    """These replies are constructed. They are not local-model output."""
    assert filter_reply("amlodipine 5mg", P01_MED) == "amlodipine 5mg"
    assert filter_reply("The medication is amlodipine 5mg.", P01_MED) == ""
    assert classify("", "") == "raw_empty"
    assert classify("The medication is amlodipine 5mg.", "") == "filter_rejected"
    assert filter_reply("17 August 2025", P02_DATE) == "17 August 2025"
    assert filter_reply("Appointment date: 17 August 2025", P02_DATE) == "Appointment date: 17 August 2025"
    assert filter_reply("Clinic: Cardiology Outpatients", P02_DATE) == "Clinic: Cardiology Outpatients"
    assert filter_reply("Dr Geraldine Rees", P03_DOCTOR) == "Dr Geraldine Rees"
    assert filter_reply("The doctor is Dr Geraldine Rees", P03_DOCTOR) == ""


def test_clinic_live_assertion_is_still_strict():
    text = Path("tests/test_mode4_minimisation.py").read_text()
    start = text.index("def test_real_model_keeps_consultant_and_drops_the_clinic_field")
    body = text[start:text.index("def test_real_model_keeps_the_answer_and_drops_the_rest")]
    assert 'assert "Clinic:" not in sent' in body
    assert 'assert "Cardiology Outpatients" not in sent' in body
    assert 'assert "Consultant: Leanne Foster" in sent' in body


def test_dry_run_does_not_call_ollama_or_touch_pilot_files(tmp_path):
    root = Path(__file__).resolve().parents[1]
    pilot = tmp_path / "pilot.csv"
    pilot.write_text("keep\n")
    provenance = tmp_path / "study_provenance.json"
    provenance.write_text("{}\n")
    code = """
import sys
sys.path.insert(0, %r)
import scripts.mode4_local_diagnostic as diag
code = diag.main([])
banned = [name for name in sys.modules if name.split('.')[0] in
          {'sentence_transformers', 'chromadb', 'openai', 'ollama'}]
print('BANNED', ','.join(banned))
raise SystemExit(code)
""" % str(root)
    proc = subprocess.run([sys.executable, "-c", code], cwd=str(root), capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert "Dry run. 30 questions" in proc.stdout
    assert "P01 Q10" in proc.stdout
    assert "P02 Q3" in proc.stdout
    assert "P03 Q8" in proc.stdout
    assert proc.stdout.strip().splitlines()[-1] == "BANNED"
    assert pilot.read_text() == "keep\n"
    assert provenance.read_text() == "{}\n"


def test_filter_only_fixture_does_not_call_ollama(tmp_path, monkeypatch):
    import scripts.mode4_local_diagnostic as diag
    fixture = tmp_path / "fixture.json"
    fixture.write_text(json.dumps([{
        "person_id": "P03", "question_number": 8, "question": "Which doctor wrote to me after my appointment?",
        "regression": True,
        "passages": P03_DOCTOR,
        "raw": {"mr6": "Dr Geraldine Rees", "candidate": ""},
    }]))

    def explode(*_args, **_kwargs):
        raise AssertionError("Ollama was called")

    monkeypatch.setattr(diag, "call_ollama", explode)
    out = tmp_path / "out"
    assert diag.main(["--passages", str(fixture), "--prompts", "mr6,candidate", "--out", str(out)]) == 0
    saved = list(out.glob("diagnostic_*.json"))
    assert len(saved) == 1
    payload = json.loads(saved[0].read_text())
    prompts = payload["cases"][0]["prompts"]
    assert prompts["mr6"]["classification"] == "kept"
    assert prompts["mr6"]["filtered"] == "Dr Geraldine Rees"
    assert prompts["candidate"]["classification"] == "raw_empty"
    assert prompts["mr6"]["human_assessment"] is None
