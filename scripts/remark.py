# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Step 6.3: manual re-mark of a random 20% of the study's answers, and agreement with the automatic scorer.

Three commands:

    .venv/bin/python -m scripts.remark sheet       # makes results/remark/remark_sheet.csv
    .venv/bin/python -m scripts.remark xlsx        # makes remark_sheet.xlsx from it: a formatted copy to mark in Excel
    .venv/bin/python -m scripts.remark agreement   # after marking: agreement, Cohen's kappa, disagreements

agreement reads remark_sheet.xlsx if it exists (the copy you marked), otherwise remark_sheet.csv.

How the sheet is made
- 160 of the 800 answers (20%), 40 per mode, drawn with a fixed seed so the sample can be checked.
- The sheet shows the question, the expected answer and the answer the USER saw (after restore).
  It does NOT show the automatic mark or the mode, so the re-mark is blind. Those sit in auto_marks_key.csv:
  do not open that file until you have finished marking.
- The answer the user saw was not stored during the study, only the cloud's reply. It is rebuilt here for free:
  Modes 1 and 4 restore nothing, so it is the logged reply. Modes 2 and 3 replay prepare() for questions 1..q of
  that session (local only, no cloud call), then restore the logged reply with that question's swap table.
  As a check, every rebuilt answer is scored again with the automatic rule and must match the study's mark.

Marking rule: put 1 in my_mark if the answer gives the expected fact (any wording or format), else 0.
"""
import csv
import json
import random
import sys
from pathlib import Path

import config

RESULTS_DIR = Path("results")
REMARK_DIR = RESULTS_DIR / "remark"
SHEET = REMARK_DIR / "remark_sheet.csv"
SHEET_XLSX = REMARK_DIR / "remark_sheet.xlsx"
KEY = REMARK_DIR / "auto_marks_key.csv"
REPORT = REMARK_DIR / "agreement.md"
SEED = 6110
PER_MODE = 40
MODES = ["mode1_none", "mode2_masking", "mode3_substitution", "mode4_minimisation"]
RESTORING_MODES = {"mode2_masking", "mode3_substitution"}


def draw_sample(answers, per_mode=PER_MODE, seed=SEED):
    """Pick per_mode rows from each mode with a fixed seed. Returned shuffled, so modes are mixed on the sheet."""
    rng = random.Random(seed)
    sample = []
    for mode in MODES:
        rows = sorted((r for r in answers if r["mode"] == mode),
                      key=lambda r: (r["person_id"], int(r["question_number"])))
        sample += rng.sample(rows, per_mode)
    rng.shuffle(sample)
    return sample


def logged_replies(log_dir, person_id, mode):
    """The cloud's answer reply for each question number of one study session (last entry wins)."""
    path = Path(log_dir) / f"study-{person_id}-{mode}.jsonl"
    replies = {}
    for line in path.read_text().splitlines():
        record = json.loads(line)
        if record.get("purpose") == "answer":
            replies[int(record["question_number"])] = record["reply"]
    return replies


def rebuild_answer(store, questions, row, reply):
    """The answer the user saw. Replays the session's local prepare() steps so the swap table is exact."""
    if row["mode"] not in RESTORING_MODES:
        return reply
    from src.privacy.registry import get_mode_class
    privacy = get_mode_class(row["mode_key"])()
    privacy.start_session(row["session_id"])
    restore_info = None
    for number in range(1, int(row["question_number"]) + 1):
        question = questions[number]["question"]
        _, restore_info = privacy.prepare(store.search(row["person_id"], question), question)
    return privacy.restore(reply, restore_info)


def cohen_kappa(first, second):
    """Agreement between two lists of 0/1 marks, corrected for the agreement expected by chance."""
    n = len(first)
    observed = sum(a == b for a, b in zip(first, second)) / n
    p_first, p_second = sum(first) / n, sum(second) / n
    expected = p_first * p_second + (1 - p_first) * (1 - p_second)
    if expected == 1:
        return 1.0
    return (observed - expected) / (1 - expected)


def make_sheet(log_dir=config.LOG_DIR):
    from src.pipeline.scoring import is_correct
    from src.rag.store import PassageStore

    answers = read_csv(RESULTS_DIR / "study_answers.csv")
    sample = draw_sample(answers)
    store = PassageStore()
    sheet, key, mismatches = [], [], []
    for item, row in enumerate(sample, start=1):
        person_id, mode, number = row["person_id"], row["mode"], int(row["question_number"])
        questions = {q["number"]: q
                     for q in json.loads((config.DATA_DIR / "questions" / f"{person_id}.json").read_text())}
        reply = logged_replies(log_dir, person_id, mode)[number]
        shown = rebuild_answer(store, questions, row, reply)
        auto = int(row["answer_correct"] in ("True", "1", "true"))
        if int(is_correct(shown, questions[number]["keywords"])) != auto:
            mismatches.append(f"item {item}: {person_id} {mode} Q{number}")
        sheet.append({"item": item, "question": questions[number]["question"],
                      "expected_answer": questions[number]["expected_answer"], "answer_shown": shown,
                      "my_mark": "", "my_note": ""})
        key.append({"item": item, "person_id": person_id, "mode": mode, "question_number": number,
                    "auto_mark": auto})
    REMARK_DIR.mkdir(parents=True, exist_ok=True)
    write_csv(SHEET, sheet)
    write_csv(KEY, key)
    print(f"Wrote {SHEET} ({len(sheet)} answers) and {KEY}.")
    print("Rebuild check:", "all rebuilt answers match the study's automatic marks" if not mismatches
          else f"{len(mismatches)} MISMATCHES: " + "; ".join(mismatches))


# Column widths (in characters) for the Excel copy, in the sheet's column order.
XLSX_WIDTHS = {"item": 6, "question": 38, "expected_answer": 24, "answer_shown": 60, "my_mark": 10, "my_note": 32}


def row_height(row):
    """Points needed so wrapped text in the row is fully visible (Excel does not resize rows written by code)."""
    lines = 1
    for column, width in XLSX_WIDTHS.items():
        text = str(row.get(column, ""))
        wrapped = sum(max(1, -(-len(part) // (width - 2))) for part in text.split("\n"))
        lines = max(lines, wrapped)
    return 15 * lines + 4


def make_workbook(rows, path=SHEET_XLSX):
    """Write the re-mark rows as a formatted Excel file: wrapped text, frozen header, 0/1 drop-down in my_mark."""
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.worksheet.datavalidation import DataValidation

    book = Workbook()
    marks = book.active
    marks.title = "Marks"
    columns = list(XLSX_WIDTHS)
    marks.append(columns)
    for row in rows:
        marks.append([int(row["item"])] + [row[c] for c in columns[1:]])

    line = Side(style="thin", color="BFBFBF")
    band_fill = PatternFill("solid", fgColor="F2F2F2")
    mark_fill = PatternFill("solid", fgColor="FFF2CC")
    for index, column in enumerate(columns, start=1):
        marks.column_dimensions[marks.cell(1, index).column_letter].width = XLSX_WIDTHS[column]
    for cell in marks[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="1F4E78")
        cell.alignment = Alignment(horizontal="center", vertical="center")
    marks.row_dimensions[1].height = 22
    for number, row in enumerate(rows, start=2):
        marks.row_dimensions[number].height = row_height(row)
        for cell in marks[number]:
            cell.alignment = Alignment(wrap_text=True, vertical="top",
                                       horizontal="center" if cell.column in (1, 5) else "left")
            cell.border = Border(top=line, bottom=line, left=line, right=line)
            if cell.column == 5:
                cell.fill = mark_fill
                cell.font = Font(bold=True)
            elif number % 2 == 1:
                cell.fill = band_fill
    last = len(rows) + 1
    choice = DataValidation(type="list", formula1='"0,1"', allow_blank=True, showErrorMessage=True,
                            error="Type 1 (gives the expected fact) or 0 (does not).", errorTitle="0 or 1 only")
    marks.add_data_validation(choice)
    choice.add(f"E2:E{last}")
    marks.freeze_panes = "B2"
    marks.auto_filter.ref = f"A1:F{last}"
    marks.page_setup.orientation = "landscape"
    marks.page_setup.fitToWidth, marks.page_setup.fitToHeight = 1, 0
    marks.sheet_properties.pageSetUpPr.fitToPage = True
    marks.print_title_rows = "1:1"

    guide = book.create_sheet("How to mark")
    guide.column_dimensions["A"].width = 100
    notes = ["How to mark", "",
             "In my_mark (yellow column) put 1 if the answer gives the expected fact, in any wording or format.",
             "Put 0 if it does not (wrong, missing, or a different fact).",
             "my_note is optional: one line on why, for any answer you found hard to judge.",
             "The automatic mark and the privacy mode are hidden on purpose, so the re-mark is blind.",
             "Do not open auto_marks_key.csv until every row is marked.", "",
             f"Marked so far (out of {len(rows)}):"]
    for text in notes:
        guide.append([text])
    guide.append([f"=COUNTIF(Marks!E2:E{last},0)+COUNTIF(Marks!E2:E{last},1)"])
    guide["A1"].font = Font(bold=True, size=14)
    count = guide.cell(len(notes) + 1, 1)
    count.font = Font(bold=True, size=14)
    count.alignment = Alignment(horizontal="left")
    book.save(path)


def read_xlsx(path):
    """Rows of the marked Excel copy as dicts of strings, the same shape read_csv gives."""
    from openpyxl import load_workbook
    sheet = load_workbook(path, read_only=True, data_only=True)["Marks"]
    rows = sheet.iter_rows(values_only=True)
    header = [str(h) for h in next(rows)]
    return [{h: "" if v is None else str(int(v)) if isinstance(v, (int, float)) and float(v).is_integer() else str(v)
             for h, v in zip(header, values)} for values in rows if any(v is not None for v in values)]


def agreement():
    rows = read_xlsx(SHEET_XLSX) if SHEET_XLSX.exists() else read_csv(SHEET)
    sheet = {r["item"]: r for r in rows}
    key = read_csv(KEY)
    blank = [r["item"] for r in sheet.values() if r["my_mark"].strip() not in ("0", "1")]
    if blank:
        sys.exit(f"{len(blank)} items have no 0/1 in my_mark yet (first: item {blank[0]}).")
    mine = [int(sheet[r["item"]]["my_mark"]) for r in key]
    auto = [int(r["auto_mark"]) for r in key]
    agree = sum(a == b for a, b in zip(mine, auto))
    lines = ["# Manual re-mark vs automatic scorer (step 6.3)", "",
             f"- Answers re-marked: {len(key)} of 800 (20%, {PER_MODE} per mode, seed {SEED})",
             f"- Agreement: {agree}/{len(key)} = {agree / len(key):.1%}",
             f"- Cohen's kappa: {cohen_kappa(mine, auto):.2f}",
             f"- Correct by me: {sum(mine)}, by the automatic scorer: {sum(auto)}", "", "## By mode", ""]
    for mode in MODES:
        pairs = [(m, a) for m, a, r in zip(mine, auto, key) if r["mode"] == mode]
        lines.append(f"- {mode}: {sum(m == a for m, a in pairs)}/{len(pairs)} agree; "
                     f"me {sum(m for m, _ in pairs)} correct, scorer {sum(a for _, a in pairs)} correct")
    lines += ["", "## Disagreements", ""]
    for m, a, r in zip(mine, auto, key):
        if m != a:
            s = sheet[r["item"]]
            lines.append(f"- item {r['item']} ({r['person_id']} {r['mode']} Q{r['question_number']}): me {m}, "
                         f"scorer {a}. Expected '{s['expected_answer']}'; shown '{s['answer_shown'][:120]}'"
                         + (f". Note: {s['my_note']}" if s["my_note"] else ""))
    REPORT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


def write_csv(path, rows):
    with open(path, "w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_csv(path):
    with open(path, newline="") as handle:
        return list(csv.DictReader(handle))


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else ""
    if command == "sheet":
        make_sheet()
    elif command == "xlsx":
        if SHEET_XLSX.exists():
            sys.exit(f"{SHEET_XLSX} already exists; it may hold your marks. Move it away first to rebuild it.")
        make_workbook(read_csv(SHEET))
        print(f"Wrote {SHEET_XLSX}. Mark it in Excel, save, then run: python -m scripts.remark agreement")
    elif command == "agreement":
        agreement()
    else:
        sys.exit("usage: python -m scripts.remark sheet | xlsx | agreement")
