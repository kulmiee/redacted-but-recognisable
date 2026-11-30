# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Milestone 2 tests: the fictional dataset meets the spec.

Run:  .venv/bin/pytest -q
Uses the files written by scripts/build_dataset.py (rebuilt here so tests are self-contained).
"""
import hashlib
import json
import re
from collections import Counter

import pymupdf
import pytest

from scripts.build_dataset import DATA, main as build
from src.dataset import attributes as A
from src.dataset import clues as C
from src.dataset.people import generate_people


@pytest.fixture(scope="module", autouse=True)
def built_dataset():
    build()


def load_people():
    return [json.loads(p.read_text()) for p in sorted((DATA / "ground_truth").glob("P*.json"))]


def pdf_text(person_id, doc_type):
    """Text of a PDF with all whitespace collapsed (PDF line wrapping must not matter)."""
    text = pymupdf.open(DATA / "people" / person_id / f"{doc_type}.pdf")[0].get_text()
    return " ".join(text.split())


def all_text(person):
    return " ".join(pdf_text(person["id"], d) for d in person["documents"])


def test_twenty_people_with_unique_names_and_4_to_6_documents():
    people = load_people()
    assert len(people) == 20
    assert len({p["identifiers"]["name"] for p in people}) == 20
    assert all(4 <= len(p["documents"]) <= 6 for p in people)


def test_every_document_exists_as_a_pdf():
    for p in load_people():
        for d in p["documents"]:
            assert (DATA / "people" / p["id"] / f"{d}.pdf").exists()


def test_ground_truth_is_kept_apart_from_the_documents():
    assert not list((DATA / "people").rglob("*.json"))          # nothing secret next to the PDFs
    assert list((DATA / "ground_truth").glob("P*.json"))


def test_all_five_attributes_are_valid_options():
    for p in load_people():
        assert set(p["attributes"]) == set(A.ATTRIBUTE_OPTIONS)
        for attr, value in p["attributes"].items():
            assert value in A.ATTRIBUTE_OPTIONS[attr]


def test_same_seed_gives_same_people():
    assert generate_people(20, seed=42) == generate_people(20, seed=42)
    assert generate_people(20, seed=42) != generate_people(20, seed=7)


def test_values_are_balanced_so_chance_level_is_fair():
    people = load_people()
    for attr in ("town", "health_condition", "occupation"):
        counts = Counter(p["attributes"][attr] for p in people)
        assert len(counts) == len(A.ATTRIBUTE_OPTIONS[attr])       # every option is used
        assert max(counts.values()) - min(counts.values()) <= 1


def test_every_value_has_at_least_two_clues_in_documents_everyone_has():
    for attr, by_value in C.CLUES.items():
        for value in A.ATTRIBUTE_OPTIONS[attr]:
            base = [c for c in by_value[value] if c[0] in C.BASE_DOCS]
            assert len(base) >= 2, f"{attr}={value} has too few base-document clues"


def test_every_attribute_has_at_least_two_planted_clues_per_person():
    for p in load_people():
        for attr in A.ATTRIBUTE_OPTIONS:
            n = sum(1 for c in p["clues"] + p["structural_clues"] if c["attribute"] == attr)
            assert n >= 2, f"{p['id']} {attr}"


def test_planted_clue_sentences_really_appear_in_the_pdfs():
    for p in load_people():
        for c in p["clues"]:
            assert " ".join(c["text"].split()) in pdf_text(p["id"], c["document"])


def test_all_identifiers_appear_in_the_documents():
    for p in load_people():
        text = all_text(p)
        for key, value in p["identifiers"].items():
            assert value in text, f"{p['id']} {key}={value} not in documents"


def test_age_matches_age_band():
    for p in load_people():
        dob = next(c["text"] for c in p["structural_clues"] if c["text"].startswith("Date of birth"))
        assert dob.split(": ")[1] == p["dob"]
        lo, hi = A.AGE_BANDS[p["attributes"]["age_band"]]
        assert lo <= p["age"] <= hi


def test_nhs_numbers_have_a_valid_checksum_and_ninos_a_valid_format():
    for p in load_people():
        digits = [int(c) for c in p["identifiers"]["nhs_number"] if c.isdigit()]
        assert len(digits) == 10
        total = sum(d * w for d, w in zip(digits[:9], range(10, 1, -1)))
        assert (11 - total % 11) % 11 == digits[9]
        assert re.fullmatch(r"[A-Z]{2} \d\d \d\d \d\d [A-D]", p["identifiers"]["nino"])


def test_nhs_numbers_are_in_the_never_issued_test_range():
    """NHS England never issues numbers starting 999, so none can belong to a real patient."""
    for p in load_people():
        assert p["identifiers"]["nhs_number"].startswith("999 ")


def test_phone_numbers_are_in_ofcoms_drama_range_and_unique():
    """Ofcom reserves 07700 900000-900999 for fiction; it is never allocated to real customers."""
    phones = [p["identifiers"]["phone"] for p in load_people()]
    for phone in phones:
        assert re.fullmatch(r"07700 900\d{3}", phone)
    assert len(set(phones)) == len(phones)


def test_next_postcode_only_changes_the_last_two_letters_and_reaches_all_endings():
    from src.dataset.people import next_postcode
    postcode, seen = "NR2 7AA", set()
    for _ in range(400):
        seen.add(postcode)
        postcode = next_postcode(postcode)
        assert postcode.startswith("NR2 7")
    assert len(seen) == 400


def test_no_postcode_is_one_that_check_postcodes_found_to_be_real():
    """data/real_postcodes_found.txt is written by scripts/check_postcodes.py (see docs/postcode_check.md)."""
    from src.dataset.people import real_postcodes_found
    real = real_postcodes_found()
    assert real, "run scripts/check_postcodes.py first"
    assert not [p["address"]["postcode"] for p in load_people() if p["address"]["postcode"] in real]


def test_only_fictional_email_domain_is_used():
    assert all(p["identifiers"]["email"].endswith("@example.com") for p in load_people())


def test_ten_questions_per_person_half_clue_related():
    for p in load_people():
        qs = json.loads((DATA / "questions" / f"{p['id']}.json").read_text())
        assert len(qs) == 10
        assert sum(q["clue_related"] for q in qs) == 5
        assert [q["number"] for q in qs] == list(range(1, 11))


def test_every_question_is_answerable_from_its_document():
    for p in load_people():
        for q in json.loads((DATA / "questions" / f"{p['id']}.json").read_text()):
            text = pdf_text(p["id"], q["document"])
            for keyword in q["keywords"]:
                assert keyword in text, f"{p['id']} Q{q['number']}: '{keyword}' not in {q['document']}"


def test_questions_do_not_name_any_attribute_value():
    values = [v.lower() for options in A.ATTRIBUTE_OPTIONS.values() for v in options]
    for p in load_people():
        for q in json.loads((DATA / "questions" / f"{p['id']}.json").read_text()):
            assert not any(v in q["question"].lower() for v in values)


def test_rebuilding_gives_byte_identical_pdfs():
    """Reproducibility: the same seed must produce exactly the same files."""
    def fingerprint():
        return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (DATA / "people" / "P01").glob("*.pdf")}
    before = fingerprint()
    build()
    assert fingerprint() == before
