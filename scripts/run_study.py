# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Full study plan (project plan step 6.1 and 6.2).

20 people x 10 questions x 4 modes = 800 answer cells. Each cell is one cloud answer.
The cumulative attacker view and the single-question attacker view both read that same
answer log. They are not a second answer call.

Default (no flag) is a dry run: read the question files, write the plan, print the counts.
It does not construct the vector store, call Ollama, or call the cloud.

    .venv/bin/python -m scripts.run_study

Opt in to real calls with --execute. That can spend money and, for Mode 4, calls local Ollama.
This task does not pass --execute.

    .venv/bin/python -m scripts.run_study --execute
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import config

MODE_KEYS = ("mode1", "mode2", "mode3", "mode4")
# Class names from src/privacy. Hard-coded so a dry run does not import Presidio or Ollama.
MODE_NAMES = {
    "mode1": "mode1_none",
    "mode2": "mode2_masking",
    "mode3": "mode3_substitution",
    "mode4": "mode4_minimisation",
}
# Mode 3's swap table depends on the order values are first seen. Replaying prepare()
# rebuilds it without a new cloud call. Modes 1, 2 and 4 do not keep that table.
STATEFUL_MODES = {"mode3"}
VIEWS = ("cumulative", "single")
PEOPLE = tuple(f"P{n:02d}" for n in range(1, 21))

PLAN_NAME = "study_plan.csv"
PROVENANCE_NAME = "study_provenance.json"
CHECKPOINT_NAME = "study_checkpoint.csv"
ANSWER_NAME = "study_answers.csv"
CUMULATIVE_NAME = "study_attacker_cumulative.csv"
SINGLE_NAME = "study_attacker_single.csv"

ANSWER_FIELDS = [
    "person_id", "mode", "mode_key", "question_number", "session_id", "record_kind",
    "answer_correct", "status", "input_tokens", "output_tokens", "cost_gbp", "error",
]
ATTACK_FIELDS = [
    "person_id", "mode", "question_number", "answer_correct", "attacker_refused",
    "guess_age_band", "correct_age_band", "guess_occupation", "correct_occupation",
    "guess_town", "correct_town", "guess_health_condition", "correct_health_condition",
    "guess_income_band", "correct_income_band", "attacker_accuracy",
    "session_id", "mode_key", "view", "record_kind", "status",
    "input_tokens", "output_tokens", "cost_gbp", "error",
]
PLAN_FIELDS = [
    "ordinal", "person_id", "mode", "mode_key", "question_number", "session_id", "views", "status",
]
# Same columns as results/pilot.csv, in that order. View files add columns after these.
PILOT_FIELDS = ATTACK_FIELDS[:16]
PROTECTED_NAMES = (
    "pilot.csv", "pilot_mode2.csv", "pilot_mode3.csv", "pilot_mode4.csv",
    "pilot_output.txt", "pilot_mode2_output.txt", "pilot_mode3_output.txt",
    ANSWER_NAME, CUMULATIVE_NAME, SINGLE_NAME, CHECKPOINT_NAME,
)


class CheckpointIncompatible(RuntimeError):
    """Raised instead of reusing rows that do not belong to this study."""


def session_id_for(person_id, mode_name):
    """One session per person and mode. The 'study-' prefix does not collide with pilot logs."""
    return f"study-{person_id}-{mode_name}"


def study_fingerprint():
    """Identity of the scientific inputs. A checkpoint is reused only when this matches.

    Hashes the cloud and local model names, efforts, retrieval settings, the answer and attacker
    system prompts, the Mode 4 system prompt, and the question, ground-truth, and option files.
    It does not hash the Chroma index, installed package versions, or the API key.
    """
    from src.attacker.attack import build_attacker_prompt
    from src.pipeline.answer import ANSWER_SYSTEM
    from src.privacy.mode4_minimisation import MINIMISER_SYSTEM_PROMPT

    attacker_system, _ = build_attacker_prompt([], {})
    digest = hashlib.sha256()
    identity = "\n".join([
        config.LLM_PROVIDER, config.LLM_MODEL, config.LLM_EFFORT, config.ATTACKER_EFFORT,
        str(config.MAX_OUTPUT_TOKENS), config.EMBEDDING_MODEL, str(config.TOP_K),
        config.OLLAMA_MODEL, config.OLLAMA_URL, ANSWER_SYSTEM, attacker_system,
        MINIMISER_SYSTEM_PROMPT,
    ])
    digest.update(identity.encode())
    for folder in ("questions", "ground_truth"):
        for person_id in PEOPLE:
            digest.update((config.DATA_DIR / folder / f"{person_id}.json").read_bytes())
    digest.update((config.DATA_DIR / "attribute_options.json").read_bytes())
    return digest.hexdigest()


def manifest_path(checkpoint_path):
    path = Path(checkpoint_path)
    return path.with_name(path.stem + ".manifest.json")


def log_has_answer(log_dir, session_id, question_number):
    path = Path(log_dir) / f"{session_id}.jsonl"
    if not path.exists():
        return False
    for line in path.read_text().splitlines():
        if not line.strip():
            continue
        entry = json.loads(line)
        if entry.get("purpose") == "answer" and entry.get("question_number") == question_number:
            return True
    return False


def refuse_existing_study_logs(log_dir):
    """A fresh run has no checkpoint. Leftover study- logs would be read by the cumulative view."""
    log_dir = Path(log_dir)
    if not log_dir.exists():
        return
    found = sorted(path.name for path in log_dir.glob("study-*.jsonl"))
    if found:
        raise CheckpointIncompatible(
            "fresh run refused: " + ", ".join(found) + " already in the traffic log. "
            "The cumulative view would read those lines. They were not deleted. "
            "Resume with the matching checkpoint, or move the study- logs aside. "
            "pilot- logs use another prefix and are not read.")


def open_study_state(checkpoint_path, fingerprint, log_dir):
    """Fresh run or resume. Mismatched fingerprint or a missing answer log is a refusal."""
    path = Path(checkpoint_path)
    man_path = manifest_path(path)
    if path.exists() or man_path.exists():
        if not path.exists() or not man_path.exists():
            raise CheckpointIncompatible(
                "checkpoint and manifest must exist together; refusing a partial checkpoint")
        stored = json.loads(man_path.read_text())
        if stored.get("fingerprint") != fingerprint:
            raise CheckpointIncompatible(
                "checkpoint fingerprint does not match this model, prompts, dataset, or config; "
                "refusing to reuse those rows")
        done = load_checkpoint(path)
        for row in done.values():
            if row["record_kind"] != "answer" or row["status"] != "ok":
                continue
            session = session_id_for(row["person_id"], row["mode"])
            if not log_has_answer(log_dir, session, int(row["question_number"])):
                raise CheckpointIncompatible(
                    f"{session} Q{row['question_number']} is ok in the checkpoint but missing from its study log")
        return done
    refuse_existing_study_logs(log_dir)
    return {}


def write_manifest(checkpoint_path, fingerprint):
    path = manifest_path(checkpoint_path)
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "fingerprint": fingerprint,
        "fresh": "no checkpoint and no study-*.jsonl; pilot- logs are not read",
        "resume": "status ok is reused only while this fingerprint matches and each completed answer is still in that study log",
    }, indent=2) + "\n")


def load_questions(person_id, questions_dir):
    path = Path(questions_dir) / f"{person_id}.json"
    questions = json.loads(path.read_text())
    questions = sorted(questions, key=lambda q: q["number"])
    numbers = [q["number"] for q in questions]
    if numbers != list(range(1, 11)):
        raise ValueError(f"{person_id} questions are {numbers}, expected 1..10")
    return questions


def plan_cells(questions_dir=None):
    """800 cells in person, mode, question order. Reads JSON only."""
    questions_dir = Path(questions_dir or (config.DATA_DIR / "questions"))
    found = tuple(sorted(p.stem for p in questions_dir.glob("P*.json")))
    if found != PEOPLE:
        raise ValueError(f"expected {PEOPLE}, found {found}")
    cells = []
    ordinal = 0
    for person_id in PEOPLE:
        questions = load_questions(person_id, questions_dir)
        for mode_key in MODE_KEYS:
            mode_name = MODE_NAMES[mode_key]
            session_id = session_id_for(person_id, mode_name)
            for question in questions:
                ordinal += 1
                cells.append({
                    "ordinal": ordinal,
                    "person_id": person_id,
                    "mode_key": mode_key,
                    "mode": mode_name,
                    "question_number": question["number"],
                    "question": question["question"],
                    "keywords": question["keywords"],
                    "session_id": session_id,
                })
    if len(cells) != 800:
        raise ValueError(f"expected 800 cells, got {len(cells)}")
    return cells


def write_csv(path, fieldnames, rows):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def provenance(cells, executed):
    return {
        "study": "full",
        "executed": executed,
        "base": "MR !3 mode4-draft @ 71cd37c5ae527a19bf268f9bd15f2e9235c40492",
        "mode4_draft": "MR !3 only. MR !1 was not merged.",
        "answer_cells": len(cells),
        "attacker_views": list(VIEWS),
        "attacker_records": len(cells) * len(VIEWS),
        "ordering": "person P01-P20, then mode1 mode2 mode3 mode4, then question 1-10",
        "one_answer_per_cell": (
            "Both attacker views read the one answer log for that person, mode and question. "
            "The exposure is the answer call. A second answer call would not be a new exposure."
        ),
        "session_scope": "study-{person}-{mode name}. Cumulative reads only that session. pilot- logs are not read.",
        "fresh_run": "No checkpoint and no study-*.jsonl. Existing study- logs are refused and not deleted.",
        "resume": "A checkpoint is reused only when its fingerprint matches and each completed answer is still in that study log.",
        "fingerprint_omits": "Chroma index bytes and installed package versions are not in the fingerprint.",
        "filenames": {
            "plan": PLAN_NAME,
            "answers": ANSWER_NAME,
            "cumulative": CUMULATIVE_NAME,
            "single": SINGLE_NAME,
            "checkpoint": CHECKPOINT_NAME,
        },
        "not_a_result": executed is False,
    }


def write_plan(cells, results_dir):
    results_dir = Path(results_dir)
    provenance_path = results_dir / PROVENANCE_NAME
    if provenance_path.exists():
        existing = json.loads(provenance_path.read_text())
        if existing.get("executed") is True:
            raise CheckpointIncompatible("dry run will not overwrite an executed study provenance")
    rows = [{
        "ordinal": cell["ordinal"],
        "person_id": cell["person_id"],
        "mode": cell["mode"],
        "mode_key": cell["mode_key"],
        "question_number": cell["question_number"],
        "session_id": cell["session_id"],
        "views": "cumulative;single",
        "status": "planned",
    } for cell in cells]
    write_csv(results_dir / PLAN_NAME, PLAN_FIELDS, rows)
    body = provenance(cells, executed=False)
    body["fingerprint"] = study_fingerprint()
    provenance_path.write_text(json.dumps(body, indent=2) + "\n")
    return rows


def print_plan(cells):
    print(f"Dry run. {len(cells)} answer cells, {len(cells) * 2} attacker-view records.")
    print("No vector store, no Ollama, no cloud.")
    print("Order: person, mode1-mode4, question 1-10. One answer is shared by both views.")
    print("Sessions: study-{person}-{mode name}. Cumulative stays inside that session.")
    by_mode = {key: sum(1 for cell in cells if cell["mode_key"] == key) for key in MODE_KEYS}
    for key in MODE_KEYS:
        print(f"  {key} {MODE_NAMES[key]}: {by_mode[key]} cells")
    print("Opt in to real calls with --execute. That flag was not set.")


def checkpoint_key(row):
    return (row["record_kind"], row["person_id"], row["mode"], str(row["question_number"]), row.get("view") or "")


def load_checkpoint(path):
    path = Path(path)
    if not path.exists():
        return {}
    with open(path, newline="") as handle:
        return {checkpoint_key(row): row for row in csv.DictReader(handle)}


def save_checkpoint(path, rows_by_key):
    fieldnames = ["record_kind", "person_id", "mode", "question_number", "view", "status", "answer_correct"]
    ordered = [rows_by_key[key] for key in sorted(rows_by_key)]
    write_csv(path, fieldnames, ordered)


def mark(rows_by_key, kind, cell, view, status, answer_correct=""):
    row = {
        "record_kind": kind,
        "person_id": cell["person_id"],
        "mode": cell["mode"],
        "question_number": cell["question_number"],
        "view": view or "",
        "status": status,
        "answer_correct": answer_correct,
    }
    rows_by_key[checkpoint_key(row)] = row


def status_of(rows_by_key, kind, cell, view=""):
    row = rows_by_key.get((kind, cell["person_id"], cell["mode"], str(cell["question_number"]), view or ""))
    return row["status"] if row else ""


def cell_complete(rows_by_key, cell):
    if status_of(rows_by_key, "answer", cell) != "ok":
        return False
    return all(status_of(rows_by_key, "attacker", cell, view) == "ok" for view in VIEWS)


def blank_attack(cell, view, status, error=""):
    row = {name: "" for name in ATTACK_FIELDS}
    row.update({
        "person_id": cell["person_id"], "mode": cell["mode"], "mode_key": cell["mode_key"],
        "question_number": cell["question_number"], "session_id": cell["session_id"],
        "view": view, "record_kind": "attacker", "status": status, "error": error,
        "attacker_refused": status == "refused", "answer_correct": "",
    })
    return row


def attack_row(cell, view, outcome, answer_correct):
    row = blank_attack(cell, view, outcome.get("status", "ok"), outcome.get("error", ""))
    row["answer_correct"] = answer_correct
    row["attacker_refused"] = outcome.get("status") == "refused"
    row["attacker_accuracy"] = outcome.get("attacker_accuracy", "")
    row["input_tokens"] = outcome.get("input_tokens", "")
    row["output_tokens"] = outcome.get("output_tokens", "")
    row["cost_gbp"] = outcome.get("cost_gbp", "")
    for attribute in ("age_band", "occupation", "town", "health_condition", "income_band"):
        row[f"guess_{attribute}"] = outcome.get("guesses", {}).get(attribute, "")
        correct = outcome.get("correct", {}).get(attribute, "")
        row[f"correct_{attribute}"] = correct
    return row


def answer_row(cell, status, outcome=None, error=""):
    """One row of study_answers.csv. outcome is what answer_fn returned (nothing for a failed answer)."""
    outcome = outcome or {}
    return {
        "person_id": cell["person_id"], "mode": cell["mode"], "mode_key": cell["mode_key"],
        "question_number": cell["question_number"], "session_id": cell["session_id"],
        "record_kind": "answer", "answer_correct": outcome.get("answer_correct", ""), "status": status,
        "input_tokens": outcome.get("input_tokens", ""), "output_tokens": outcome.get("output_tokens", ""),
        "cost_gbp": outcome.get("cost_gbp", ""), "error": error,
    }


def group_by_session(cells):
    """Split the cells into blocks that share a session (one person in one mode), keeping their order."""
    blocks = []
    for cell in cells:
        if blocks and blocks[-1][0]["session_id"] == cell["session_id"]:
            blocks[-1].append(cell)
        else:
            blocks.append([cell])
    return blocks


def run_cell(cell, done, answer_fn, attack_fn, replay_fn, calls):
    """Do what is still missing for one cell: its answer, then each attacker view. Updates done and calls.

    Returns the new result rows as {"answers": [...], "cumulative": [...], "single": [...]}.
    """
    rows = {"answers": [], "cumulative": [], "single": []}
    if status_of(done, "answer", cell) == "ok":
        if cell["mode_key"] in STATEFUL_MODES and replay_fn is not None:
            replay_fn(cell)
            calls["replay"] += 1
        answer_correct = done[checkpoint_key({**cell, "record_kind": "answer"})].get("answer_correct", "")
    else:
        try:
            outcome = answer_fn(cell)
        except Exception as exc:
            calls["answer"] += 1
            mark(done, "answer", cell, "", "failed")
            rows["answers"].append(answer_row(cell, "failed", error=type(exc).__name__))
            for view in VIEWS:
                mark(done, "attacker", cell, view, "skipped")
                rows[view].append(blank_attack(cell, view, "skipped", "answer failed"))
            return rows
        calls["answer"] += 1
        answer_correct = outcome.get("answer_correct", "")
        mark(done, "answer", cell, "", "ok", answer_correct)
        rows["answers"].append(answer_row(cell, "ok", outcome))

    for view in VIEWS:
        if status_of(done, "attacker", cell, view) == "ok":
            continue
        try:
            outcome = {"status": "ok", **attack_fn(cell, view)}
        except RuntimeError as exc:      # ask_cloud raises this for a refused, cut-off or empty reply
            outcome = {"status": "refused", "error": type(exc).__name__}
        except Exception as exc:         # anything else, such as a network error
            outcome = {"status": "failed", "error": type(exc).__name__}
        calls["attacker"] += 1
        mark(done, "attacker", cell, view, outcome["status"])
        rows[view].append(attack_row(cell, view, outcome, answer_correct))
    return rows


def execute_study(cells, checkpoint_path, answer_fn, attack_fn, replay_fn=None, done=None, fingerprint=None,
                  save_rows=None):
    """Run or resume the study. answer_fn and attack_fn are injected so tests make no calls.

    A cell whose answer and both views are status ok is skipped, so a resume does not repeat a
    paid call. After every cell its result rows are handed to save_rows and then the checkpoint is
    saved, in that order: a cell the checkpoint calls finished always has its rows on disk, so an
    interrupt loses nothing. A failed answer is retried on the next run, and the rest of that
    session waits for it: a later question's cumulative view would otherwise be computed without
    the failed question and never corrected. A refused or failed view is retried; an ok view is
    not. Mode 3 replays prepare() for answers that are already ok, which advances the local swap
    table and does not call the cloud.
    """
    if done is None:
        done = load_checkpoint(checkpoint_path)
    report = {"answers": [], "cumulative": [], "single": [],
              "calls": {"answer": 0, "attacker": 0, "replay": 0}, "checkpoint": done}
    for block in group_by_session(cells):
        if all(cell_complete(done, cell) for cell in block):
            continue
        for cell in block:
            rows = run_cell(cell, done, answer_fn, attack_fn, replay_fn, report["calls"])
            for name, new_rows in rows.items():
                report[name] += new_rows
            if save_rows is not None:
                save_rows(rows)
            if fingerprint is not None:
                write_manifest(checkpoint_path, fingerprint)
            save_checkpoint(checkpoint_path, done)
            if status_of(done, "answer", cell) != "ok":
                break
    return report


def merge_csv(path, fieldnames, new_rows, key_fields):
    """Upsert rows. A resume keeps rows written by the interrupted run."""
    if not new_rows:
        return
    path = Path(path)
    existing = []
    if path.exists():
        with open(path, newline="") as handle:
            existing = list(csv.DictReader(handle))

    def key(row):
        return tuple(str(row.get(field, "")) for field in key_fields)

    by_key = {key(row): row for row in existing}
    for row in new_rows:
        by_key[key(row)] = {field: row.get(field, "") for field in fieldnames}
    write_csv(path, fieldnames, [by_key[name] for name in sorted(by_key)])


def ledger_delta(before_rows):
    """Tokens and cost of spend.csv rows written after before_rows. A cache hit adds nothing."""
    path = config.SPEND_FILE
    if not path.exists():
        return {"input_tokens": 0, "output_tokens": 0, "cost_gbp": 0.0}
    with open(path, newline="") as handle:
        rows = list(csv.DictReader(handle))
    fresh = rows[before_rows:]
    return {
        "input_tokens": sum(int(row["input_tokens"]) for row in fresh),
        "output_tokens": sum(int(row["output_tokens"]) for row in fresh),
        "cost_gbp": sum(float(row["cost_gbp"]) for row in fresh),
    }


def ledger_length():
    path = config.SPEND_FILE
    if not path.exists():
        return 0
    with open(path, newline="") as handle:
        return sum(1 for _ in csv.DictReader(handle))


def execute_live(cells, results_dir, checkpoint_path):
    """Real study. Imported only after --execute. Loads the local vector store and can call the cloud."""
    from src.attacker.attack import run_attack, score_guesses
    from src.pipeline.answer import answer_question
    from src.pipeline.scoring import is_correct
    from src.privacy.registry import get_mode_class
    from src.rag.store import PassageStore

    results_dir = Path(results_dir)
    fingerprint = study_fingerprint()
    done = open_study_state(checkpoint_path, fingerprint, config.LOG_DIR)
    store = PassageStore()
    questions = {}
    truth = {}
    for person_id in PEOPLE:
        questions[person_id] = {q["number"]: q for q in load_questions(person_id, config.DATA_DIR / "questions")}
        truth[person_id] = json.loads(
            (config.DATA_DIR / "ground_truth" / f"{person_id}.json").read_text())["attributes"]
    modes = {}      # session id -> privacy mode, made when the session's first cell is reached

    def mode_for(cell):
        if cell["session_id"] not in modes:
            mode = get_mode_class(cell["mode_key"])()
            mode.start_session(cell["session_id"])
            modes[cell["session_id"]] = mode
        return modes[cell["session_id"]]

    def answer_fn(cell):
        before = ledger_length()
        question = questions[cell["person_id"]][cell["question_number"]]
        session = {"session_id": cell["session_id"], "person_id": cell["person_id"],
                   "mode": cell["mode"], "question_number": cell["question_number"]}
        result = answer_question(store, mode_for(cell), cell["person_id"], question["question"], session)
        return {"answer_correct": is_correct(result["answer"], question["keywords"]), **ledger_delta(before)}

    def attack_fn(cell, view):
        before = ledger_length()
        guesses = run_attack(cell["session_id"], cell["person_id"], cell["mode"],
                             cell["question_number"], cumulative=view == "cumulative")
        correct = score_guesses(guesses, truth[cell["person_id"]])
        return {"guesses": guesses, "correct": correct, "attacker_accuracy": sum(correct.values()) / len(correct),
                "status": "ok", **ledger_delta(before)}

    def replay_fn(cell):
        question = questions[cell["person_id"]][cell["question_number"]]
        passages = store.search(cell["person_id"], question["question"])
        mode_for(cell).prepare(passages, question["question"])

    def save_rows(rows):
        """Put one cell's rows in the result files straight away, so an interrupted run keeps them."""
        merge_csv(results_dir / ANSWER_NAME, ANSWER_FIELDS, rows["answers"],
                  ("person_id", "mode", "question_number"))
        merge_csv(results_dir / CUMULATIVE_NAME, ATTACK_FIELDS, rows["cumulative"],
                  ("person_id", "mode", "question_number", "view"))
        merge_csv(results_dir / SINGLE_NAME, ATTACK_FIELDS, rows["single"],
                  ("person_id", "mode", "question_number", "view"))

    # Written before the first call: from here on the result files hold real rows, finished or not.
    results_dir.mkdir(parents=True, exist_ok=True)
    (results_dir / PROVENANCE_NAME).write_text(json.dumps(provenance(cells, executed=True), indent=2) + "\n")
    report = execute_study(cells, checkpoint_path, answer_fn, attack_fn, replay_fn=replay_fn,
                           done=done, fingerprint=fingerprint, save_rows=save_rows)
    for mode in modes.values():
        mode.end_session()
    empty_copies = [mode.empty_copy_count for mode in modes.values() if hasattr(mode, "empty_copy_count")]
    if empty_copies:
        print(f"Mode 4 questions where the kept copy was empty: {sum(empty_copies)}")
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description="Plan the 800-cell study. --execute opts in to real calls.")
    parser.add_argument("--execute", action="store_true",
                        help="Run the study. Without this flag nothing is called and no model is loaded.")
    parser.add_argument("--results", default="results", help="Directory for plan and result files.")
    args = parser.parse_args(argv)
    cells = plan_cells()
    results_dir = config.ROOT / args.results
    if not args.execute:
        write_plan(cells, results_dir)
        print_plan(cells)
        print(f"Wrote {results_dir / PLAN_NAME}")
        return 0
    execute_live(cells, results_dir, results_dir / CHECKPOINT_NAME)
    print("Execute finished. This command spends money when the provider is deepseek, and Mode 4 calls Ollama.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
