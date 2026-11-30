# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Measure how often Mode 2's name detection is right on the 20 fictional people (free: nothing is sent anywhere).

A PERSON detection counts as TRUE if every word of it belongs to a planted name (the patient, GP, banker, landlord,
manager or consultant) and FALSE otherwise (a street, a company, the word 'Email', a name that ran on into the next word).
Result of the first measurement, before tidy_person() existed: 133 of 324 detections false. See docs/name_detection.md.

Usage:  .venv/bin/python -m scripts.measure_name_detection
"""
import collections
import json
import re

import config
from src.privacy import mode2_masking as m2
from src.rag.pdf_reader import load_person_passages

TITLES = re.compile(r"^(Dr|Mr|Mrs|Ms|Miss|Prof)\.?\s+")
OTHERS = ["gp_name", "banker_name", "landlord_name", "manager_name", "consultant_name"]


def planted_names(truth):
    """Every planted person's name without title, e.g. 'Dr Henry Smith' -> 'Henry Smith'."""
    names = {truth["identifiers"]["name"]}
    names.update(TITLES.sub("", truth["facts"][key]) for key in OTHERS if key in truth["facts"])
    return names


def main():
    analyzer = m2.build_analyzer()
    count = collections.Counter()
    false_values = collections.Counter()
    people_with_false = 0
    for path in sorted((config.DATA_DIR / "ground_truth").glob("P*.json")):
        names = planted_names(json.loads(path.read_text()))
        words = {word for name in names for word in name.split()}
        had_false = False
        for passage in load_person_passages(path.stem):
            text = passage["text"]
            for start, end, kind in m2.find_entities(analyzer, text):
                if kind != "PERSON":
                    continue
                value = text[start:end]
                if value in names or all(word in words for word in value.split()):
                    count["true"] += 1
                else:
                    count["false"] += 1
                    false_values[value] += 1
                    had_false = True
        people_with_false += had_false
    total = count["true"] + count["false"]
    print(f"PERSON detections: {total}  true: {count['true']}  false: {count['false']} ({count['false'] / total:.0%})")
    print(f"People with at least one false detection: {people_with_false} / 20")
    print("Most common false detections:", false_values.most_common(10))


if __name__ == "__main__":
    main()
