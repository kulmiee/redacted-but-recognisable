# AI-generated code (Claude Code, 2 December 2026; 'all' commands added 5 December 2026; at the student's request):
# see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""A model as a second judge of answer accuracy, checked against my manual re-mark (ground truth).

Why: the study scores answers with a keyword rule (src/pipeline/scoring.py). I re-marked a blind 20% sample by hand
(scripts/remark.py). This script asks an existing, pretrained model - the local qwen2.5:7b, already used for Mode 4 -
to mark the same 160 answers, then compares all three markers: me, the keyword scorer and the model.
Once the model is checked against my marks, 'all' has it mark all 800 study answers: a second measure of answer
accuracy per mode, next to the keyword scorer (the approach of Yousefi, Komninos and Asad, 2026, arXiv:2611.27410:
check an LLM judge against human marks, then use it on every answer).

    .venv/bin/python -m scripts.model_judge run         # model marks the 160 items -> results/remark/model_marks.csv
    .venv/bin/python -m scripts.model_judge report      # agreement and kappa for each pair -> results/remark/model_judge.md
    .venv/bin/python -m scripts.model_judge all         # model marks all 800 answers -> results/model_judge_all/
    .venv/bin/python -m scripts.model_judge all-report  # remake results/model_judge_all/report.md only

Run 'run' and 'all' from a plain Terminal with other apps closed (8 GB laptop), with 'ollama serve' running.
Free: everything is local, nothing is sent to the cloud. About a second per answer.

Design decisions
  - The judge sees what I saw on the re-mark sheet: question, expected answer, answer shown. It does NOT see the
    mode, the person or the automatic mark, so it is blind in the same way.
  - Its marking rule is my rule from the re-mark sheet: correct if the answer gives the expected fact in any wording
    or format. The prompt is frozen (docs/frozen_prompts.md; its hash is checked by tests/test_model_judge.py).
  - temperature 0, so the same input gives the same mark.
  - A reply that is neither CORRECT nor INCORRECT is recorded as 'unclear', never guessed. Unclear items are left out
    of the model's kappas and counted in the report.
  - Resumable: items already in model_marks.csv are skipped, so a stopped run can be started again.
  - The model is a second check, not the truth: my marks are the ground truth.
  - 'all' rebuilds the answer the user saw exactly as scripts/remark.py does (Modes 2 and 3 replay prepare() locally,
    then restore), once per session instead of once per answer. Every rebuilt answer is scored again with the keyword
    rule and must get the study's mark; if one does not, it stops before the model is asked anything.
  - The keyword scorer stays the study's own measure (fixed before the study). The model's marks are reported next
    to it, not in its place.
"""
import json
import sys

import config
from scripts.remark import (KEY, MODES, REMARK_DIR, RESTORING_MODES, RESULTS_DIR, SHEET, SHEET_XLSX, cohen_kappa,
                            logged_replies, read_csv, read_xlsx, write_csv)

MODEL_MARKS = REMARK_DIR / "model_marks.csv"
MODEL_REPORT = REMARK_DIR / "model_judge.md"
ALL_DIR = RESULTS_DIR / "model_judge_all"
ALL_ANSWERS = ALL_DIR / "answers.csv"       # the 800 answers the user saw, with the keyword scorer's mark
ALL_MARKS = ALL_DIR / "model_marks.csv"     # the model's mark for each
ALL_REPORT = ALL_DIR / "report.md"

JUDGE_SYSTEM_PROMPT = (
    "You mark answers to questions about a person's documents.\n"
    "You are given the question, the expected answer and the system's answer.\n"
    "Reply CORRECT if the system's answer gives the expected fact, in any wording or format "
    "(for example a date or an amount written differently).\n"
    "Reply INCORRECT if it gives a different fact, leaves the fact out, or says it was not found.\n"
    "Extra detail in the system's answer is fine if the expected fact is there.\n"
    "Reply with one word only: CORRECT or INCORRECT."
)


def build_judge_prompt(question, expected, answer):
    """Return (system, user) for one item."""
    user = f"Question: {question}\nExpected answer: {expected}\nSystem's answer: {answer}"
    return JUDGE_SYSTEM_PROMPT, user


def parse_verdict(reply):
    """1 for CORRECT, 0 for INCORRECT, None if the reply is neither (or both).

    Words are compared whole, so the 'CORRECT' inside 'INCORRECT' does not count.
    """
    words = [w.strip(".,:;!*\"'`") for w in reply.upper().split()]
    said_correct, said_incorrect = "CORRECT" in words, "INCORRECT" in words
    if said_correct == said_incorrect:
        return None
    return 1 if said_correct else 0


def default_ask(system, user):
    """The local model call used for Mode 4 (Ollama, temperature 0). Imported here so tests never need Ollama."""
    from src.privacy.mode4_minimisation import ask_local_model
    return ask_local_model(system, user)


def judge_items(rows, done=None, ask=default_ask, on_mark=None):
    """Mark each sheet row with the model. Returns a list of {item, model_mark, model_reply}.

    done: marks already made (item -> row); these are kept and not asked again.
    on_mark: called with the list so far after each new mark, so progress is saved as it goes.
    """
    done = dict(done or {})
    marks = []
    for row in rows:
        if row["item"] in done:
            marks.append(done[row["item"]])
            continue
        reply = ask(*build_judge_prompt(row["question"], row["expected_answer"], row["answer_shown"]))
        verdict = parse_verdict(reply)
        marks.append({"item": row["item"], "model_mark": "unclear" if verdict is None else verdict,
                      "model_reply": " ".join(reply.split())[:200]})
        if on_mark:
            on_mark(marks)
    return marks


def agreement_line(name, first, second):
    """'- name: a/n agree (x%), kappa k' for two equal-length lists of 0/1 marks."""
    agree = sum(a == b for a, b in zip(first, second))
    return f"- {name}: {agree}/{len(first)} agree ({agree / len(first):.1%}), kappa {cohen_kappa(first, second):.2f}"


def build_report(sheet, key, model):
    """Report lines comparing me, the keyword scorer and the model.

    sheet: item -> re-mark sheet row (with my_mark). key: auto_marks_key rows. model: item -> model_marks row.
    """
    items = [r["item"] for r in key]
    mine = {i: int(sheet[i]["my_mark"]) for i in items}
    auto = {r["item"]: int(r["auto_mark"]) for r in key}
    mode_of = {r["item"]: r["mode"] for r in key}
    clear = [i for i in items if str(model[i]["model_mark"]) in ("0", "1")]
    judge = {i: int(model[i]["model_mark"]) for i in clear}

    lines = ["# Model judge vs my re-mark vs keyword scorer", "",
             "Model: qwen2.5:7b (local, temperature 0); prompt frozen in docs/frozen_prompts.md.",
             "Ground truth: my blind manual re-mark of 160 answers (20%, 40 per mode).", "",
             f"- Items: {len(items)}; the model gave a clear mark on {len(clear)}, unclear on {len(items) - len(clear)}",
             f"- Marked correct by me: {sum(mine.values())}, keyword scorer: {sum(auto.values())}, "
             f"model: {sum(judge.values())} (of {len(clear)})", "", "## Agreement", "",
             agreement_line("Me vs keyword scorer (all items)", [mine[i] for i in items], [auto[i] for i in items]),
             agreement_line("Me vs model", [mine[i] for i in clear], [judge[i] for i in clear]),
             agreement_line("Keyword scorer vs model", [auto[i] for i in clear], [judge[i] for i in clear]),
             "", "## Me vs model, by mode", ""]
    for mode in MODES:
        in_mode = [i for i in clear if mode_of[i] == mode]
        if in_mode:
            lines.append(agreement_line(mode, [mine[i] for i in in_mode], [judge[i] for i in in_mode]))
    lines += ["", "## Items where the model disagrees with me, or was unclear", ""]
    for i in items:
        if i not in judge or judge[i] != mine[i]:
            row = sheet[i]
            lines.append(f"- item {i} ({mode_of[i]}): me {mine[i]}, scorer {auto[i]}, model {model[i]['model_mark']}. "
                         f"Expected '{row['expected_answer']}'; shown '{row['answer_shown'][:120]}'; "
                         f"model said '{model[i]['model_reply'][:60]}'")
    return lines


def load_sheet():
    rows = read_xlsx(SHEET_XLSX) if SHEET_XLSX.exists() else read_csv(SHEET)
    return {r["item"]: r for r in rows}


def run():
    sheet = load_sheet()
    done = {r["item"]: r for r in read_csv(MODEL_MARKS)} if MODEL_MARKS.exists() else {}
    rows = sorted(sheet.values(), key=lambda r: int(r["item"]))
    print(f"{len(done)} items already marked; marking {len(rows) - len(done)} with the local model ...")
    marks = judge_items(rows, done, on_mark=lambda m: write_csv(MODEL_MARKS, m))
    write_csv(MODEL_MARKS, marks)
    unclear = sum(1 for m in marks if m["model_mark"] == "unclear")
    print(f"Wrote {MODEL_MARKS}: {len(marks)} items, {unclear} unclear. Next: python -m scripts.model_judge report")


def report():
    if not MODEL_MARKS.exists():
        sys.exit("No model marks yet: run 'python -m scripts.model_judge run' first.")
    sheet = load_sheet()
    model = {r["item"]: r for r in read_csv(MODEL_MARKS)}
    key = read_csv(KEY)
    missing = [r["item"] for r in key if r["item"] not in model]
    if missing:
        sys.exit(f"{len(missing)} items have no model mark yet (first: item {missing[0]}); run 'run' again.")
    lines = build_report(sheet, key, model)
    MODEL_REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def answer_id(person_id, mode, number):
    """One study answer's id, e.g. 'P05-mode2_masking-Q6'."""
    return f"{person_id}-{mode}-Q{number}"


def rebuild_session(replies, questions, privacy=None, search=None):
    """The answers the user saw in one session: question number -> text.

    replies: question number -> the cloud's logged reply. privacy None (Modes 1 and 4): nothing is restored.
    Modes 2 and 3: prepare() runs for every question in the order asked (local, no cloud call), and each reply is
    restored with its own question's table. Same result as remark.rebuild_answer, which replays 1..q per answer.
    """
    if privacy is None:
        return dict(replies)
    shown = {}
    for number in sorted(questions):
        question = questions[number]["question"]
        _, restore_info = privacy.prepare(search(question), question)
        if number in replies:
            shown[number] = privacy.restore(replies[number], restore_info)
    return shown


def rebuild_all_answers(log_dir=config.LOG_DIR):
    """All study answers as the user saw them, with the study's keyword mark. Stops if any rebuild is off."""
    from src.pipeline.scoring import is_correct
    from src.privacy.registry import get_mode_class
    from src.rag.store import PassageStore

    study = read_csv(RESULTS_DIR / "study_answers.csv")
    store = PassageStore()
    rows, mismatches = [], []
    for session_id in sorted({r["session_id"] for r in study}):
        in_session = sorted((r for r in study if r["session_id"] == session_id),
                            key=lambda r: int(r["question_number"]))
        person_id, mode, mode_key = in_session[0]["person_id"], in_session[0]["mode"], in_session[0]["mode_key"]
        questions = {q["number"]: q
                     for q in json.loads((config.DATA_DIR / "questions" / f"{person_id}.json").read_text())}
        privacy = None
        if mode in RESTORING_MODES:
            privacy = get_mode_class(mode_key)()
            privacy.start_session(session_id)
        shown = rebuild_session(logged_replies(log_dir, person_id, mode), questions, privacy,
                                lambda question: store.search(person_id, question))
        for r in in_session:
            number = int(r["question_number"])
            keyword_mark = int(r["answer_correct"] in ("True", "1", "true"))
            if int(is_correct(shown[number], questions[number]["keywords"])) != keyword_mark:
                mismatches.append(answer_id(person_id, mode, number))
            rows.append({"item": answer_id(person_id, mode, number), "person_id": person_id, "mode": mode,
                         "question_number": number, "question": questions[number]["question"],
                         "expected_answer": questions[number]["expected_answer"], "answer_shown": shown[number],
                         "keyword_mark": keyword_mark})
        print(f"  rebuilt {session_id}", flush=True)
    if mismatches:
        sys.exit(f"{len(mismatches)} rebuilt answers do not get the study's keyword mark (first: {mismatches[0]}); "
                 "the model was not asked.")
    return rows


def share(count, total):
    """'count/total (x%)', or 'count/0' when there is nothing to count."""
    return f"{count}/{total} ({count / total:.1%})" if total else f"{count}/0"


def build_all_report(answers, model, earlier=None):
    """Report lines: answer accuracy per mode by the keyword scorer and by the model, and how well they agree.

    answers: rows of answers.csv. model: item -> model_marks row. earlier: item -> the model's mark in the
    160-answer check, to show that the same answer gets the same mark again (temperature 0).
    """
    items = [r["item"] for r in answers]
    row_of = {r["item"]: r for r in answers}
    keyword = {i: int(row_of[i]["keyword_mark"]) for i in items}
    clear = [i for i in items if str(model[i]["model_mark"]) in ("0", "1")]
    judge = {i: int(model[i]["model_mark"]) for i in clear}

    lines = ["# Model judge on all study answers", "",
             "Model: qwen2.5:7b (local, temperature 0), with the prompt frozen in docs/frozen_prompts.md.",
             "It was first checked against my blind re-mark of 160 answers: results/remark/model_judge.md.",
             "The keyword scorer (src/pipeline/scoring.py) is the study's own measure; the model is a second one.", "",
             f"- Answers: {len(items)}; the model gave a clear mark on {len(clear)}, unclear on {len(items) - len(clear)}",
             "- Every rebuilt answer got the study's keyword mark again (checked before the model was asked)", "",
             "## Answer accuracy by mode (marked correct / answers)", ""]
    for mode in MODES:
        in_mode = [i for i in items if row_of[i]["mode"] == mode]
        judged = [i for i in in_mode if i in judge]
        if in_mode:
            lines.append(f"- {mode}: keyword scorer {share(sum(keyword[i] for i in in_mode), len(in_mode))}, "
                         f"model {share(sum(judge[i] for i in judged), len(judged))}")
    lines += ["", "## Agreement, keyword scorer vs model", ""]
    if clear:
        lines.append(agreement_line("All modes", [keyword[i] for i in clear], [judge[i] for i in clear]))
    for mode in MODES:
        judged = [i for i in clear if row_of[i]["mode"] == mode]
        if judged:
            lines.append(agreement_line(mode, [keyword[i] for i in judged], [judge[i] for i in judged]))
    if earlier:
        overlap = [i for i in earlier if i in model]
        same = sum(str(model[i]["model_mark"]) == str(earlier[i]) for i in overlap)
        lines += ["", "## The 160 answers of the first check, marked again", "",
                  f"- Same mark as in the first check (results/remark/model_marks.csv): {same}/{len(overlap)}"]
    lines += ["", "## Answers where the keyword scorer and the model disagree, or the model was unclear", ""]
    for i in items:
        if i not in judge or judge[i] != keyword[i]:
            row = row_of[i]
            lines.append(f"- {i}: keyword scorer {keyword[i]}, model {model[i]['model_mark']}. "
                         f"Expected '{row['expected_answer']}'; shown '{row['answer_shown'][:120]}'; "
                         f"model said '{model[i]['model_reply'][:60]}'")
    return lines


def earlier_marks():
    """Answer id -> the model's mark in the 160-answer check, or None if that check has not been run."""
    if not (MODEL_MARKS.exists() and KEY.exists()):
        return None
    marks = {r["item"]: r["model_mark"] for r in read_csv(MODEL_MARKS)}
    return {answer_id(r["person_id"], r["mode"], r["question_number"]): marks[r["item"]]
            for r in read_csv(KEY) if r["item"] in marks}


def save_all_progress(marks):
    write_csv(ALL_MARKS, marks)
    if len(marks) % 50 == 0:
        print(f"  {len(marks)} marked", flush=True)


def run_all():
    ALL_DIR.mkdir(parents=True, exist_ok=True)
    if ALL_ANSWERS.exists():
        answers = read_csv(ALL_ANSWERS)
        print(f"Using the {len(answers)} answers already rebuilt in {ALL_ANSWERS}.")
    else:
        print("Rebuilding the answers the user saw (local only, no cloud call) ...")
        answers = rebuild_all_answers()
        write_csv(ALL_ANSWERS, answers)
    done = {r["item"]: r for r in read_csv(ALL_MARKS)} if ALL_MARKS.exists() else {}
    print(f"{len(done)} answers already marked; marking {len(answers) - len(done)} with the local model ...")
    marks = judge_items(answers, done, on_mark=save_all_progress)
    write_csv(ALL_MARKS, marks)
    report_all()


def report_all():
    if not (ALL_ANSWERS.exists() and ALL_MARKS.exists()):
        sys.exit("No marks yet: run 'python -m scripts.model_judge all' first.")
    answers = read_csv(ALL_ANSWERS)
    model = {r["item"]: r for r in read_csv(ALL_MARKS)}
    missing = [r["item"] for r in answers if r["item"] not in model]
    if missing:
        sys.exit(f"{len(missing)} answers have no model mark yet (first: {missing[0]}); run 'all' again.")
    lines = build_all_report(answers, model, earlier_marks())
    ALL_REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "run":
        run()
    elif command == "report":
        report()
    elif command == "all":
        run_all()
    elif command == "all-report":
        report_all()
    else:
        sys.exit("usage: python -m scripts.model_judge run | report | all | all-report")
