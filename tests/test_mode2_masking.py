# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Mode 2 tests (project plan step 5.1, 5.3). Run just these with:

    .venv/bin/pytest tests/test_mode2_masking.py -v

The first group uses hand-made entity lists, so it tests YOUR logic without Presidio.
The second group runs real Presidio (slower: loads the spaCy model once).
The key no-leak test for all 20 people is in tests/test_no_leak.py.
"""
import re

import pytest

from src.privacy import mode2_masking as m2
from src.privacy.mode1_none import NoProtection
from src.rag.pdf_reader import load_person_passages


def spans(text, value, entity_type):
    """Every occurrence of value in text as (start, end, entity_type) - a stand-in for find_entities()."""
    return [(m.start(), m.end(), entity_type) for m in re.finditer(re.escape(value), text)]


# --- your logic, no Presidio ---

def test_first_tag_of_a_type_is_number_1():
    assert m2.make_tag("PERSON", {}) == "<PERSON_1>"


def test_tags_count_per_entity_type():
    tag_for = {"Ruth Griffiths": "<PERSON_1>", "483 503 0567": "<UK_NHS_1>"}
    assert m2.make_tag("PERSON", tag_for) == "<PERSON_2>"
    assert m2.make_tag("UK_NHS", tag_for) == "<UK_NHS_2>"
    assert m2.make_tag("EMAIL_ADDRESS", tag_for) == "<EMAIL_ADDRESS_1>"


def test_mask_replaces_an_entity_with_its_tag():
    text = "Dear Ruth Griffiths, thank you."
    tag_for = {}
    assert m2.mask(text, spans(text, "Ruth Griffiths", "PERSON"), tag_for) == "Dear <PERSON_1>, thank you."
    assert tag_for == {"Ruth Griffiths": "<PERSON_1>"}


def test_same_value_same_tag_and_new_value_next_number():
    text = "Dear Ruth Griffiths, Dr Henry Smith wrote to Ruth Griffiths."
    entities = sorted(spans(text, "Ruth Griffiths", "PERSON") + spans(text, "Henry Smith", "PERSON"))
    assert m2.mask(text, entities, {}) == "Dear <PERSON_1>, Dr <PERSON_2> wrote to <PERSON_1>."


def test_one_tag_table_is_shared_across_passages():
    tag_for = {}
    m2.mask("From Henry Smith.", spans("From Henry Smith.", "Henry Smith", "PERSON"), tag_for)
    second = "Signed, Henry Smith"
    assert m2.mask(second, spans(second, "Henry Smith", "PERSON"), tag_for) == "Signed, <PERSON_1>"


def test_text_without_entities_is_unchanged():
    clue = "Repeat prescription: amlodipine 5mg once daily. Teachers' Pension Scheme: 156.11"
    assert m2.mask(clue, [], {}) == clue


def test_restore_puts_real_values_back():
    table = {"<PERSON_1>": "Ruth Griffiths", "<UK_NHS_1>": "483 503 0567"}
    answer = "<PERSON_1>'s NHS number is <UK_NHS_1>."
    assert m2.restore_tags(answer, table) == "Ruth Griffiths's NHS number is 483 503 0567."


def test_restore_leaves_text_without_tags_alone():
    assert m2.restore_tags("Not found", {"<PERSON_1>": "Ruth Griffiths"}) == "Not found"


def test_restore_does_not_confuse_tag_1_with_tag_10():
    table = {"<PERSON_1>": "Ann", "<PERSON_10>": "Bob"}
    assert m2.restore_tags("<PERSON_10> and <PERSON_1>", table) == "Bob and Ann"


# --- with real Presidio ---

@pytest.fixture(scope="module")
def analyzer():
    return m2.build_analyzer()


def test_analyzer_finds_uk_nhs_and_nino(analyzer):
    text = "NHS number: 483 503 0567. NI number: LC 22 12 31 C."
    found = {text[start:end]: kind for start, end, kind in m2.find_entities(analyzer, text)}
    assert found.get("483 503 0567") is not None
    assert found.get("LC 22 12 31 C") == "UK_NINO"


def test_entities_are_sorted_and_do_not_overlap(analyzer):
    text = "Ruth Griffiths, NHS number 483 503 0567, phone 07317 787277, ruth.griffiths@example.com"
    entities = m2.find_entities(analyzer, text)
    assert entities == sorted(entities)
    for (_, end, _), (next_start, _, _) in zip(entities, entities[1:]):
        assert end <= next_start


def test_a_name_does_not_swallow_the_next_line(analyzer):
    text = "Patient: Ruth Griffiths\nHospital appointment: 13 October 2025"
    masked = m2.mask(text, m2.find_entities(analyzer, text), {})
    assert "\nHospital appointment" in masked


@pytest.fixture(scope="module")
def mode():
    return m2.MaskingMode()


def test_prepare_on_a_real_person_hides_ids_but_keeps_clues(mode):
    text, table = mode.prepare(load_person_passages("P01"), "What medication am I on?")
    assert "483 503 0567" not in text                 # NHS number hidden
    assert "Ruth Griffiths" not in text               # name hidden
    assert "amlodipine" in text                       # the clue survives: that is what RQ1 measures
    assert all(re.fullmatch(r"<[A-Z_]+_\d+>", tag) for tag in table)


def test_restore_after_prepare_gives_back_the_original_text(mode):
    passages = load_person_passages("P01")
    original, _ = NoProtection().prepare(passages, "q")
    masked, table = mode.prepare(passages, "q")
    assert mode.restore(masked, table) == original


# --- tidy_person: which of Presidio's name detections are kept (no Presidio) ---

def tidy(text, value, trusted=()):
    start = text.index(value)
    return m2.tidy_person(text, start, start + len(value), set(trusted))


def test_a_two_word_name_is_kept():
    assert tidy("Dear Ruth Buckley, thanks", "Ruth Buckley") is not None


def test_a_detection_straight_after_a_house_number_is_a_street_and_is_dropped():
    assert tidy("Ruth Griffiths 863 Wright Valleys", "Wright Valleys") is None


def test_a_year_before_a_name_is_not_a_house_number():
    assert tidy("Date: 20 May 2025 Mary Wilson", "Mary Wilson") is not None


def test_a_name_that_ran_on_into_the_next_word_is_cut_to_two_words():
    text = "Employee: Ruth Griffiths Payroll number"
    start, end = tidy(text, "Ruth Griffiths Payroll")
    assert text[start:end] == "Ruth Griffiths"


def test_the_title_is_left_out_of_the_span():
    text = "Consultant: Dr Leanne Foster Appointment"
    start, end = tidy(text, "Dr Leanne Foster")
    assert text[start:end] == "Leanne Foster"


def test_a_single_word_is_dropped_unless_the_label_rule_confirmed_it():
    assert tidy("You are employed as Nurse.", "Nurse") is None
    assert tidy("Dear Mr Reed,", "Reed", trusted=["Reed"]) is not None

