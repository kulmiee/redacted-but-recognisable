# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Tests for the step 6.3 re-mark helpers (sampling and Cohen's kappa). No cloud, no models."""
from scripts.remark import MODES, cohen_kappa, draw_sample


def fake_answers():
    return [{"person_id": f"P{p:02d}", "mode": mode, "question_number": str(q)}
            for mode in MODES for p in range(1, 21) for q in range(1, 11)]


def test_sample_is_20_percent_with_40_per_mode():
    sample = draw_sample(fake_answers())
    assert len(sample) == 160
    assert all(sum(r["mode"] == mode for r in sample) == 40 for mode in MODES)


def test_sample_has_no_duplicates_and_is_repeatable():
    first, second = draw_sample(fake_answers()), draw_sample(fake_answers())
    keys = [(r["person_id"], r["mode"], r["question_number"]) for r in first]
    assert len(set(keys)) == 160
    assert first == second


def test_kappa_perfect_agreement_is_one():
    assert cohen_kappa([1, 0, 1, 1], [1, 0, 1, 1]) == 1.0


def test_kappa_known_value():
    # 8/10 agree; both say 1 six times -> expected 0.6*0.6 + 0.4*0.4 = 0.52; kappa = (0.8-0.52)/0.48
    me = [1, 1, 1, 1, 1, 1, 0, 0, 0, 0]
    auto = [1, 1, 1, 1, 1, 0, 1, 0, 0, 0]
    assert abs(cohen_kappa(me, auto) - (0.8 - 0.52) / 0.48) < 1e-9


def test_excel_copy_round_trips_marks(tmp_path):
    from openpyxl import load_workbook
    from scripts.remark import make_workbook, read_xlsx
    rows = [{"item": "1", "question": "Rent?", "expected_answer": "£910.00", "answer_shown": "£910.00\nper month",
             "my_mark": "", "my_note": ""},
            {"item": "2", "question": "Doctor?", "expected_answer": "Dr Slater", "answer_shown": "Not stated",
             "my_mark": "", "my_note": ""}]
    path = tmp_path / "sheet.xlsx"
    make_workbook(rows, path)
    book = load_workbook(path)
    book["Marks"]["E2"], book["Marks"]["E3"], book["Marks"]["F3"] = 1, 0, "not in answer"
    book.save(path)
    back = read_xlsx(path)
    assert [r["my_mark"] for r in back] == ["1", "0"]
    assert back[0]["answer_shown"] == "£910.00\nper month" and back[1]["my_note"] == "not in answer"
    assert back[0]["item"] == "1"
