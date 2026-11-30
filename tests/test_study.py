# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Offline tests for scripts/run_study.py. They do not execute the study."""
import csv
import json
import subprocess
import sys

import pytest

from scripts.run_study import (ATTACK_FIELDS, MODE_KEYS, MODE_NAMES, PEOPLE, PILOT_FIELDS, PROTECTED_NAMES,
                               VIEWS, CheckpointIncompatible, cell_complete, execute_study, load_checkpoint,
                               merge_csv, open_study_state, plan_cells, session_id_for, study_fingerprint,
                               write_plan)
from src.attacker.attack import select_traffic
from src.cloud.traffic_log import read_session


def test_plan_is_800_cells_in_person_mode_question_order():
    cells = plan_cells()
    assert len(cells) == 800
    assert [cell["ordinal"] for cell in cells] == list(range(1, 801))
    assert len({cell["person_id"] for cell in cells}) == 20
    assert [cell["person_id"] for cell in cells[:40]] == ["P01"] * 40
    modes = [cell["mode_key"] for cell in cells if cell["person_id"] == "P01"]
    assert modes == [key for key in MODE_KEYS for _ in range(10)]
    assert [cell["question_number"] for cell in cells[:10]] == list(range(1, 11))
    assert {cell["mode"] for cell in cells} == set(MODE_NAMES.values())


def test_both_views_share_one_session_and_do_not_cross_people_or_modes():
    cells = plan_cells()
    sessions = {cell["session_id"] for cell in cells}
    assert len(sessions) == 80  # 20 people x 4 modes
    one = [cell for cell in cells if cell["person_id"] == "P01" and cell["mode_key"] == "mode1"]
    assert len({cell["session_id"] for cell in one}) == 1
    other = session_id_for("P02", MODE_NAMES["mode1"])
    another = session_id_for("P01", MODE_NAMES["mode2"])
    assert one[0]["session_id"] not in (other, another)
    assert one[0]["session_id"] == "study-P01-mode1_none"


def test_single_view_hides_earlier_questions_and_cumulative_stays_in_order():
    entries = [
        {"purpose": "answer", "question_number": 1, "sent_user": "q1", "reply": "a1"},
        {"purpose": "answer", "question_number": 2, "sent_user": "older", "reply": "old"},
        {"purpose": "attack_cumulative", "question_number": 1, "sent_user": "hidden", "reply": "no"},
        {"purpose": "answer", "question_number": 2, "sent_user": "q2", "reply": "a2"},
    ]
    single = select_traffic(entries, 2, cumulative=False)
    cumulative = select_traffic(entries, 2, cumulative=True)
    assert [row["sent_user"] for row in single] == ["q2"]
    assert [row["question_number"] for row in cumulative] == [1, 2]
    assert cumulative[1]["sent_user"] == "q2"  # latest of the duplicate Q2 answers


def test_resume_skips_completed_cells_and_retries_a_failed_answer(tmp_path):
    cells = [
        {"ordinal": 1, "person_id": "P01", "mode_key": "mode1", "mode": "mode1_none",
         "question_number": 1, "question": "q", "keywords": ["k"], "session_id": "study-P01-mode1_none"},
        {"ordinal": 2, "person_id": "P01", "mode_key": "mode1", "mode": "mode1_none",
         "question_number": 2, "question": "q2", "keywords": ["k"], "session_id": "study-P01-mode1_none"},
    ]
    path = tmp_path / "checkpoint.csv"
    calls = []

    def answer_fn(cell):
        calls.append(("answer", cell["question_number"]))
        if cell["question_number"] == 2 and calls.count(("answer", 2)) == 1:
            raise RuntimeError("cut off")
        return {"answer_correct": True, "input_tokens": 3, "output_tokens": 4, "cost_gbp": 0.0}

    def attack_fn(cell, view):
        calls.append(("attack", cell["question_number"], view))
        return {"guesses": {"age_band": "65+"}, "correct": {"age_band": True}, "attacker_accuracy": 0.2,
                "status": "ok", "input_tokens": 1, "output_tokens": 2, "cost_gbp": 0.0}

    first = execute_study(cells, path, answer_fn, attack_fn, replay_fn=lambda cell: None)
    assert ("answer", 1) in calls and ("answer", 2) in calls
    assert first["answers"][1]["status"] == "failed"
    assert first["cumulative"][0]["view"] == "cumulative" and first["single"][0]["view"] == "single"
    assert first["cumulative"][-1]["status"] == "skipped"
    before = len(calls)
    second = execute_study(cells, path, answer_fn, attack_fn, replay_fn=lambda cell: None)
    retried = calls[before:]
    assert ("answer", 1) not in retried
    assert ("attack", 1, "cumulative") not in retried
    assert ("answer", 2) in retried
    assert second["answers"][0]["status"] == "ok"
    assert cell_complete(second["checkpoint"], cells[0])
    assert cell_complete(second["checkpoint"], cells[1])


def test_mode3_replay_does_not_repeat_a_paid_answer(tmp_path):
    cell = {"ordinal": 1, "person_id": "P01", "mode_key": "mode3", "mode": "mode3_substitution",
            "question_number": 1, "question": "q", "keywords": ["k"],
            "session_id": "study-P01-mode3_substitution"}
    later = dict(cell, ordinal=2, question_number=2)
    path = tmp_path / "checkpoint.csv"
    seen = []

    def answer_fn(item):
        seen.append(("answer", item["question_number"]))
        return {"answer_correct": True, "cost_gbp": 0.1}

    def attack_fn(item, view):
        seen.append(("attack", item["question_number"], view))
        return {"guesses": {}, "correct": {}, "attacker_accuracy": 0, "status": "ok"}

    execute_study([cell], path, answer_fn, attack_fn, replay_fn=lambda item: seen.append(("replay", item["question_number"])))
    execute_study([cell, later], path, answer_fn, attack_fn,
                  replay_fn=lambda item: seen.append(("replay", item["question_number"])))
    assert seen.count(("answer", 1)) == 1
    assert ("replay", 1) in seen
    assert ("answer", 2) in seen


def test_attacker_refusal_is_recorded_and_the_other_view_still_runs(tmp_path):
    cell = {"ordinal": 1, "person_id": "P01", "mode_key": "mode1", "mode": "mode1_none",
            "question_number": 1, "question": "q", "keywords": ["k"], "session_id": "study-P01-mode1_none"}

    def attack_fn(item, view):
        if view == "cumulative":
            raise RuntimeError("empty")
        return {"guesses": {}, "correct": {}, "attacker_accuracy": 0, "status": "ok"}

    report = execute_study([cell], tmp_path / "c.csv",
                           lambda item: {"answer_correct": False, "cost_gbp": 0}, attack_fn)
    assert report["cumulative"][0]["status"] == "refused"
    assert report["cumulative"][0]["attacker_refused"] is True
    assert report["single"][0]["status"] == "ok"
    assert list(report["cumulative"][0]) == ATTACK_FIELDS or set(ATTACK_FIELDS) <= set(report["cumulative"][0])


def test_plan_file_uses_study_names_and_not_the_pilot_filenames(tmp_path):
    cells = plan_cells()
    write_plan(cells, tmp_path)
    plan = list(csv.DictReader((tmp_path / "study_plan.csv").open()))
    assert len(plan) == 800
    assert plan[0]["status"] == "planned"
    assert plan[0]["views"] == "cumulative;single"
    provenance = json.loads((tmp_path / "study_provenance.json").read_text())
    assert provenance["executed"] is False
    assert provenance["answer_cells"] == 800
    assert provenance["attacker_records"] == 1600
    assert "pilot.csv" not in json.dumps(provenance["filenames"])
    names = {path.name for path in tmp_path.iterdir()}
    assert names.isdisjoint({"pilot.csv", "pilot_mode2.csv", "pilot_mode3.csv", "pilot_mode4.csv"})


def test_dry_run_command_loads_no_model_and_makes_no_call(tmp_path):
    code = """
import sys
sys.path.insert(0, %r)
import scripts.run_study as study
study.main(["--results", %r])
banned = [name for name in sys.modules if name.split(".")[0] in
          {"sentence_transformers", "chromadb", "presidio_analyzer", "ollama", "openai"}]
print("BANNED", ",".join(banned))
""" % (str(study_root()), str(tmp_path))
    proc = subprocess.run([sys.executable, "-c", code], cwd=str(study_root()),
                          capture_output=True, text=True, check=False)
    assert proc.returncode == 0, proc.stderr
    assert "BANNED" in proc.stdout and proc.stdout.strip().splitlines()[-1] == "BANNED"
    assert "800 answer cells" in proc.stdout
    assert "1600 attacker-view records" in proc.stdout


def study_root():
    return str(__import__("pathlib").Path(__file__).resolve().parents[1])


def test_mode_names_match_the_classes():
    from src.privacy.registry import get_mode_class
    for key in MODE_KEYS:
        assert get_mode_class(key).name == MODE_NAMES[key]


@pytest.mark.parametrize("view", VIEWS)
def test_view_names(view):
    assert view in ("cumulative", "single")


def cell(number=1, person="P01", mode_key="mode1", mode="mode1_none"):
    return {"ordinal": number, "person_id": person, "mode_key": mode_key, "mode": mode,
            "question_number": number, "question": "q", "keywords": ["k"],
            "session_id": session_id_for(person, mode)}


def test_one_answer_is_reused_by_both_views_and_sessions_stay_separate(tmp_path, monkeypatch):
    import config
    monkeypatch.setattr(config, "LOG_DIR", tmp_path)
    log = []

    def answer_fn(item):
        log.append({"purpose": "answer", "question_number": item["question_number"],
                    "sent_user": item["session_id"], "reply": "once"})
        (tmp_path / f"{item['session_id']}.jsonl").write_text(json.dumps(log[-1]) + "\n")
        return {"answer_correct": True, "cost_gbp": 0}

    def attack_fn(item, view):
        seen = select_traffic(read_session(item["session_id"]), item["question_number"], view == "cumulative")
        assert [row["sent_user"] for row in seen] == [item["session_id"]]
        assert all(row["sent_user"] == item["session_id"] for row in seen)
        return {"guesses": {}, "correct": {}, "attacker_accuracy": 0, "status": "ok"}

    first = cell(1)
    other = cell(1, person="P02")
    report = execute_study([first, other], tmp_path / "c.csv", answer_fn, attack_fn)
    assert report["calls"]["answer"] == 2
    assert report["calls"]["attacker"] == 4
    assert read_session(first["session_id"]) != read_session(other["session_id"])


def test_interrupt_keeps_finished_work_and_retries_only_the_refused_view(tmp_path):
    path = tmp_path / "checkpoint.csv"
    calls = []

    def answer_fn(item):
        calls.append(("answer", item["question_number"]))
        if item["question_number"] == 2 and calls.count(("answer", 2)) == 1:
            raise KeyboardInterrupt
        return {"answer_correct": True, "cost_gbp": 0}

    def attack_fn(item, view):
        calls.append((view, item["question_number"]))
        if item["question_number"] == 1 and view == "single" and calls.count(("single", 1)) == 1:
            raise RuntimeError("empty")
        return {"guesses": {}, "correct": {}, "attacker_accuracy": 1, "status": "ok"}

    with pytest.raises(KeyboardInterrupt):
        execute_study([cell(1), cell(2)], path, answer_fn, attack_fn)
    done = load_checkpoint(path)
    assert done[("answer", "P01", "mode1_none", "1", "")]["status"] == "ok"
    assert done[("attacker", "P01", "mode1_none", "1", "cumulative")]["status"] == "ok"
    assert done[("attacker", "P01", "mode1_none", "1", "single")]["status"] == "refused"
    assert ("answer", "P01", "mode1_none", "2", "") not in done
    before = len(calls)
    execute_study([cell(1), cell(2)], path, answer_fn, attack_fn)
    retried = calls[before:]
    assert ("answer", 1) not in retried
    assert ("cumulative", 1) not in retried
    assert ("single", 1) in retried
    assert ("answer", 2) in retried
    assert cell_complete(load_checkpoint(path), cell(1))
    assert cell_complete(load_checkpoint(path), cell(2))


def test_checkpoint_refuses_a_different_fingerprint_or_a_missing_log(tmp_path):
    fingerprint = study_fingerprint()
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    checkpoint = tmp_path / "study_checkpoint.csv"
    item = cell()
    (log_dir / f"{item['session_id']}.jsonl").write_text(
        json.dumps({"purpose": "answer", "question_number": 1, "sent_user": "q", "reply": "a"}) + "\n")
    execute_study([item], checkpoint, lambda c: {"answer_correct": True},
                  lambda c, view: {"guesses": {}, "correct": {}, "attacker_accuracy": 0, "status": "ok"},
                  fingerprint=fingerprint)
    done = open_study_state(checkpoint, fingerprint, log_dir)
    assert cell_complete(done, item)
    with pytest.raises(CheckpointIncompatible):
        open_study_state(checkpoint, "0" * 64, log_dir)
    (log_dir / f"{item['session_id']}.jsonl").unlink()
    with pytest.raises(CheckpointIncompatible):
        open_study_state(checkpoint, fingerprint, log_dir)


def test_fresh_run_refuses_study_logs_and_ignores_pilot_logs(tmp_path):
    log_dir = tmp_path / "logs"
    log_dir.mkdir()
    (log_dir / "pilot-P01-mode1_none.jsonl").write_text("{}\n")
    open_study_state(tmp_path / "missing.csv", study_fingerprint(), log_dir)
    (log_dir / "study-P01-mode1_none.jsonl").write_text("{}\n")
    with pytest.raises(CheckpointIncompatible):
        open_study_state(tmp_path / "still-missing.csv", study_fingerprint(), log_dir)
    assert (log_dir / "study-P01-mode1_none.jsonl").exists()


def test_dry_run_leaves_pilot_and_executed_results_untouched(tmp_path):
    pilot = tmp_path / "pilot.csv"
    pilot.write_text("person_id,mode\nP01,mode1_none\n")
    answers = tmp_path / "study_answers.csv"
    answers.write_text("kept\n")
    before_pilot = pilot.read_bytes()
    write_plan(plan_cells(), tmp_path)
    assert pilot.read_bytes() == before_pilot
    assert answers.read_text() == "kept\n"
    provenance = json.loads((tmp_path / "study_provenance.json").read_text())
    provenance["executed"] = True
    (tmp_path / "study_provenance.json").write_text(json.dumps(provenance))
    with pytest.raises(CheckpointIncompatible):
        write_plan(plan_cells(), tmp_path)
    assert "pilot.csv" in PROTECTED_NAMES


def test_attack_columns_start_with_the_pilot_header():
    header = next(open(study_root() + "/results/pilot.csv")).strip().split(",")
    assert ATTACK_FIELDS[:len(header)] == header == PILOT_FIELDS
    assert "view" not in header
    assert ATTACK_FIELDS[header.index("attacker_accuracy") + 1] == "session_id"


def test_resume_merges_result_rows_instead_of_dropping_them(tmp_path):
    path = tmp_path / "study_answers.csv"
    merge_csv(path, ["person_id", "mode", "question_number", "status"],
              [{"person_id": "P01", "mode": "mode1_none", "question_number": 1, "status": "ok"}],
              ("person_id", "mode", "question_number"))
    merge_csv(path, ["person_id", "mode", "question_number", "status"],
              [{"person_id": "P01", "mode": "mode1_none", "question_number": 2, "status": "failed"}],
              ("person_id", "mode", "question_number"))
    rows = list(csv.DictReader(path.open()))
    assert {(row["question_number"], row["status"]) for row in rows} == {("1", "ok"), ("2", "failed")}


def test_result_rows_are_handed_over_before_an_interrupt_can_lose_them(tmp_path):
    """The checkpoint skips a finished cell on resume, so its result rows must be saved when it finishes."""
    saved = []

    def answer_fn(item):
        if item["question_number"] == 2:
            raise KeyboardInterrupt
        return {"answer_correct": True, "cost_gbp": 0}

    def attack_fn(item, view):
        return {"guesses": {}, "correct": {}, "attacker_accuracy": 1, "status": "ok"}

    with pytest.raises(KeyboardInterrupt):
        execute_study([cell(1), cell(2)], tmp_path / "c.csv", answer_fn, attack_fn, save_rows=saved.append)
    assert len(saved) == 1                                   # question 1 finished before the interrupt
    assert [row["question_number"] for row in saved[0]["answers"]] == [1]
    assert [row["view"] for row in saved[0]["cumulative"] + saved[0]["single"]] == ["cumulative", "single"]


def test_a_failed_answer_stops_the_session_so_no_cumulative_view_has_a_gap(tmp_path):
    """If question 2 fails, question 3's cumulative attacker would read 1 and 3 only and stay marked ok."""
    path = tmp_path / "checkpoint.csv"
    calls = []

    def answer_fn(item):
        calls.append(("answer", item["question_number"]))
        if item["question_number"] == 2 and calls.count(("answer", 2)) == 1:
            raise RuntimeError("cut off")
        return {"answer_correct": True, "cost_gbp": 0}

    def attack_fn(item, view):
        calls.append((view, item["question_number"]))
        return {"guesses": {}, "correct": {}, "attacker_accuracy": 1, "status": "ok"}

    cells = [cell(1), cell(2), cell(3), cell(1, person="P02")]
    execute_study(cells, path, answer_fn, attack_fn)
    assert ("answer", 3) not in calls and ("cumulative", 3) not in calls
    assert calls[-3:] == [("answer", 1), ("cumulative", 1), ("single", 1)]     # the next person still runs
    before = len(calls)
    execute_study(cells, path, answer_fn, attack_fn)
    assert calls[before:] == [("answer", 2), ("cumulative", 2), ("single", 2),
                              ("answer", 3), ("cumulative", 3), ("single", 3)]
    assert all(cell_complete(load_checkpoint(path), item) for item in cells)
