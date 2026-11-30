# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Spec tests for src/analysis/per_person.py (project plan step 6.4). Run just these with:

    .venv/bin/pytest tests/test_per_person.py -v

Group 1 uses tiny hand-made tables (2 people, 3 questions) whose right answers you can check on paper.
The rows are deliberately SHUFFLED, and one session's last answer is lower than its best, so
"take the last row" or "take the maximum" will fail where "take the highest question_number" passes.
Group 2 runs on the real committed study CSVs (free: no cloud call).
"""
import shutil
from pathlib import Path

import pandas as pd
import pytest

from src.analysis.per_person import (MODES, SCORE_COLUMNS, check_complete, final_question_score, load_results,
                                     main, mean_over_questions, per_person_scores, to_wide)

M1, M2 = MODES[0], MODES[1]


def make_table(values, column):
    """Build a study-shaped table from {(person_id, mode): [value at Q1, Q2, Q3, ...]}, rows shuffled."""
    rows = []
    for (person, mode), per_question in values.items():
        for number, value in enumerate(per_question, start=1):
            rows.append({"person_id": person, "mode": mode, "question_number": number,
                         column: value, "status": "ok"})
    return pd.DataFrame(rows).sample(frac=1, random_state=0).reset_index(drop=True)


# Cumulative view. P02/M2 peaks at Q2 (0.4) and ends lower (0.2): the final score is 0.2.
CUMULATIVE = {("P01", M1): [0.6, 0.8, 1.0], ("P01", M2): [0.4, 0.4, 0.6],
              ("P02", M1): [0.2, 0.6, 0.8], ("P02", M2): [0.0, 0.4, 0.2]}
SINGLE = {("P01", M1): [0.6, 0.6, 0.4], ("P01", M2): [0.4, 0.2, 0.2],
          ("P02", M1): [0.2, 0.4, 0.6], ("P02", M2): [0.0, 0.2, 0.0]}
ANSWERS = {("P01", M1): [True, True, True], ("P01", M2): [True, False, True],
           ("P02", M1): [True, True, False], ("P02", M2): [False, False, False]}

# Expected results, in person_id then mode order.
EXPECTED_KEYS = [("P01", M1), ("P01", M2), ("P02", M1), ("P02", M2)]
EXPECTED_FINAL = [1.0, 0.6, 0.8, 0.2]
EXPECTED_MEAN_CUMULATIVE = [0.8, 1.4 / 3, 1.6 / 3, 0.2]
EXPECTED_MEAN_SINGLE = [1.6 / 3, 0.8 / 3, 0.4, 0.2 / 3]
EXPECTED_ANSWER_ACCURACY = [1.0, 2 / 3, 2 / 3, 0.0]


@pytest.fixture
def cumulative():
    return make_table(CUMULATIVE, "attacker_accuracy")


@pytest.fixture
def single():
    return make_table(SINGLE, "attacker_accuracy")


@pytest.fixture
def answers():
    return make_table(ANSWERS, "answer_correct")


def keys_of(df):
    return list(zip(df["person_id"], df["mode"]))


# ---------- Group 1: hand-made tables ----------

# final_question_score

def test_final_score_takes_the_highest_question_number_not_the_last_row_or_the_max(cumulative):
    result = final_question_score(cumulative)
    assert list(result.columns) == ["person_id", "mode", "attacker_final"]
    assert keys_of(result) == EXPECTED_KEYS
    assert result["attacker_final"].tolist() == pytest.approx(EXPECTED_FINAL)


def test_final_score_has_a_fresh_index_and_custom_name(cumulative):
    result = final_question_score(cumulative, new_name="end_score")
    assert list(result.columns) == ["person_id", "mode", "end_score"]
    assert list(result.index) == [0, 1, 2, 3]


# mean_over_questions

def test_mean_over_questions_on_attacker_accuracy(cumulative):
    result = mean_over_questions(cumulative, "attacker_accuracy", "attacker_mean_cumulative")
    assert list(result.columns) == ["person_id", "mode", "attacker_mean_cumulative"]
    assert keys_of(result) == EXPECTED_KEYS
    assert result["attacker_mean_cumulative"].tolist() == pytest.approx(EXPECTED_MEAN_CUMULATIVE)
    assert list(result.index) == [0, 1, 2, 3]


def test_mean_over_questions_counts_true_as_one(answers):
    result = mean_over_questions(answers, "answer_correct", "answer_accuracy")
    assert result["answer_accuracy"].dtype == float
    assert result["answer_accuracy"].tolist() == pytest.approx(EXPECTED_ANSWER_ACCURACY)


def test_mean_over_questions_does_not_change_its_input(cumulative):
    before = cumulative.copy()
    mean_over_questions(cumulative, "attacker_accuracy", "x")
    pd.testing.assert_frame_equal(cumulative, before)


# per_person_scores

def test_per_person_scores_combines_all_four_scores(answers, cumulative, single):
    scores = per_person_scores(answers, cumulative, single)
    assert list(scores.columns) == SCORE_COLUMNS
    assert keys_of(scores) == EXPECTED_KEYS
    assert list(scores.index) == [0, 1, 2, 3]
    assert scores["attacker_final"].tolist() == pytest.approx(EXPECTED_FINAL)
    assert scores["attacker_mean_cumulative"].tolist() == pytest.approx(EXPECTED_MEAN_CUMULATIVE)
    assert scores["attacker_mean_single"].tolist() == pytest.approx(EXPECTED_MEAN_SINGLE)
    assert scores["answer_accuracy"].tolist() == pytest.approx(EXPECTED_ANSWER_ACCURACY)


# to_wide

def test_to_wide_has_one_row_per_person_and_one_column_per_mode(answers, cumulative, single):
    scores = per_person_scores(answers, cumulative, single)
    # Add the two missing modes so all four MODES are present.
    extra = scores.copy()
    extra["mode"] = extra["mode"].map({M1: MODES[2], M2: MODES[3]})
    wide = to_wide(pd.concat([scores, extra], ignore_index=True), "attacker_final")
    assert list(wide.index) == ["P01", "P02"]
    assert list(wide.columns) == MODES
    assert wide.loc["P02", M2] == pytest.approx(0.2)
    assert wide.loc["P01", MODES[2]] == pytest.approx(1.0)


# check_complete (2 people x 4 modes x 3 questions)

def complete_table():
    values = {(person, mode): [0.0, 0.0, 0.0] for person in ["P01", "P02"] for mode in MODES}
    return make_table(values, "attacker_accuracy")


def test_check_complete_accepts_a_complete_table():
    assert check_complete(complete_table(), n_people=2, n_questions=3) is None


def test_check_complete_rejects_a_missing_row():
    with pytest.raises(ValueError):
        check_complete(complete_table().iloc[1:], n_people=2, n_questions=3)


def test_check_complete_rejects_a_duplicated_row():
    table = complete_table()
    with pytest.raises(ValueError):
        check_complete(pd.concat([table, table.iloc[[0]]], ignore_index=True), n_people=2, n_questions=3)


def test_check_complete_rejects_a_failed_row():
    table = complete_table()
    table.loc[0, "status"] = "error"
    with pytest.raises(ValueError):
        check_complete(table, n_people=2, n_questions=3)


def test_check_complete_rejects_a_missing_mode():
    table = complete_table()
    with pytest.raises(ValueError):
        check_complete(table[table["mode"] != MODES[3]], n_people=2, n_questions=3)


def test_check_complete_rejects_the_wrong_number_of_people():
    with pytest.raises(ValueError):
        check_complete(complete_table(), n_people=3, n_questions=3)


def test_check_complete_rejects_a_question_number_out_of_range():
    table = complete_table()
    table.loc[table["question_number"] == 3, "question_number"] = 4  # questions 1, 2, 4 instead of 1, 2, 3
    with pytest.raises(ValueError):
        check_complete(table, n_people=2, n_questions=3)


# ---------- Group 2: the real study CSVs (free) ----------

RESULTS = Path("results")
needs_results = pytest.mark.skipif(not (RESULTS / "study_answers.csv").exists(), reason="study CSVs not present")


@needs_results
def test_real_study_tables_load_and_are_complete():
    answers, cumulative, single = load_results(RESULTS)
    for table in (answers, cumulative, single):
        assert len(table) == 800
        check_complete(table)


@needs_results
def test_real_per_person_scores_shape_and_range():
    scores = per_person_scores(*load_results(RESULTS))
    assert list(scores.columns) == SCORE_COLUMNS
    assert len(scores) == 80
    assert scores[SCORE_COLUMNS[2:]].notna().all().all()
    assert scores[SCORE_COLUMNS[2:]].ge(0).all().all() and scores[SCORE_COLUMNS[2:]].le(1).all().all()
    # P01 in Mode 1: the attacker had all five attributes right after question 10.
    p01 = scores[(scores["person_id"] == "P01") & (scores["mode"] == "mode1_none")]
    assert p01["attacker_final"].item() == pytest.approx(1.0)


@needs_results
def test_real_wide_table_is_20_people_by_4_modes():
    wide = to_wide(per_person_scores(*load_results(RESULTS)), "attacker_final")
    assert wide.shape == (20, 4)
    assert list(wide.columns) == MODES
    assert wide.notna().all().all()


@needs_results
def test_main_writes_per_person_scores_csv(tmp_path):
    for name in ("study_answers.csv", "study_attacker_cumulative.csv", "study_attacker_single.csv"):
        shutil.copy(RESULTS / name, tmp_path / name)
    main(tmp_path)
    written = pd.read_csv(tmp_path / "per_person_scores.csv")
    assert list(written.columns) == SCORE_COLUMNS
    assert len(written) == 80
