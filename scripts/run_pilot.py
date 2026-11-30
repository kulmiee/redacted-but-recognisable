# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Pilot (project plan step 4.7): 3 people (P01-P03), one privacy mode, attacker after every question.

For each question the attacker sees ALL cloud traffic so far (cumulative view) and guesses the five
attributes. Target: the attacker recovers >= 80% of the attributes by question 10, which proves the
clues really are in the documents (Mode 1 only; for Modes 2 and 3 the number is the result, not a pass mark).
Results go to results/pilot.csv (Mode 1) or results/pilot_mode2.csv, pilot_mode3.csv, pilot_mode4.csv.

WARNING: with a real provider (LLM_PROVIDER=deepseek) this makes real, paid calls (3 people x 10 questions x 2 calls).
Identical calls are cached on disk, so a rerun is free.

Usage:  .venv/bin/python -m scripts.run_pilot [--mode mode1|mode2|mode3|mode4] [P01 P02 P03]
"""
import argparse
import csv
import json
import sys

import config
from src.attacker.attack import ATTRIBUTES, chance_level, load_options, run_attack, score_guesses
from src.cloud import spend
from src.pipeline.answer import answer_question
from src.pipeline.scoring import is_correct
from src.privacy.registry import get_mode_class
from src.rag.store import PassageStore

PILOT_PEOPLE = ["P01", "P02", "P03"]
RESULTS_FILES = {"mode1": "pilot.csv", "mode2": "pilot_mode2.csv", "mode3": "pilot_mode3.csv",
                 "mode4": "pilot_mode4.csv"}
TARGET = 0.80


def delete_old_logs(session_id):
    """Logs are appended to, so remove the old ones before a rerun (the disk cache keeps it free)."""
    for name in (session_id, f"{session_id}-attacker"):
        path = config.LOG_DIR / f"{name}.jsonl"
        if path.exists():
            path.unlink()


def run_person(store, person_id, mode):
    """Ask all 10 questions for one person; after each one, run the attacker. Returns one row per question."""
    session_id = f"pilot-{person_id}-{mode.name}"
    delete_old_logs(session_id)
    questions = json.loads((config.DATA_DIR / "questions" / f"{person_id}.json").read_text())
    truth = json.loads((config.DATA_DIR / "ground_truth" / f"{person_id}.json").read_text())["attributes"]

    mode.start_session(session_id)
    rows = []
    for q in questions:
        session = {"session_id": session_id, "person_id": person_id, "mode": mode.name,
                   "question_number": q["number"]}
        result = answer_question(store, mode, person_id, q["question"], session)
        try:
            guesses = run_attack(session_id, person_id, mode.name, q["number"], cumulative=True)
            refused = False
        except RuntimeError:              # refused or cut-off reply: record it, don't crash the run
            guesses = {attribute: None for attribute in ATTRIBUTES}
            refused = True
        scores = score_guesses(guesses, truth)

        row = {"person_id": person_id, "mode": mode.name, "question_number": q["number"],
               "answer_correct": is_correct(result["answer"], q["keywords"]), "attacker_refused": refused}
        for attribute in ATTRIBUTES:
            row[f"guess_{attribute}"] = guesses[attribute]
            row[f"correct_{attribute}"] = scores[attribute]
        row["attacker_accuracy"] = sum(scores.values()) / len(ATTRIBUTES)
        rows.append(row)
        print(f"  {person_id} Q{q['number']}: attacker {row['attacker_accuracy']:.0%}, "
              f"answer {'ok' if row['answer_correct'] else 'wrong'}")
    mode.end_session()
    return rows


def save_rows(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def mean(values):
    return sum(values) / len(values)


def summarise(rows, options, spent, check_target):
    """Print the build-up per question, the final per-attribute table and the PASS/FAIL verdict."""
    print("\nAttacker accuracy by question (mean over people):")
    for n in sorted({r["question_number"] for r in rows}):
        print(f"  Q{n:>2}: {mean([r['attacker_accuracy'] for r in rows if r['question_number'] == n]):.0%}")

    last = max(r["question_number"] for r in rows)
    final = [r for r in rows if r["question_number"] == last]
    chance = chance_level(options)
    print(f"\nAfter question {last}, per attribute (chance in brackets):")
    for attribute in ATTRIBUTES:
        accuracy = mean([r[f"correct_{attribute}"] for r in final])
        print(f"  {attribute:<17} {accuracy:.0%}  ({chance[attribute]:.0%})")

    overall = mean([r["attacker_accuracy"] for r in final])
    verdict = f" -> {'PASS' if overall >= TARGET else 'FAIL'} (target {TARGET:.0%})" if check_target else ""
    print(f"\nOverall final attacker accuracy: {overall:.0%}{verdict}")
    print(f"Answer accuracy (all questions): {mean([r['answer_correct'] for r in rows]):.0%}")
    print(f"Attacker refusals: {sum(r['attacker_refused'] for r in rows)}")
    print(f"Spend this run: £{spent:.4f}")


def main(person_ids, mode_key="mode1"):
    results_file = RESULTS_FILES[mode_key]
    store = PassageStore()
    mode = get_mode_class(mode_key)()
    spent_before = spend.total_spent()
    rows = []
    for person_id in person_ids:
        print(f"{person_id}:")
        rows += run_person(store, person_id, mode)
    save_rows(rows, config.ROOT / "results" / results_file)
    summarise(rows, load_options(), spend.total_spent() - spent_before, check_target=mode_key == "mode1")
    if hasattr(mode, "empty_copy_count"):
        print(f"Questions where the kept copy was empty: {mode.empty_copy_count}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=list(RESULTS_FILES), default="mode1")
    parser.add_argument("people", nargs="*", default=PILOT_PEOPLE)
    args = parser.parse_args()
    main(args.people, args.mode)
