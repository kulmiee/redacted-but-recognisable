# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Helpers for the user interface (app/main.py). The screen lives there; the logic lives here so it can be tested.

Rules the interface keeps:
  - It writes its own logs (app-*.jsonl), never into the pilot- or study- logs, so the research data is untouched.
  - An uploaded PDF is only sent to the cloud after the user confirms it is fictional; until then the interface
    only shows, on the laptop, what WOULD be sent.
  - Everything goes through the same pipeline as the experiment (answer_question, run_attack, ask_cloud), so it is
    the real system, with its cache, budget guard and full traffic log.
"""
import html
import json
import re

import httpx
import pymupdf

import config
from src.rag.pdf_reader import document_label, split_into_passages

APP_PREFIX = "app-"
UPLOAD_ID = "UPLOAD"                         # the person id given to uploaded documents
PEOPLE = [f"P{n:02d}" for n in range(1, 21)]


def load_person(person_id):
    """Return (attributes, identifiers, questions) for one fictional person, from the answer key and question file.

    The answer key is read only to colour the screen and to mark the spy. It is never sent anywhere.
    """
    truth = json.loads((config.DATA_DIR / "ground_truth" / f"{person_id}.json").read_text())
    questions = json.loads((config.DATA_DIR / "questions" / f"{person_id}.json").read_text())
    return truth["attributes"], truth["identifiers"], questions


def app_session_id(person_id, mode_name):
    """'app-P01-mode2_masking'. The same person and mode always get the same id, so a repeated run replays free."""
    return f"{APP_PREFIX}{person_id}-{mode_name}"


def reset_session_logs(session_id):
    """Delete an interface session's log and its spy log, so a new session starts clean. Refuses any other log."""
    if not session_id.startswith(APP_PREFIX):
        raise ValueError(f"refusing to delete a log that is not the interface's: {session_id}")
    for name in (session_id, f"{session_id}-attacker"):
        path = config.LOG_DIR / f"{name}.jsonl"
        if path.exists():
            path.unlink()


def passages_from_pdf(file_name, pdf_bytes):
    """Read an uploaded PDF and cut it into passages, labelled exactly like the dataset's passages."""
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        text = "\n".join(page.get_text() for page in doc)
    stem = re.sub(r"\.pdf$", "", file_name, flags=re.IGNORECASE)
    label = document_label(re.sub(r"[^A-Za-z0-9]+", "_", stem).strip("_").lower() or "document")
    return [{"id": f"{UPLOAD_ID}-{stem}-{i}", "person_id": UPLOAD_ID, "document": stem, "text": f"{label}: {part}"}
            for i, part in enumerate(split_into_passages(text))]


def add_passages(store, passages):
    """Put passages into a PassageStore (the interface gives uploads their own temporary store)."""
    if passages:
        store.collection.upsert(
            ids=[p["id"] for p in passages],
            documents=[p["text"] for p in passages],
            embeddings=store.embed([p["text"] for p in passages]),
            metadatas=[{"person_id": p["person_id"], "document": p["document"]} for p in passages],
        )
    return len(passages)


def highlight(text, real_values=(), replacements=()):
    """Return text as safe HTML with real values marked red and tags or fakes marked blue.

    real_values: the person's real names and ID numbers (from the answer key, shown on screen only).
    replacements: tags such as <PERSON_1> or fake values the privacy mode put in.
    Longer values are marked first, so 'Ruth Griffiths' wins over 'Griffiths'.
    """
    marks = [(value, "real") for value in real_values if value] + [(value, "swap") for value in replacements if value]
    marks.sort(key=lambda m: len(m[0]), reverse=True)
    spans = []
    for value, kind in marks:
        for m in re.finditer(re.escape(value), text):
            if not any(m.start() < end and start < m.end() for start, end, _ in spans):
                spans.append((m.start(), m.end(), kind))
    out, at = [], 0
    for start, end, kind in sorted(spans):
        out.append(html.escape(text[at:start]))
        out.append(f'<mark class="{kind}">{html.escape(text[start:end])}</mark>')
        at = end
    out.append(html.escape(text[at:]))
    return "".join(out)


def count_real_values(text, real_values):
    """How many of the real values appear in the text. In Modes 2 and 3 this should be 0."""
    return sum(1 for value in real_values if value and value in text)


def spy_accuracy(scores):
    """Share of the five secrets guessed right: {'town': True, ...} -> 0.0 to 1.0."""
    return sum(scores.values()) / len(scores) if scores else 0.0


def ollama_ready(model=config.OLLAMA_MODEL):
    """True if Ollama is running on this laptop and has the Mode 4 model. Never raises."""
    try:
        tags = httpx.get(f"{config.OLLAMA_URL}/api/tags", timeout=2).json()
    except (httpx.HTTPError, ValueError):
        return False
    return any(m.get("name") == model for m in tags.get("models", []))
