# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Mode 3 tests. Run just these with:   .venv/bin/pytest tests/test_mode3_substitution.py -v

The key no-leak test for all 20 people (Modes 2 and 3) is in tests/test_no_leak.py.
"""
import re

import pytest

from src.dataset.people import nhs_check_digit
from src.privacy.mode3_substitution import SubstitutionMode, pour
from src.rag.pdf_reader import load_person_passages

LETTER = [{"text": "Employee: Thomas Reed\nDear Mr Reed,\nWe confirm that Thomas Reed is paid monthly.\n"
                   "Your NHS number is 483 503 0567. Phone: 07700 900001. Payroll: EMP835911."}]


@pytest.fixture(scope="module")
def mode():
    return SubstitutionMode()


def sent_for(mode, session_id, passages=LETTER):
    mode.start_session(session_id)
    return mode.prepare(passages, "q")


# --- the helper, no Presidio ---

def test_pour_keeps_spaces_and_punctuation():
    assert pour("9992147731", "483 503 0567") == "999 214 7731"
    assert pour("AB123456C", "QQ 12 34 56 C") == "AB 12 34 56 C"


def test_pour_gives_none_if_the_counts_differ():
    assert pour("12345", "483 503 0567") is None


# --- restoring, no Presidio ---

def test_restore_swaps_fakes_back_in_one_pass(mode):
    info = {"Alice Walker": "Thomas Reed", "Walker": "Reed"}
    assert mode.restore("Alice Walker wrote to Walker.", info) == "Thomas Reed wrote to Reed."


def test_restore_does_not_chain(mode):
    """A restored real value that equals another fake must not be swapped a second time."""
    assert mode.restore("Ann met Bob", {"Ann": "Bob", "Bob": "Cat"}) == "Bob met Cat"


def test_restore_leaves_text_without_fakes_alone(mode):
    assert mode.restore("Nothing to restore.", {"Alice": "Ruth"}) == "Nothing to restore."


# --- real Presidio ---

def test_real_values_are_gone_and_clues_stay(mode):
    sent, _ = sent_for(mode, "s1")
    for real in ["Thomas Reed", "Reed", "483 503 0567", "07700 900001", "EMP835911"]:
        assert real not in sent
    assert "is paid monthly" in sent


def test_nhs_fake_is_in_the_999_range_with_a_valid_check_digit(mode):
    sent, _ = sent_for(mode, "s1")
    fake = re.search(r"NHS number is (\d{3} \d{3} \d{4})", sent).group(1)
    digits = [int(c) for c in fake if c.isdigit()]
    assert fake.startswith("999") and fake != "483 503 0567"
    assert nhs_check_digit(digits[:9]) == digits[9]


def test_phone_fake_is_in_ofcoms_fiction_range(mode):
    sent, _ = sent_for(mode, "s1")
    assert re.search(r"Phone: 07700 900\d{3}\.", sent)


def test_payroll_fake_keeps_its_letters_and_shape(mode):
    sent, _ = sent_for(mode, "s1")
    assert re.search(r"Payroll: EMP\d{6}\.", sent) and "EMP835911" not in sent


def test_the_surname_alone_uses_the_surname_of_the_fake_full_name(mode):
    sent, _ = sent_for(mode, "s1")
    fake_full = re.search(r"Employee: (\w+ \w+)", sent).group(1)
    assert f"Dear Mr {fake_full.split()[1]}," in sent
    assert sent.count(fake_full) == 2          # 'Employee: ...' and 'We confirm that ...'


def test_same_session_id_gives_the_same_fakes(mode):
    assert sent_for(mode, "same")[0] == sent_for(mode, "same")[0]


def test_different_session_ids_give_different_fakes(mode):
    assert sent_for(mode, "one")[0] != sent_for(mode, "two")[0]


def test_same_real_value_has_the_same_fake_across_questions_in_one_session(mode):
    mode.start_session("across")
    first, _ = mode.prepare(LETTER, "q1")
    second, _ = mode.prepare(LETTER, "q2")
    assert first == second


def test_end_session_discards_the_swap_table(mode):
    sent_for(mode, "s1")
    assert mode.fake_for
    mode.end_session()
    assert mode.fake_for == {}
    assert mode.full_name_of == {} and mode.text == ""


def test_two_people_with_the_same_surname_do_not_share_a_fake_surname(mode):
    passages = [{"text": "Employee: Thomas Reed\nDear Sarah Reed,\nYour pay is confirmed, Mr Reed."}]
    sent_for(mode, "same-surname", passages)
    assert mode.full_name_of == {}           # 'Reed' alone is ambiguous, so it is not tied to either fake


def test_restore_after_prepare_gives_back_the_original_text(mode):
    passages = load_person_passages("P01")
    mode.start_session("round-trip")
    sent, info = mode.prepare(passages, "q")
    assert mode.restore(sent, info) == "\n\n".join(p["text"] for p in passages)


def test_the_first_name_alone_uses_the_first_name_of_the_fake_full_name(mode):
    passages = [{"text": "Employee: Thomas Reed\nDear Thomas,\nThomas Reed is paid monthly."}]
    sent, table = sent_for(mode, "first-name", passages)
    fake_full = next(fake for fake, real in table.items() if real == "Thomas Reed")
    assert "Thomas" not in sent
    assert f"Dear {fake_full.split()[0]}," in sent
