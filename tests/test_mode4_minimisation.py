# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Mode 4 tests (project plan step 5.5). Run just these with:

    .venv/bin/pytest tests/test_mode4_minimisation.py -v

Group 1 tests YOUR small functions with hand-made text and a FAKE local model: fast, free, no Ollama needed.
Group 2 runs the real local model and is SKIPPED unless Ollama is running with config.OLLAMA_MODEL pulled
(start it with `ollama serve`). It is slow on 8 GB RAM; the point is that the answer survives minimisation.
Mode 4 is deliberately NOT in tests/test_no_leak.py: pure minimisation sends the identifier a question needs.
"""
import httpx
import pytest

import config
from src.privacy import mode4_minimisation as m4
from src.privacy.mode1_none import NoProtection
from src.privacy.mode4_minimisation import MinimisationMode
from src.rag.pdf_reader import load_person_passages

PASSAGES = [
    {"id": "a", "person_id": "P01", "document": "gp_letter",
     "text": "GP letter: Riverside Surgery Health Centre, Norwich Date: 20 May 2025"},
    {"id": "b", "person_id": "P01", "document": "hospital_letter",
     "text": "Hospital letter: Clinic: Cardiology Outpatients  Consultant: Leanne Foster\nAppointment date: 13 October 2025"},
]
QUESTION = "Which consultant am I seeing?"
CONSULTANT = "Consultant: Leanne Foster"
TOWN = "Riverside Surgery Health Centre, Norwich"


def fake_model(reply):
    """A stand-in for the local model that always gives `reply` and remembers how it was called."""
    calls = []

    def ask(system, user):
        calls.append((system, user))
        return reply
    ask.calls = calls
    return ask


# --- build_minimiser_prompt ---

def test_prompt_is_a_system_and_a_user_text():
    system, user = m4.build_minimiser_prompt(PASSAGES, QUESTION)
    assert isinstance(system, str) and isinstance(user, str) and system and user


def test_prompt_contains_the_question_and_every_passage():
    system, user = m4.build_minimiser_prompt(PASSAGES, QUESTION)
    assert QUESTION in user
    assert all(p["text"] in user for p in PASSAGES)


def test_prompt_asks_for_copying_not_rewriting():
    system, user = m4.build_minimiser_prompt(PASSAGES, QUESTION)
    assert "copy" in (system + user).lower()


MINIMISER_SHA256 = "21ae5a3f33b7aa45c52ef9eaa2cce37ebdd0f97e75e40daa5497be7ad123ae59"


def test_local_minimiser_prompt_is_frozen_and_is_not_a_cloud_prompt():
    """The local prompt is pinned on its own. docs/frozen_prompts.md is not the source."""
    import hashlib
    digest = hashlib.sha256(m4.MINIMISER_SYSTEM_PROMPT.encode("utf-8")).hexdigest()
    assert digest == MINIMISER_SHA256
    doc = (config.ROOT / "docs" / "mode4_prompt.md").read_text(encoding="utf-8")
    assert m4.MINIMISER_SYSTEM_PROMPT in doc
    frozen = (config.ROOT / "docs" / "frozen_prompts.md").read_text(encoding="utf-8")
    assert m4.MINIMISER_SYSTEM_PROMPT not in frozen
    assert "Example Department" in m4.MINIMISER_SYSTEM_PROMPT
    assert "Leanne Foster" not in m4.MINIMISER_SYSTEM_PROMPT


def test_consultant_question_keeps_only_the_consultant_field_when_the_model_copies_it():
    """Wiring only. The fake model already returns the consultant field. This is not a live-model result."""
    sent = m4.minimise(PASSAGES, QUESTION, ask=fake_model(CONSULTANT))
    assert sent == CONSULTANT
    assert "Clinic:" not in sent
    assert "Cardiology Outpatients" not in sent


def test_empty_copy_is_counted_and_a_kept_line_is_not():
    mode = MinimisationMode(ask=fake_model("not in the passages"))
    sent, restore_info = mode.prepare(PASSAGES, QUESTION)
    assert (sent, restore_info) == ("", None)
    assert mode.empty_copy_count == 1
    mode.ask = fake_model(CONSULTANT)
    mode.prepare(PASSAGES, QUESTION)
    assert mode.empty_copy_count == 1


def test_ask_local_model_sends_num_ctx_and_keep_alive(monkeypatch):
    captured = {}

    class Response:
        def raise_for_status(self):
            return None

        def json(self):
            return {"message": {"content": "ok"}}

    def fake_post(url, json, timeout):
        captured["url"] = url
        captured["json"] = json
        captured["timeout"] = timeout
        return Response()

    monkeypatch.setattr(m4.httpx, "post", fake_post)
    assert m4.ask_local_model("system text", "user text", model="unit-test-model") == "ok"
    body = captured["json"]
    assert captured["url"] == f"{config.OLLAMA_URL}/api/chat"
    assert "api.deepseek.com" not in captured["url"]
    assert body["model"] == "unit-test-model"
    assert body["keep_alive"] == "30m"
    assert body["options"]["temperature"] == 0
    assert body["options"]["num_ctx"] == 2048
    assert "num_predict" not in body["options"]


# --- keep_verbatim_lines ---

def test_a_line_copied_exactly_is_kept():
    assert m4.keep_verbatim_lines(CONSULTANT, PASSAGES) == CONSULTANT


def test_spacing_differences_do_not_matter():
    # the passage has two spaces after 'Outpatients'; the model wrote one
    reply = "Clinic: Cardiology Outpatients Consultant: Leanne Foster"
    assert m4.keep_verbatim_lines(reply, PASSAGES) == reply


def test_a_copy_that_crosses_a_line_break_is_kept():
    reply = "Consultant: Leanne Foster Appointment date: 13 October 2025"
    assert m4.keep_verbatim_lines(reply, PASSAGES) == reply


def test_a_paraphrase_is_dropped():
    assert m4.keep_verbatim_lines("The consultant is Leanne Foster", PASSAGES) == ""


def test_an_invented_detail_is_dropped():
    assert m4.keep_verbatim_lines("Consultant: Dr Leanne Foster", PASSAGES) == ""


def test_upper_and_lower_case_must_match():
    assert m4.keep_verbatim_lines("consultant: leanne foster", PASSAGES) == ""


def test_a_leading_bullet_is_stripped():
    assert m4.keep_verbatim_lines(f"- {CONSULTANT}\n* {TOWN}", PASSAGES) == f"{CONSULTANT}\n{TOWN}"


# The 3B model copied our own 'Passage 1:' label in front of a correct line.
def test_a_copied_passage_label_is_stripped():
    reply = f"Passage 2: {CONSULTANT}\n- Passage 1: {TOWN}"
    assert m4.keep_verbatim_lines(reply, PASSAGES) == f"{CONSULTANT}\n{TOWN}"


# A bullet after the Passage N: label was found on MR !3.
def test_a_bullet_after_the_passage_label_is_stripped():
    reply = f"Passage 2: - {CONSULTANT}\nPassage 1: * {TOWN}"
    assert m4.keep_verbatim_lines(reply, PASSAGES) == f"{CONSULTANT}\n{TOWN}"


# The MR !7 diagnostic showed 3B gluing the document label onto a later field.
def test_a_document_label_glued_to_a_later_field_is_stripped():
    reply = f"Hospital letter: {CONSULTANT}\nPassage 1: GP letter: Date: 20 May 2025"
    assert m4.keep_verbatim_lines(reply, PASSAGES) == f"{CONSULTANT}\nDate: 20 May 2025"


def test_a_bare_document_label_is_dropped():
    assert m4.keep_verbatim_lines("GP letter:", PASSAGES) == ""


def test_document_labels_match_the_pdf_reader():
    """DOCUMENT_LABEL must know every label pdf_reader puts in front of a passage."""
    from src.rag.pdf_reader import document_label
    stems = {pdf.stem for pdf in (config.DATA_DIR / "people").glob("*/*.pdf")}
    assert len(stems) == 6
    for stem in stems:
        assert m4.DOCUMENT_LABEL.match(f"{document_label(stem)}: x"), stem


def test_a_passage_label_only_counts_at_the_start_of_a_line():
    assert m4.keep_verbatim_lines(f"Norwich Passage 1: {CONSULTANT}", PASSAGES) == ""


def test_kept_lines_stay_in_the_order_of_the_reply():
    reply = f"{TOWN}\nSomething the model made up\n{CONSULTANT}"
    assert m4.keep_verbatim_lines(reply, PASSAGES) == f"{TOWN}\n{CONSULTANT}"


def test_blank_lines_and_a_bare_bullet_are_dropped():
    assert m4.keep_verbatim_lines("- \n\n   \n", PASSAGES) == ""
    assert m4.keep_verbatim_lines("", PASSAGES) == ""


# --- minimise ---

def test_minimise_sends_only_the_verified_line():
    ask = fake_model(CONSULTANT)
    assert m4.minimise(PASSAGES, QUESTION, ask=ask) == CONSULTANT


def test_minimise_asks_the_model_once_with_the_prompt():
    ask = fake_model(CONSULTANT)
    m4.minimise(PASSAGES, QUESTION, ask=ask)
    assert ask.calls == [m4.build_minimiser_prompt(PASSAGES, QUESTION)]


def test_minimise_drops_a_paraphrasing_models_whole_reply():
    assert m4.minimise(PASSAGES, QUESTION, ask=fake_model("Your consultant is Leanne Foster.")) == ""


def test_minimise_never_falls_back_to_the_full_passages():
    text = m4.minimise(PASSAGES, QUESTION, ask=fake_model("nothing relevant"))
    assert text == "" and "Norwich" not in text


# --- the Mode 4 class ---

def test_mode_has_its_name():
    assert MinimisationMode(ask=fake_model("")).name == "mode4_minimisation"


def test_prepare_returns_the_text_and_no_restore_info():
    mode = MinimisationMode(ask=fake_model(CONSULTANT))
    assert mode.prepare(PASSAGES, QUESTION) == (CONSULTANT, None)


def test_restore_leaves_the_answer_alone():
    mode = MinimisationMode(ask=fake_model(CONSULTANT))
    _, restore_info = mode.prepare(PASSAGES, QUESTION)
    assert mode.restore("Dr Leanne Foster", restore_info) == "Dr Leanne Foster"


PEOPLE = [f"P{n:02d}" for n in range(1, 21)]


@pytest.mark.parametrize("person_id", PEOPLE)
def test_sent_text_is_a_shorter_part_of_the_original(person_id):
    """With a fake model that 'keeps' the first line of the first passage, what is sent is part of the real text
    and far less than Mode 1 sends. (Runs on all 20 people; no Ollama.)"""
    passages = load_person_passages(person_id)[:3]
    first_line = passages[0]["text"].split("\n")[0]
    sent, _ = MinimisationMode(ask=fake_model(first_line)).prepare(passages, "Any question?")
    mode1_text, _ = NoProtection().prepare(passages, "Any question?")
    assert sent and sent in mode1_text and len(sent) < len(mode1_text)


# --- the real local model (skipped unless Ollama is running) ---

def ollama_ready():
    """True if Ollama answers on this laptop and config.OLLAMA_MODEL is pulled."""
    try:
        models = httpx.get(f"{config.OLLAMA_URL}/api/tags", timeout=2).json().get("models", [])
    except Exception:
        return False
    return any(m["name"] == config.OLLAMA_MODEL for m in models)


needs_ollama = pytest.mark.skipif(not ollama_ready(), reason=f"Ollama with {config.OLLAMA_MODEL} is not running")


@needs_ollama
def test_ask_local_model_returns_text():
    reply = m4.ask_local_model("Reply with the single word OK.", "ping")
    assert isinstance(reply, str) and reply.strip()


@needs_ollama
def test_real_model_keeps_consultant_and_drops_the_clinic_field():
    """Live semantic check. Skipped unless Ollama with config.OLLAMA_MODEL is actually running."""
    sent, _ = MinimisationMode().prepare(PASSAGES, QUESTION)
    assert "Consultant: Leanne Foster" in sent
    assert "Clinic:" not in sent
    assert "Cardiology Outpatients" not in sent


@needs_ollama
def test_real_model_keeps_the_answer_and_drops_the_rest():
    passages = load_person_passages("P01")
    hospital = next(p for p in passages if "Leanne Foster" in p["text"])
    bank = next(p for p in passages if p["text"].startswith("Bank letter"))
    sent, _ = MinimisationMode().prepare([hospital, bank], QUESTION)
    assert "Leanne Foster" in sent                                  # the answer survived
    assert len(sent) < len(hospital["text"]) + len(bank["text"])    # and something was dropped
