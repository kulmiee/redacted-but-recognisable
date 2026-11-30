# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Step 6.4: per-person scores by mode.

The study has 800 rows per file (20 people x 4 modes x 10 questions). Those rows are NOT independent:
the 10 questions of one person in one mode share the same documents and the same attacker session, and
the 4 modes of one person share the same planted clues. So the statistics treat the PERSON as the unit:

    800 rows  ->  one score per person per mode (80 rows)  ->  wide table, 20 rows x 4 mode columns

The wide table is what the Friedman test (6.5) and the Wilcoxon signed-rank tests (6.6) need: each row
is one person measured under all four modes (paired data), and both tests compare those pairs without
assuming the scores are normally distributed (scores are fractions of 5 attributes / 10 answers, so they
are lumpy and bounded at 0 and 1).

Inputs (results/, written by scripts/run_study.py):
    study_answers.csv              one row per question: answer_correct (True/False)
    study_attacker_cumulative.csv  attacker saw ALL traffic up to and including question N
    study_attacker_single.csv      attacker saw ONLY the traffic of question N
Both attacker files have attacker_accuracy = share of the 5 attributes guessed right (0.0, 0.2, ... 1.0).

Output: results/per_person_scores.csv with columns SCORE_COLUMNS (one row per person x mode).

Run:   .venv/bin/python -m src.analysis.per_person
Test:  .venv/bin/pytest tests/test_per_person.py -v
"""
from pathlib import Path

import pandas as pd

RESULTS_DIR = Path("results")
ANSWERS_FILE = "study_answers.csv"
CUMULATIVE_FILE = "study_attacker_cumulative.csv"
SINGLE_FILE = "study_attacker_single.csv"
OUTPUT_FILE = "per_person_scores.csv"

MODES = ["mode1_none", "mode2_masking", "mode3_substitution", "mode4_minimisation"]
N_PEOPLE = 20
N_QUESTIONS = 10
KEYS = ["person_id", "mode"]

# The columns of the final table, in this order.
SCORE_COLUMNS = [
    "person_id",
    "mode",
    "attacker_final",            # cumulative view at the LAST question (Q10): what the attacker knows at the end (H1, H3)
    "attacker_mean_cumulative",  # mean of the cumulative view over Q1..Q10: how early the attacker knew it
    "attacker_mean_single",      # mean of the single-question view: how much ONE question leaks on its own
    "answer_accuracy",           # share of the 10 answers that were correct (H3's 10-point limit)
]


def load_results(results_dir=RESULTS_DIR):
    """Read the three study CSVs.

    Returns (answers, cumulative, single) as three pandas DataFrames, in that order.
    """
    folder = Path(results_dir)
    answers = pd.read_csv(folder / ANSWERS_FILE)
    cumulative = pd.read_csv(folder / CUMULATIVE_FILE)
    single = pd.read_csv(folder / SINGLE_FILE)
    return answers, cumulative, single


def check_complete(df, n_people=N_PEOPLE, n_questions=N_QUESTIONS):
    """Raise ValueError if the study table is not complete and clean; return None if it is.

    Complete means:
      - every row has status 'ok'
      - exactly n_people distinct person_id values
      - the mode column holds exactly the four MODES
      - exactly one row for every (person_id, mode, question_number), questions 1..n_questions
    Why: a missing or failed row would silently change a person's mean, and the paired tests need
    every person in every mode.
    """
    if (df["status"] != "ok").any():
        raise ValueError("some rows did not finish with status 'ok'")
    if df["person_id"].nunique() != n_people:
        raise ValueError(f"expected {n_people} people, found {df['person_id'].nunique()}")
    if set(df["mode"]) != set(MODES):
        raise ValueError(f"expected modes {MODES}, found {sorted(set(df['mode']))}")
    if not df["question_number"].between(1, n_questions).all():
        raise ValueError(f"a question number is outside 1..{n_questions}")
    if df.duplicated(subset=KEYS + ["question_number"]).any():
        raise ValueError("a (person, mode, question) appears more than once")
    # With no duplicates and every value in range, the right row count means nothing is missing.
    expected_rows = n_people * len(MODES) * n_questions
    if len(df) != expected_rows:
        raise ValueError(f"expected {expected_rows} rows, found {len(df)}")


def final_question_score(cumulative, value_column="attacker_accuracy", new_name="attacker_final"):
    """For each (person_id, mode), the value at that person's LAST question (highest question_number).

    Returns a DataFrame with columns ["person_id", "mode", new_name], one row per person x mode,
    sorted by person_id then mode, with a fresh 0..n-1 index.
    Use the highest question_number in the data, do not hard-code 10 (the tests use 3 questions).
    """
    # Put each session's questions in order, then keep the last row of every (person, mode) group.
    ordered = cumulative.sort_values(KEYS + ["question_number"])
    last_rows = ordered.groupby(KEYS).tail(1)
    result = last_rows[KEYS + [value_column]].rename(columns={value_column: new_name})
    return result.sort_values(KEYS).reset_index(drop=True)


def mean_over_questions(df, value_column, new_name):
    """For each (person_id, mode), the mean of value_column over all that person's questions.

    Works for attacker_accuracy (0.0-1.0) and for answer_correct (True/False: True counts as 1).
    Returns a DataFrame with columns ["person_id", "mode", new_name] as float, sorted by person_id then
    mode, with a fresh 0..n-1 index.
    """
    # groupby(...).mean() works on a copy; .astype(float) turns True/False means into plain numbers.
    means = df.groupby(KEYS)[value_column].mean().astype(float)
    result = means.rename(new_name).reset_index()
    return result.sort_values(KEYS).reset_index(drop=True)


def per_person_scores(answers, cumulative, single):
    """Combine the pieces into one long table: one row per (person_id, mode), columns SCORE_COLUMNS.

    attacker_final           <- final_question_score(cumulative)
    attacker_mean_cumulative <- mean_over_questions(cumulative, "attacker_accuracy", ...)
    attacker_mean_single     <- mean_over_questions(single, "attacker_accuracy", ...)
    answer_accuracy          <- mean_over_questions(answers, "answer_correct", ...)
    Sorted by person_id then mode, fresh index. Must not gain or lose rows when joining.
    """
    scores = final_question_score(cumulative)
    pieces = [
        mean_over_questions(cumulative, "attacker_accuracy", "attacker_mean_cumulative"),
        mean_over_questions(single, "attacker_accuracy", "attacker_mean_single"),
        mean_over_questions(answers, "answer_correct", "answer_accuracy"),
    ]
    for piece in pieces:
        # validate="one_to_one" makes pandas stop with an error if a key appears twice on either side.
        scores = scores.merge(piece, on=KEYS, how="inner", validate="one_to_one")
    return scores[SCORE_COLUMNS].sort_values(KEYS).reset_index(drop=True)


def to_wide(scores, value_column):
    """Pivot one score column into a people x modes table: index = person_id, columns = MODES (in that order).

    This is the shape 6.5 and 6.6 use, e.g. friedmanchisquare(*[wide[m] for m in MODES]).
    """
    wide = scores.pivot(index="person_id", columns="mode", values=value_column)
    return wide[MODES]


def main(results_dir=RESULTS_DIR):
    """Load, check all three tables, build the scores, write results_dir / OUTPUT_FILE (no index column),
    and print a summary.

    Suggested summary: the mean of each score column per mode.
    Free to run: it reads CSVs only, no cloud call.
    """
    answers, cumulative, single = load_results(results_dir)
    for table in (answers, cumulative, single):
        check_complete(table)
    scores = per_person_scores(answers, cumulative, single)
    output_path = Path(results_dir) / OUTPUT_FILE
    scores.to_csv(output_path, index=False)
    print(f"Wrote {len(scores)} rows to {output_path}")
    print("Mean of the per-person scores, by mode:")
    print(scores.groupby("mode")[SCORE_COLUMNS[2:]].mean().round(3).to_string())


if __name__ == "__main__":
    main()
