# AI-generated code (Claude Code, 2 December 2026, at the student's request): see ai_use/AI_ASSISTANCE.md and the
# AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""A model as a second judge of answer accuracy, checked against my manual re-mark (ground truth).

Why: the study scores answers with a keyword rule (src/pipeline/scoring.py). I re-marked a blind 20% sample by hand
(scripts/remark.py). This script asks an existing, pretrained model - the local qwen2.5:7b, already used for Mode 4 -
to mark the same 160 answers, then compares all three markers: me, the keyword scorer and the model.

    .venv/bin/python -m scripts.model_judge run      # model marks the 160 items -> results/remark/model_marks.csv
    .venv/bin/python -m scripts.model_judge report   # agreement and kappa for each pair -> results/remark/model_judge.md

Run 'run' from a plain Terminal with other apps closed (8 GB laptop), with 'ollama serve' running.
Free: everything is local, nothing is sent to the cloud. A few seconds per item.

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
"""
import sys

from scripts.remark import KEY, MODES, REMARK_DIR, SHEET, SHEET_XLSX, cohen_kappa, read_csv, read_xlsx, write_csv

MODEL_MARKS = REMARK_DIR / "model_marks.csv"
MODEL_REPORT = REMARK_DIR / "model_judge.md"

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


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "run":
        run()
    elif command == "report":
        report()
    else:
        sys.exit("usage: python -m scripts.model_judge run | report")
