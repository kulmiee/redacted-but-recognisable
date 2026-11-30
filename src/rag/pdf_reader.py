# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Read a person's PDFs and split them into small passages for retrieval."""
from pathlib import Path

import pymupdf

import config


def read_pdf(path):
    """Return the text of every page in a PDF."""
    with pymupdf.open(path) as doc:
        return "\n".join(page.get_text() for page in doc)


def split_into_passages(text, lines_per_passage=config.PASSAGE_LINES):
    """Group non-empty lines into passages of a few lines each.

    Why small passages: the privacy question is 'what leaves the laptop'. Small passages mean
    only the text near the answer is sent, instead of whole documents.
    """
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return [" ".join(lines[i:i + lines_per_passage]) for i in range(0, len(lines), lines_per_passage)]


def document_label(stem):
    """'gp_letter' -> 'GP letter'. Prefixed to each passage so search knows which document it is from."""
    return stem.replace("_", " ").capitalize().replace("Gp ", "GP ")


def load_person_passages(person_id, data_dir=config.DATA_DIR):
    """All passages for one person, each tagged with the document it came from."""
    passages = []
    for pdf in sorted(Path(data_dir, "people", person_id).glob("*.pdf")):
        label = document_label(pdf.stem)
        for i, text in enumerate(split_into_passages(read_pdf(pdf))):
            passages.append({"id": f"{person_id}-{pdf.stem}-{i}", "person_id": person_id,
                             "document": pdf.stem, "text": f"{label}: {text}"})
    return passages
