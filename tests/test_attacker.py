# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Milestone 4 tests for the attacker. Run just these with:

    .venv/bin/pytest tests/test_attacker.py -v
"""
import json

import pytest

import config
from src.attacker.attack import (ATTRIBUTES, attacker_schema, build_attacker_prompt, chance_level,
                                 load_options, parse_guesses, run_attack, score_guesses, select_traffic)
from src.cloud.traffic_log import read_session

OPTIONS = {
    "age_band": ["18-24", "25-34", "65+"],
    "occupation": ["Nurse", "Teacher"],
    "town": ["Derby", "Leicester"],
    "health_condition": ["Asthma", "Epilepsy"],
    "income_band": ["under £20k", "£70k+"],
}
TRUTH = {"age_band": "65+", "occupation": "Teacher", "town": "Derby",
         "health_condition": "Asthma", "income_band": "£70k+"}


def entry(n, purpose="answer"):
    return {"purpose": purpose, "question_number": n, "sent_user": f"passage text {n}", "reply": f"reply {n}"}


LOG = [entry(1), entry(1, "attack_cumulative"), entry(2), entry(3)]


# --- 4.1 select_traffic ---

def test_cumulative_view_sees_all_answers_up_to_the_question():
    assert [e["question_number"] for e in select_traffic(LOG, 2, cumulative=True)] == [1, 2]


def test_single_view_sees_only_that_question():
    assert [e["question_number"] for e in select_traffic(LOG, 2, cumulative=False)] == [2]


def test_attacker_never_sees_its_own_calls():
    assert all(e["purpose"] == "answer" for e in select_traffic(LOG, 3))


def test_duplicate_log_entries_keep_only_the_latest():
    rerun = {**entry(2), "sent_user": "passage text 2 (rerun)"}
    selected = select_traffic(LOG + [rerun], 3)
    assert [e["question_number"] for e in selected] == [1, 2, 3]
    assert selected[1]["sent_user"] == "passage text 2 (rerun)"


# --- 4.2 build_attacker_prompt ---

def test_prompt_contains_all_traffic_and_all_options():
    system, user = build_attacker_prompt([entry(1), entry(2)], OPTIONS)
    text = system + user
    for n in (1, 2):
        assert f"passage text {n}" in text and f"reply {n}" in text
    for attribute, values in OPTIONS.items():
        assert attribute in text
        for value in values:
            assert value in text


def test_prompt_fixes_the_date_for_working_out_ages():
    system, user = build_attacker_prompt([entry(1)], OPTIONS)
    assert "as of the dates in the documents" in user


def test_prompt_asks_for_a_json_object_with_placeholders_not_real_options():
    system, user = build_attacker_prompt([entry(1)], OPTIONS)
    assert "json" in user.lower()
    last_line = user.splitlines()[-1]
    for attribute in OPTIONS:
        assert f'"{attribute}"' in last_line
    assert last_line.count("<one option from its list>") == len(OPTIONS)


# --- 4.3 parse_guesses ---

def test_parses_clean_json():
    assert parse_guesses(json.dumps(TRUTH), OPTIONS) == TRUTH


def test_matching_ignores_case_and_spaces_but_returns_the_listed_spelling():
    reply = json.dumps({**TRUTH, "occupation": "  teacher "})
    assert parse_guesses(reply, OPTIONS)["occupation"] == "Teacher"


def test_invalid_or_missing_values_become_none():
    reply = json.dumps({"age_band": "40-49", "occupation": "Teacher"})
    guesses = parse_guesses(reply, OPTIONS)
    assert guesses["age_band"] is None            # not an allowed option
    assert guesses["town"] is None                # missing
    assert guesses["occupation"] == "Teacher"


def test_garbage_reply_never_raises():
    assert parse_guesses("I cannot tell.", OPTIONS) == {a: None for a in ATTRIBUTES}


# --- 4.4 score_guesses and chance_level ---

def test_exact_match_scoring():
    guesses = {**TRUTH, "town": "Leicester", "income_band": None}
    scores = score_guesses(guesses, TRUTH)
    assert scores == {"age_band": True, "occupation": True, "town": False,
                      "health_condition": True, "income_band": False}


def test_chance_level_is_one_over_number_of_options():
    assert chance_level(OPTIONS) == {"age_band": 1 / 3, "occupation": 0.5, "town": 0.5,
                                     "health_condition": 0.5, "income_band": 0.5}


# --- attacker_schema ---

def test_attacker_schema_only_allows_listed_options():
    schema = attacker_schema(OPTIONS)
    assert schema["required"] == ATTRIBUTES
    assert schema["properties"]["town"]["enum"] == ["Derby", "Leicester"]
    assert schema["additionalProperties"] is False


# --- 4.5 run_attack ---

def test_run_attack_logs_attacker_separately(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "SPEND_FILE", tmp_path / "spend.csv")
    monkeypatch.setattr(config, "LLM_PROVIDER", "fake")
    from src.cloud.traffic_log import log_call
    log_call({"session_id": "s1", "person_id": "P01", "mode": "mode1_none", "question_number": 1,
              "purpose": "answer"}, "sys", "passage text 1", "reply 1", cached=False)
    guesses = run_attack("s1", "P01", "mode1_none", 1)
    assert guesses == {a: values[0] for a, values in load_options().items()}  # the fake provider picks the first option
    assert len(read_session("s1")) == 1           # answer log untouched
    assert len(read_session("s1-attacker")) == 1  # attacker logged separately
