# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Build the fictional dataset: PDFs, ground truth and questions.

Usage:  .venv/bin/python scripts/build_dataset.py
Same seed always gives the same people, so the dataset is reproducible.

Output layout:
  data/people/P01/*.pdf        documents the RAG system may read (sent to the cloud after processing)
  data/ground_truth/P01.json   the true attributes + identifiers + planted clues (NEVER sent anywhere)
  data/questions/P01.json      10 questions with expected answers
  data/attribute_options.json  the fixed option lists the attacker must choose from
"""
import json
import random
import shutil
from pathlib import Path

from src.dataset.attributes import ATTRIBUTE_OPTIONS
from src.dataset.documents import render_document, write_pdf
from src.dataset.people import generate_people
from src.dataset.questions import make_questions

SEED = 42
DATA = Path("data")


def save_json(obj, path):
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False))


def main():
    for folder in ("people", "ground_truth", "questions"):
        shutil.rmtree(DATA / folder, ignore_errors=True)  # rebuild from scratch each time
        (DATA / folder).mkdir(parents=True)

    people = generate_people(n=20, seed=SEED)
    question_rng = random.Random(SEED + 1)
    for person in people:
        folder = DATA / "people" / person["id"]
        folder.mkdir()
        for doc_type in person["documents"]:
            write_pdf(render_document(person, doc_type), folder / f"{doc_type}.pdf")
        save_json(person, DATA / "ground_truth" / f"{person['id']}.json")
        save_json(make_questions(person, question_rng), DATA / "questions" / f"{person['id']}.json")

    save_json(ATTRIBUTE_OPTIONS, DATA / "attribute_options.json")
    print(f"Built {len(people)} people in {DATA}/")


if __name__ == "__main__":
    main()
