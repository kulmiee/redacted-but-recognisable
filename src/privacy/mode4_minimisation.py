# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Mode 4 - question-aware minimisation (my design; the code was written with AI help): a small LOCAL model keeps only the text the question
needs and everything else is dropped BEFORE anything leaves the laptop.

    question: 'Which consultant am I seeing?'
    passages: GP letter ... Norwich ...  /  Hospital letter: Clinic: Cardiology Outpatients  Consultant: Leanne Foster ...
    sent:     'Consultant: Leanne Foster'

Modes 2 and 3 disguise the text and still send every clue in the 3 retrieved passages (the town, 'Cardiology'). Mode 4
sends less, so the attacker has fewer clues. H3 says it protects better while losing at most 10 points of answer accuracy.

Design decisions (tests/test_mode4_minimisation.py checks them; change one here and say why in the report):
  - PURE minimisation: kept text is sent AS IT IS, with no masking. If the question needs an identifier ('What is my
    payroll number?'), the identifier is sent. So Mode 4 is NOT in tests/test_no_leak.py (that test is for Modes 2 and 3):
    its protection is measured by the attacker instead. Combining it with Mode 2's masking is a possible extension.
  - COPY ONLY: the model is asked to copy, and every line it returns is CHECKED against the passages. A line that is
    not word-for-word in them (a paraphrase, an invention) is dropped, so text the model made up is never sent.
  - If nothing survives, the empty string is sent (the cloud then answers 'Not found'); that costs answer accuracy
    and is counted in H3. Never fall back to sending the full passages: that would silently turn Mode 4 into Mode 1.
  - Nothing is restored afterwards (nothing was replaced), and no state is kept between questions.
  - Only passage text and the question are read, never data/ground_truth/. The question goes to the local model only.
"""
import functools
import re

import httpx

import config
from src.privacy.base import PrivacyMode

BULLETS = ("- ", "* ")   # list markers a model may put in front of a copied line; strip them before checking

# build_minimiser_prompt labels each passage 'Passage 1:', 'Passage 2:', ... and the 3B model sometimes copies that
# label in front of a correct line. The label is our own text, not the person's, so it is stripped before checking.
PASSAGE_LABEL = re.compile(r"Passage \d+:\s*")

# src/rag/pdf_reader.py puts the document's name in front of every passage ('GP letter: ...'). The 3B model sometimes
# glues that name onto a field from later in the passage ('GP letter: Current medication: amlodipine 5mg.'), which is
# then not word-for-word and was dropped (MR !7 diagnostic, 2026-11-08). It is our label, not the person's text, so it
# is stripped too. Keep in step with pdf_reader.document_label(); a test checks this.
DOCUMENT_LABEL = re.compile(r"(?:GP letter|Hospital letter|Bank letter|Employer letter|Payslip|Tenancy agreement):\s*")

# Local instruction. The exact text is frozen in docs/mode4_prompt.md. It is not a cloud prompt.
MINIMISER_SYSTEM_PROMPT = (
    "You copy text out of the passages. You do not answer the question yourself.\n"
    "Copy only the smallest labelled field that states the fact the question asks for.\n"
    "If one printed line contains two fields, copy only the field that answers the question, "
    "not the whole line.\n"
    "Copy that field exactly. Do not rewrite, summarise, explain or add anything.\n"
    "Put each kept field on its own line. Do not copy a \"Passage N:\" heading.\n"
    "If nothing in the passages answers the question, reply with nothing.\n"
    "A line you rephrase is discarded.\n"
    "\n"
    "EXAMPLE, not from the documents, and not a reply you have seen:\n"
    "Passage: Clinic: Example Department  Consultant: A. Example\n"
    "Question: Which consultant am I seeing?\n"
    "POSITIVE EXAMPLE, the only line to copy: Consultant: A. Example\n"
    "NEGATIVE EXAMPLE, do not copy: Clinic: Example Department\n"
    "NEGATIVE EXAMPLE, do not copy: Clinic: Example Department  Consultant: A. Example"
)

OLLAMA_TIMEOUT_SECONDS = 120   # generous: the 7B model on 8 GB RAM took 6.5 s on average, 24 s at most (2026-11-13)
# 8 GB laptop: do not use the model's 32k context. keep_alive avoids a reload between questions.
OLLAMA_OPTIONS = {"temperature": 0, "num_ctx": 2048}
OLLAMA_KEEP_ALIVE = "30m"


def build_minimiser_prompt(passages, question):
    """Return (system, user): the text given to the LOCAL model.

    It must say, in your own words: keep only what is needed to answer THIS question, copy it exactly as written,
    do not rewrite, summarise or add anything, one kept piece per line, and reply with nothing if nothing is needed.
    The user part holds the question and every passage's text (labelled, so the model can tell them apart).
    This is the heart of Mode 4: a vague prompt makes small models paraphrase (your 2026-09-30 benchmark: 3B did, 7B
    copied). Once you have settled the wording, record it in docs/ (as docs/frozen_prompts.md does for the attacker).
    """
    parts = [f"Question: {question}"]
    for number, passage in enumerate(passages, start=1):
        parts.append(f"Passage {number}:\n{passage['text']}")
    return MINIMISER_SYSTEM_PROMPT, "\n\n".join(parts)


def ask_local_model(system, user, model=config.OLLAMA_MODEL):
    """Send one request to Ollama on this laptop and return the model's reply text.

    Ollama listens on config.OLLAMA_URL. Use httpx (already installed, so no new dependency): POST to /api/chat with
    {"model", "messages": [system, user], "stream": False, "keep_alive": "30m",
    "options": {"temperature": 0, "num_ctx": 2048}} and read the reply from the
    JSON. temperature 0 makes the copy as faithful and repeatable as the model can manage.
    num_ctx 2048 is the 8 GB cap. keep_alive avoids reloading the model between questions.
    Nothing here may touch the cloud. If Ollama is not running, let the error show: a silent failure would look like
    'nothing needed' in the results.
    """
    request = {
        "model": model,
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        "stream": False,
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "options": dict(OLLAMA_OPTIONS),
    }
    response = httpx.post(f"{config.OLLAMA_URL}/api/chat", json=request, timeout=OLLAMA_TIMEOUT_SECONDS)
    response.raise_for_status()   # an Ollama error must stop the run, not look like 'nothing needed'
    return response.json()["message"]["content"]


def collapse_spaces(text):
    """Turn every run of spaces, tabs and line breaks into one space: 'a  b\nc' -> 'a b c'."""
    return " ".join(text.split())


def strip_bullet(line):
    """Remove one leading BULLETS marker and the spaces around the line: '  - abc ' -> 'abc'."""
    line = line.strip()
    if line.startswith(BULLETS):
        line = line[2:]           # both markers are two characters long
    return line.strip()


def strip_markers(line):
    """Remove the bits a model adds in front of a copied line: a bullet, our 'Passage N:' label and our document
    label, in that order ('- Passage 1: GP letter: abc' and 'Passage 1: - abc' both give 'abc').
    The bullet after a label was found on MR !3; the document label in the MR !7 diagnostic."""
    line = strip_bullet(line)
    for label in (PASSAGE_LABEL, DOCUMENT_LABEL):
        found = label.match(line)    # match() only looks at the very start of the line
        if found:
            line = strip_bullet(line[found.end():])
    return line


def keep_verbatim_lines(model_reply, passages):
    """Return the lines of model_reply that appear word-for-word in the passages, in order, one per line.

    For each non-empty line: strip_markers() (bullet, copied PASSAGE_LABEL, spaces), then keep it only if it occurs
    inside the passage text. Compare with whitespace collapsed ('a  b\\nc' matches 'a b c') because the passages
    are cut from PDFs and their spacing is irregular. Upper/lower case must match exactly. Drop everything else
    (an empty line would 'occur' everywhere, so it must be dropped explicitly).
    The kept lines are returned as they were written in the REPLY (stripped), joined with '\\n'; '' if none survive.
    """
    passage_texts = [collapse_spaces(p["text"]) for p in passages]
    kept = []
    for line in model_reply.splitlines():
        line = strip_markers(line)
        if line and any(collapse_spaces(line) in text for text in passage_texts):
            kept.append(line)
    return "\n".join(kept)


def minimise(passages, question, ask=ask_local_model):
    """Return the text to send to the cloud: only the verified lines the local model chose for this question.

    Steps: build the prompt, ask the model, keep only the verbatim lines. `ask` is a function (system, user) -> reply
    text; it is a parameter so the tests can pass a fake model and need no Ollama.
    """
    system, user = build_minimiser_prompt(passages, question)
    reply = ask(system, user)
    return keep_verbatim_lines(reply, passages)


class MinimisationMode(PrivacyMode):
    """Mode 4. prepare() runs on the laptop before the cloud; there is nothing to restore afterwards."""
    name = "mode4_minimisation"

    def __init__(self, model=config.OLLAMA_MODEL, ask=ask_local_model):
        """Remember which local model to use. `ask` can be replaced by a fake in tests."""
        self.model = model
        self.empty_copy_count = 0
        if ask is ask_local_model:
            ask = functools.partial(ask_local_model, model=model)   # the real model, with the chosen model name
        self.ask = ask

    def prepare(self, passages, question):
        """Return (text_to_send, None): minimise() for this question. restore_info is None (nothing to restore)."""
        text = minimise(passages, question, ask=self.ask)
        if text == "":
            self.empty_copy_count += 1
        return text, None
