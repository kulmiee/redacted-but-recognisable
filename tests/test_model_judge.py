# AI-generated code (Claude Code, 2 December 2026, at the student's request): see ai_use/AI_ASSISTANCE.md.
"""Tests for the model judge (scripts/model_judge.py). A fake model is used: no Ollama, no cloud."""
import hashlib

from scripts.model_judge import JUDGE_SYSTEM_PROMPT, build_judge_prompt, build_report, judge_items, parse_verdict

# Frozen in docs/frozen_prompts.md. If one of these fails, the judge prompt changed after it was frozen.
JUDGE_SYSTEM_SHA256 = "a711335a8998f64e86eecf3ac3947943d026fc88a35edfceaf73ad9855dc4171"
JUDGE_USER_SHA256 = "7b1d748d407a8cb2adf42f294ec8e1331490c668763453fd23766e47c038ee32"


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def test_judge_prompts_are_frozen():
    system, user = build_judge_prompt("<QUESTION>", "<EXPECTED>", "<ANSWER>")
    assert system == JUDGE_SYSTEM_PROMPT
    assert sha256(system) == JUDGE_SYSTEM_SHA256
    assert sha256(user) == JUDGE_USER_SHA256


def test_prompt_is_blind_to_mode_and_automatic_mark():
    _, user = build_judge_prompt("Rent?", "£910.00", "£910.00")
    assert user == "Question: Rent?\nExpected answer: £910.00\nSystem's answer: £910.00"


def test_parse_verdict():
    assert parse_verdict("CORRECT") == 1
    assert parse_verdict("correct.") == 1
    assert parse_verdict("**INCORRECT**") == 0
    assert parse_verdict("Incorrect") == 0
    assert parse_verdict("I am not sure") is None
    assert parse_verdict("CORRECT or INCORRECT") is None   # both: never guess
    assert parse_verdict("") is None


def sheet_rows():
    return [{"item": "1", "question": "Rent?", "expected_answer": "£910.00", "answer_shown": "£910.00"},
            {"item": "2", "question": "Doctor?", "expected_answer": "Dr Slater", "answer_shown": "Not found"},
            {"item": "3", "question": "Date?", "expected_answer": "12 October 2025", "answer_shown": "12/10/2025"}]


def test_judge_items_marks_each_row_and_keeps_unclear():
    replies = iter(["CORRECT", "INCORRECT", "maybe"])
    marks = judge_items(sheet_rows(), ask=lambda system, user: next(replies))
    assert [m["model_mark"] for m in marks] == [1, 0, "unclear"]


def test_judge_items_skips_items_already_done():
    asked = []
    done = {"1": {"item": "1", "model_mark": "1", "model_reply": "CORRECT"}}
    marks = judge_items(sheet_rows(), done=done, ask=lambda s, u: asked.append(u) or "CORRECT")
    assert len(asked) == 2
    assert marks[0] == done["1"]


def test_report_counts_agreement_and_leaves_out_unclear():
    sheet = {"1": {"my_mark": "1", "expected_answer": "a", "answer_shown": "a"},
             "2": {"my_mark": "0", "expected_answer": "b", "answer_shown": "x"},
             "3": {"my_mark": "1", "expected_answer": "c", "answer_shown": "c'"},
             "4": {"my_mark": "1", "expected_answer": "d", "answer_shown": "d"}}
    key = [{"item": i, "auto_mark": a, "mode": "mode1_none"} for i, a in (("1", "1"), ("2", "0"), ("3", "0"), ("4", "1"))]
    model = {"1": {"model_mark": "1", "model_reply": "CORRECT"}, "2": {"model_mark": "0", "model_reply": "INCORRECT"},
             "3": {"model_mark": "1", "model_reply": "CORRECT"}, "4": {"model_mark": "unclear", "model_reply": "?"}}
    text = "\n".join(build_report(sheet, key, model))
    assert "clear mark on 3, unclear on 1" in text
    assert "Me vs keyword scorer (all items): 3/4 agree" in text
    assert "Me vs model: 3/3 agree" in text
    assert "Keyword scorer vs model: 2/3 agree" in text
    assert "item 4" in text and "item 3" not in text.split("disagrees")[1]
