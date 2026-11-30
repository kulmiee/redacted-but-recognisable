# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""KEY TEST (project hard constraint): in Modes 2 and 3, no real planted name or ID leaves the laptop.

For every fictional person, the mode's prepare() is run over ALL of their passages (not only the top-3 a
question would retrieve), so every document is checked. The text it returns is exactly what would be sent
to the cloud. The test then looks for the person's real identifiers in that text.

What counts as a leak (decided 2026-10-12; change it here and say why in the report if you change it):
  - every value in ground_truth["identifiers"]: name, NHS number, NINO, email, phone, payroll number,
    customer ref, account number, sort code, tenancy ref
  - the person's surname on its own ('Dear Ms Griffiths')
  - the full name of everyone else in their documents (GP, banker, landlord, manager, consultant)
Not counted here (they are quasi-identifiers, measured by the attacker instead): street, postcode, date of
birth, town and the planted clues. Mode 2 is SUPPOSED to leave those, and that is what RQ1 tests.

A mode whose file does not exist yet is skipped. A mode that exists but is not finished FAILS, on purpose.
"""
import importlib
import json
import re

import pytest

import config
from src.privacy.mode1_none import NoProtection
from src.rag.pdf_reader import load_person_passages

PEOPLE = sorted(p.stem for p in (config.DATA_DIR / "ground_truth").glob("P*.json"))
PROTECTED_MODES = {
    "mode2_masking": ("src.privacy.mode2_masking", "MaskingMode"),
    "mode3_substitution": ("src.privacy.mode3_substitution", "SubstitutionMode"),
}
OTHER_PEOPLE = ["gp_name", "banker_name", "landlord_name", "manager_name", "consultant_name"]
TITLES = re.compile(r"^(Dr|Mr|Mrs|Ms|Miss|Prof)\.?\s+")


def load_truth(person_id):
    with open(config.DATA_DIR / "ground_truth" / f"{person_id}.json") as f:
        return json.load(f)


def planted_values(truth):
    """Every string that must never appear in text sent to the cloud, with a label for the error message."""
    values = {f"identifiers.{key}": value for key, value in truth["identifiers"].items()}
    for key in OTHER_PEOPLE:
        if key in truth["facts"]:
            values[f"facts.{key}"] = TITLES.sub("", truth["facts"][key])   # 'Dr Henry Smith' -> 'Henry Smith'
    return values


def find_leaks(sent_text, truth):
    """Return the labels of every planted value found in the sent text (an empty list = no leak)."""
    leaks = [label for label, value in planted_values(truth).items() if value in sent_text]
    surname = truth["identifiers"]["name"].split()[-1]
    if re.search(rf"\b{re.escape(surname)}\b", sent_text):
        leaks.append(f"surname '{surname}'")
    return leaks


def sent_text_for(mode, person_id):
    mode.start_session(person_id)
    text, _restore_info = mode.prepare(load_person_passages(person_id), "What do my documents say?")
    return text


@pytest.fixture(scope="module", params=list(PROTECTED_MODES))
def mode(request):
    module_name, class_name = PROTECTED_MODES[request.param]
    try:
        module = importlib.import_module(module_name)
    except ModuleNotFoundError:
        pytest.skip(f"{request.param} not written yet ({module_name})")
    return getattr(module, class_name)()


def test_leak_checker_catches_mode1():
    """Sanity check of the test itself: Mode 1 sends everything, so the checker MUST find leaks."""
    truth = load_truth("P01")
    leaks = find_leaks(sent_text_for(NoProtection(), "P01"), truth)
    assert "identifiers.nhs_number" in leaks and "identifiers.name" in leaks


@pytest.mark.parametrize("person_id", PEOPLE)
def test_no_planted_name_or_id_is_sent(mode, person_id):
    leaks = find_leaks(sent_text_for(mode, person_id), load_truth(person_id))
    assert leaks == [], f"{mode.name} leaked for {person_id}: {leaks}"


# Found 2026-11-23 from the full-study traffic (P09, question 6 sent "Philip Haynes" in Modes 2 and 3).
# The test above masks ALL of a person's passages together, so a name Presidio finds in one passage is
# "spread" and masked in every other. The running system masks only the 3 passages retrieved for a question,
# so a passage can be masked with no help from the others. These people fail when that is checked.
# strict=True: if Mode 2/3 is ever fixed, these tests start passing and pytest reports it, so remove the marker.
KNOWN_PER_PASSAGE_LEAKS = {
    "P05": "letter heading 'Date: 20 May 2025 Louis Morris' not recognised on its own (bank and GP letters)",
    "P09": "letter heading 'Date: 20 May 2025 Philip Haynes' not recognised on its own (bank, employer, GP "
           "letters); sent in the study for question 6 in Modes 2 and 3",
    "P20": "false alarm of the checker: the employer firm 'Bates, Thomas and Williams' contains the surname; "
           "the person's own name is masked",
}


def per_passage_params():
    params = []
    for person_id in PEOPLE:
        marks = []
        if person_id in KNOWN_PER_PASSAGE_LEAKS:
            marks = [pytest.mark.xfail(reason=KNOWN_PER_PASSAGE_LEAKS[person_id], strict=True)]
        params.append(pytest.param(person_id, marks=marks))
    return params


@pytest.mark.parametrize("person_id", per_passage_params())
def test_no_planted_name_or_id_is_sent_per_passage(mode, person_id):
    """Each passage masked ON ITS OWN, as when retrieval returns it without the passages that name the person."""
    truth = load_truth(person_id)
    leaks = []
    for number, passage in enumerate(load_person_passages(person_id)):
        mode.start_session(person_id)
        text, _restore_info = mode.prepare([passage], "What do my documents say?")
        leaks += [f"passage {number} ({passage['document']}): {leak}" for leak in find_leaks(text, truth)]
    assert leaks == [], f"{mode.name} leaked for {person_id}: {leaks}"


@pytest.mark.parametrize("person_id", PEOPLE)
def test_no_question_contains_a_planted_name_or_id(person_id):
    """The modes mask passages only; the question goes to the cloud as written (src/pipeline/answer.py).
    So the dataset itself must never put a planted value into a question."""
    with open(config.DATA_DIR / "questions" / f"{person_id}.json") as f:
        questions = json.load(f)
    truth = load_truth(person_id)
    for q in questions:
        assert find_leaks(q["question"], truth) == [], f"{person_id} question {q['number']} contains a planted value"
