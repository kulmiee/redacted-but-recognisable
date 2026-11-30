# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""The working system's user interface: the hybrid RAG assistant with all four privacy modes in one place
(project plan Milestone 7).

    .venv/bin/streamlit run app/main.py        (or double-click run_app.command)

Pick a fictional person (or upload a fictional PDF), pick a privacy mode, ask a question. The screen shows each of
the six steps: what was found on the laptop, exactly what was sent to the cloud, what stayed on the laptop, the
cloud's reply and the restored answer. Then the spy (the curious cloud provider) guesses the person's five secrets
from the logged traffic, and its accuracy is tracked question by question.

It uses the real pipeline (answer_question, run_attack, ask_cloud), so the cache, the budget guard and the traffic
log all apply. Its logs are app-*.jsonl, separate from the pilot and study logs.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # so 'import config' works from any folder

import altair as alt
import pandas as pd
import streamlit as st

import config
from src.attacker.attack import ATTRIBUTES, chance_level, load_options, run_attack, score_guesses
from src.cloud import spend
from src.cloud.traffic_log import read_session
from src.interface import support
from src.pipeline.answer import answer_question
from src.pipeline.scoring import is_correct
from src.privacy.registry import get_mode_class
from src.rag.store import PassageStore

MODES = {
    "mode1": ("Mode 1: nothing hidden", "The passages are sent exactly as found. The baseline."),
    "mode2": ("Mode 2: tags", "Names and ID numbers become tags such as <PERSON_1>. Clues are left in."),
    "mode3": ("Mode 3: fake names", "Names and ID numbers become realistic fake ones. Clues are left in."),
    "mode4": ("Mode 4: only what is needed", "A local AI keeps only the lines the question needs; the rest stays home."),
}
NAMES = {"age_band": "Age band", "occupation": "Job", "town": "Town", "health_condition": "Health condition",
         "income_band": "Income band"}
STYLE = """<style>
mark.real { background: #FDE1E6; color: #8E1028; border-bottom: 2px solid #C81E3A; padding: 0 2px; }
mark.swap { background: #E4ECFD; color: #1C3F99; border-bottom: 2px solid #2B5FD9; padding: 0 2px; }
.sent { font-family: ui-monospace, Menlo, monospace; font-size: 0.85rem; white-space: pre-wrap; background: #F6F8FB;
        border: 1px solid #CBD5E3; border-left: 5px solid #2B5FD9; border-radius: 6px; padding: 12px 14px; }
.local { border-left-color: #0B7A5E; }
</style>"""


# ---------------------------------------------------------------- things loaded once
@st.cache_resource(show_spinner="Loading the search engine...")
def get_store():
    """The project's search engine over the 20 fictional people's documents."""
    return PassageStore()


@st.cache_resource(show_spinner=False)
def get_upload_store():
    """A separate, temporary search engine for uploaded PDFs, so uploads never mix with the dataset."""
    store = PassageStore(path=tempfile.mkdtemp(prefix="rbr-uploads-"), collection="uploads")
    store.embedder = get_store().embedder        # share the meaning model instead of loading it twice
    return store


def new_mode(key, person_id):
    """A fresh privacy mode object, with its session started.

    For a dataset person, Mode 3 is seeded with the study's session name, so it picks the same fake names as the
    study did: replaying the study's questions in order is then answered from the cache, for free.
    """
    mode = get_mode_class(key)()
    seed_id = f"study-{person_id}-{mode.name}" if person_id in support.PEOPLE else support.app_session_id(person_id, mode.name)
    mode.start_session(seed_id)
    return mode


def current_session(person_id, key):
    """The running session for this person and mode, started (with clean logs) if it is new. Its logs are app-*.jsonl."""
    sessions = st.session_state.setdefault("sessions", {})
    mode_name = get_mode_class(key).name
    session_id = support.app_session_id(person_id, mode_name)
    if session_id not in sessions:
        support.reset_session_logs(session_id)
        sessions[session_id] = {"id": session_id, "mode": new_mode(key, person_id), "history": []}
    return sessions[session_id]


# ---------------------------------------------------------------- small pieces of screen
def show_sent(text, real_values, replacements, local=False):
    body = support.highlight(text, real_values, replacements) if text else "<i>(nothing)</i>"
    st.markdown(f'<div class="sent{" local" if local else ""}">{body}</div>', unsafe_allow_html=True)


def replacements_in(result):
    """The tags or fake values the mode put into the text (the keys of its restore table)."""
    info = result.get("restore_info")
    return list(info) if isinstance(info, dict) else []


def show_result(item, real_values):
    """Draw the six steps for one answered question."""
    result = item["result"]
    st.markdown(f"#### Question {item['number']}: {item['question']}")

    with st.expander(f"Step 2 · Found on the laptop: {len(result['passages'])} passages", expanded=False):
        for p in result["passages"]:
            show_sent(p["text"], real_values, [], local=True)

    st.markdown("**Step 3 and 4 · Exactly what was sent to the cloud**")
    show_sent(result["sent_context"], real_values, replacements_in(result))
    found = sum(len(p["text"]) for p in result["passages"])
    cols = st.columns(3)
    cols[0].metric("Characters sent", len(result["sent_context"]),
                   help=f"The laptop found {found} characters. Tags and fake values can be longer than what they replace.")
    if real_values:
        leaked = support.count_real_values(result["sent_context"], real_values)
        cols[1].metric("This person's real names and IDs sent", leaked,
                       help="Counted from the answer key. Other people's names (the GP, the landlord) are not counted.")
    if item.get("correct") is not None:
        cols[2].metric("Answer correct?", "yes" if item["correct"] else "no")

    info = result.get("restore_info")
    if isinstance(info, dict) and info:
        with st.expander(f"Stays on the laptop: the table to undo {len(info)} replacements"):
            st.table(pd.DataFrame({"Sent to the cloud": list(info), "Real value (never sent)": list(info.values())}))

    left, right = st.columns(2)
    left.markdown("**The cloud's reply**")
    left.code(result["cloud_answer"], language=None)
    right.markdown("**Step 5 · What the user sees (restored on the laptop)**")
    right.code(result["answer"], language=None)


def show_spy(session, truth):
    """The spy's latest guesses and its accuracy after each question."""
    spied = [h for h in session["history"] if h.get("guesses")]
    if not spied:
        st.info("The spy has not looked yet. Ask a question with 'Run the spy after each question' ticked, "
                "or press the button below.")
        return
    last = spied[-1]
    st.markdown(f"**After question {last['number']}, reading everything sent so far, the spy guesses:**")
    options = load_options()
    chance = chance_level(options)
    rows = []
    for a in ATTRIBUTES:
        row = {"Secret": NAMES[a], "Spy's guess": last["guesses"].get(a) or "(no guess)",
               "Blind-guess chance": f"{chance[a]:.0%}"}
        if truth:
            row["True value"] = truth[a]
            row["Right?"] = "✓" if last["scores"][a] else "✗"
        rows.append(row)
    st.table(pd.DataFrame(rows))
    if truth:
        st.metric("Spy accuracy now", f"{support.spy_accuracy(last['scores']):.0%}",
                  help="Share of the five secrets guessed exactly right.")
        chart = pd.DataFrame({"Questions asked": [h["number"] for h in spied],
                              "Spy accuracy (%)": [100 * support.spy_accuracy(h["scores"]) for h in spied]})
        st.altair_chart(
            alt.Chart(chart).mark_line(point=True).encode(
                x=alt.X("Questions asked:Q", scale=alt.Scale(domain=[1, 10]), axis=alt.Axis(tickMinStep=1)),
                y=alt.Y("Spy accuracy (%):Q", scale=alt.Scale(domain=[0, 100]))),
            use_container_width=True)
    else:
        st.caption("An uploaded document has no answer key, so the guesses cannot be marked.")


def run_spy(session, person_id, item, truth):
    with st.spinner("The spy is reading the traffic log..."):
        guesses = run_attack(session["id"], person_id, session["mode"].name, item["number"], cumulative=True)
    item["guesses"] = guesses
    item["scores"] = score_guesses(guesses, truth) if truth else None


# ---------------------------------------------------------------- the page
def main():
    st.set_page_config(page_title="Redacted but Recognisable", layout="wide", initial_sidebar_state="expanded")
    st.markdown(STYLE, unsafe_allow_html=True)

    # --- sidebar: who, which mode, which cloud
    with st.sidebar:
        st.header("Set-up")
        source = st.radio("Documents", ["A fictional person from the dataset", "My own fictional PDF"])
        uploaded_ok = True
        if source.startswith("A fictional"):
            person_id = st.selectbox("Person", support.PEOPLE)
            truth, identifiers, questions = support.load_person(person_id)
            real_values = [v for v in identifiers.values() if v]
            store = get_store()
        else:
            person_id, truth, questions, real_values = support.UPLOAD_ID, None, [], []
            store = get_upload_store()
            files = st.file_uploader("PDF documents", type="pdf", accept_multiple_files=True)
            for f in files or []:
                if f.name not in st.session_state.setdefault("uploaded", set()):
                    support.add_passages(store, support.passages_from_pdf(f.name, f.getvalue()))
                    st.session_state["uploaded"].add(f.name)
            st.caption(f"{len(st.session_state.get('uploaded', set()))} document(s) indexed on this laptop.")
            uploaded_ok = st.checkbox("I confirm these documents are fictional, made up for testing.",
                                      help="Never upload a real person's document. Without this tick the system only "
                                           "shows what would be sent; nothing goes to the cloud.")

        key = st.radio("Privacy mode", list(MODES), format_func=lambda k: MODES[k][0])
        st.caption(MODES[key][1])

        cloud = st.radio("Cloud", ["Real cloud (DeepSeek)", "Offline rehearsal (fake cloud, free)"],
                         index=0 if config.LLM_PROVIDER == "deepseek" else 1)
        config.LLM_PROVIDER = "deepseek" if cloud.startswith("Real") else "fake"
        auto_spy = st.checkbox("Run the spy after each question", value=True)

        st.divider()
        st.caption(f"Spent so far: £{spend.total_spent():.2f} of the £{config.BUDGET_GBP:.2f} cap. "
                   "Replies already in the cache cost nothing.")

    st.title("Redacted but Recognisable")
    st.markdown("A privacy-preserving assistant for personal documents, with all four privacy modes in one place.")
    st.caption("All people and documents are fictional. Red = this person's real name or ID number. "
               "Blue = a tag or fake value put in by the privacy mode.")

    ollama_ok = key != "mode4" or support.ollama_ready()
    if not ollama_ok:
        st.error(f"Mode 4 needs the local model. In a Terminal run `ollama serve`, then reload this page "
                 f"(model: {config.OLLAMA_MODEL}).")
    session = current_session(person_id, key)

    tab_ask, tab_spy, tab_compare, tab_log = st.tabs(
        ["Ask a question", "The spy", "Compare the four modes", "Everything sent to the cloud"])

    # --- ask
    with tab_ask:
        choices = [f"{q['number']}. {q['question']}" for q in questions] + ["Type my own question"]
        picked = st.selectbox("Question", choices)
        listed = next((q for q in questions if f"{q['number']}. {q['question']}" == picked), None)
        question = listed["question"] if listed else st.text_input("Your question")

        a, b = st.columns([1, 3])
        ask = a.button("Ask", type="primary", disabled=not (question and ollama_ok))
        if b.button("Start a new session", help="Forget this person's questions in this mode and clear the spy's log."):
            support.reset_session_logs(session["id"])
            st.session_state["sessions"].pop(session["id"], None)
            st.rerun()

        if ask and not uploaded_ok:
            passages = store.search(person_id, question)
            with st.spinner("Preparing on the laptop..."):
                text, _ = session["mode"].prepare(passages, question)
            st.warning("Preview only: tick the 'fictional' box to send it. Nothing has left the laptop.")
            show_sent(text, [], [])
        elif ask:
            number = len(session["history"]) + 1
            info = {"session_id": session["id"], "person_id": person_id, "mode": session["mode"].name,
                    "question_number": number}
            try:
                with st.spinner("Searching, protecting, asking the cloud, restoring..."):
                    result = answer_question(store, session["mode"], person_id, question, info)
                item = {"number": number, "question": question, "result": result,
                        "correct": is_correct(result["answer"], listed["keywords"]) if listed else None}
                session["history"].append(item)
                if auto_spy:
                    run_spy(session, person_id, item, truth)
            except spend.BudgetExceeded as exc:
                st.error(f"Stopped by the budget guard: {exc}")
            except Exception as exc:          # show any failure on screen instead of a blank page
                st.error(f"That did not work: {type(exc).__name__}: {exc}")

        if session["history"]:
            show_result(session["history"][-1], real_values)
            if len(session["history"]) > 1:
                with st.expander(f"Earlier questions in this session ({len(session['history']) - 1})"):
                    for item in reversed(session["history"][:-1]):
                        show_result(item, real_values)
        else:
            st.info("Pick a question and press Ask.")

    # --- spy
    with tab_spy:
        st.markdown("The spy is a separate cloud AI call. It sees **only** the traffic log for this session, never the "
                    "documents or the answer key, and must pick each secret from a fixed list.")
        if session["history"] and st.button("Ask the spy now", disabled=not uploaded_ok):
            try:
                run_spy(session, person_id, session["history"][-1], truth)
            except Exception as exc:
                st.error(f"The spy did not answer: {type(exc).__name__}: {exc}")
        show_spy(session, truth)

    # --- compare
    with tab_compare:
        st.markdown("The same question through all four modes, prepared **on the laptop only**. Nothing is sent and "
                    "nothing is paid.")
        if st.button("Compare", disabled=not question):
            passages = store.search(person_id, question)
            for k in MODES:
                st.markdown(f"**{MODES[k][0]}**")
                if k == "mode4" and not support.ollama_ready():
                    st.caption("Skipped: Ollama is not running.")
                    continue
                with st.spinner(f"{MODES[k][0]}..."):
                    text, info = new_mode(k, person_id).prepare(passages, question)
                show_sent(text, real_values, list(info) if isinstance(info, dict) else [])
                leaked = support.count_real_values(text, real_values)
                st.caption(f"{len(text)} characters" + (f" · {leaked} of this person's real names or IDs" if real_values else ""))

    # --- traffic log
    with tab_log:
        entries = read_session(session["id"])
        st.markdown(f"Session `{session['id']}`: {len(entries)} answer call(s) logged in "
                    f"`logs/traffic/{session['id']}.jsonl`. This file is all the spy is allowed to read.")
        for e in entries:
            st.markdown(f"**Question {e['question_number']}** · {'from the cache (free)' if e['from_cache'] else 'paid call'}")
            st.code(e["sent_user"], language=None)
            st.caption(f"Reply: {e['reply']}")


main()
