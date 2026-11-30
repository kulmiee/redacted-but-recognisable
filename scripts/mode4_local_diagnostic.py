# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Local-only Mode 4 diagnostic for P01-P03. Not a pilot and not a frozen prompt.

Default (no flag) prints the 30-question plan and does not load the vector store,
call Ollama, or call the cloud.

    .venv/bin/python -m scripts.mode4_local_diagnostic

Opt in to local Ollama on the passages this machine retrieves (top 3). No DeepSeek.

    .venv/bin/python -m scripts.mode4_local_diagnostic --local --prompts mr3,mr6,candidate

Replay a saved passage file without retrieval. Add --local to call Ollama on those passages.

    .venv/bin/python -m scripts.mode4_local_diagnostic --passages fixture.json --local --prompts mr3,mr6,candidate

The production prompt is not replaced. `candidate` is experimental and is not the frozen prompt.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import config
from src.privacy.mode4_minimisation import (
    MINIMISER_SYSTEM_PROMPT, OLLAMA_KEEP_ALIVE, OLLAMA_OPTIONS, OLLAMA_TIMEOUT_SECONDS,
    build_minimiser_prompt, keep_verbatim_lines,
)

# Exact MINIMISER_SYSTEM_PROMPT from commit 71cd37c (MR !3 draft). Not the production prompt.
MR3_SYSTEM_PROMPT = (
    "You protect a person's privacy. You are given a question and some passages from their documents. "
    "Copy out only the parts of the passages that are needed to answer the question. "
    "Copy them exactly as they are written, word for word. "
    "Do not rewrite, summarise, explain or add anything. "
    "Put each copied part on its own line. "
    "If nothing in the passages is needed, reply with nothing."
)
MR3_SHA256 = "4678a6619eb0deeb812f084b5db7ec0cd1c2bb2229df53cd620d5f2afa7a1a79"
MR6_SHA256 = "21ae5a3f33b7aa45c52ef9eaa2cce37ebdd0f97e75e40daa5497be7ad123ae59"

# Experimental only. Not written into MINIMISER_SYSTEM_PROMPT or docs/mode4_prompt.md.
CANDIDATE_SYSTEM_PROMPT = (
    "You copy text out of the passages. You do not answer the question yourself.\n"
    "Copy the shortest verbatim span that states the fact the question asks for.\n"
    "That span may be a labelled field, or words with no label, when those words are the answer.\n"
    "If the answer needs more than one fact, copy each necessary fact.\n"
    "Do not copy a neighbouring field that the question did not ask for.\n"
    "Copy the words exactly. Do not rewrite, summarise, explain or add anything.\n"
    "Put each kept span on its own line. Do not copy a \"Passage N:\" heading.\n"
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

PROMPTS = {
    "mr3": MR3_SYSTEM_PROMPT,
    "mr6": MINIMISER_SYSTEM_PROMPT,
    "candidate": CANDIDATE_SYSTEM_PROMPT,
}
# Reported as new empties on one Mac comparison. Not re-measured here.
REGRESSION = {("P01", 10), ("P02", 3), ("P03", 8)}
PEOPLE = ("P01", "P02", "P03")
PROTECTED = {
    "pilot.csv", "pilot_mode2.csv", "pilot_mode3.csv", "pilot_mode4.csv",
    "pilot_output.txt", "pilot_mode2_output.txt", "pilot_mode3_output.txt",
    "study_plan.csv", "study_provenance.json", "study_checkpoint.csv",
    "study_answers.csv", "study_attacker_cumulative.csv", "study_attacker_single.csv",
}


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def verify_prompt_provenance():
    """Fail if the embedded baseline texts drift from the recorded hashes."""
    if sha256(MR3_SYSTEM_PROMPT) != MR3_SHA256:
        raise RuntimeError("embedded MR3 prompt does not match the recorded hash")
    if MINIMISER_SYSTEM_PROMPT != PROMPTS["mr6"] or sha256(MINIMISER_SYSTEM_PROMPT) != MR6_SHA256:
        raise RuntimeError("production prompt does not match the MR6 hash in docs/mode4_prompt.md")
    if CANDIDATE_SYSTEM_PROMPT == MINIMISER_SYSTEM_PROMPT:
        raise RuntimeError("candidate prompt must not replace the production prompt")


def classify(raw, filtered):
    """Automatic label only. Not a judgement that the answer is correct."""
    if raw is None or not str(raw).strip():
        return "raw_empty"
    if filtered is None or not str(filtered).strip():
        return "filter_rejected"
    return "kept"


def char_metrics(raw, filtered, passages):
    """Character counts. Not tokens, and not answer accuracy."""
    raw_chars = len(raw or "")
    filtered_chars = len(filtered or "")
    passage_chars = sum(len(p["text"]) for p in passages)
    return {
        "raw_chars": raw_chars,
        "filtered_chars": filtered_chars,
        "passage_chars": passage_chars,
        "filtered_chars_over_passage_chars": (filtered_chars / passage_chars) if passage_chars else None,
        "definition": "Python len() of the strings. Not a token count and not a keyword score.",
    }


def load_questions():
    rows = []
    for person_id in PEOPLE:
        questions = json.loads((config.DATA_DIR / "questions" / f"{person_id}.json").read_text())
        for question in sorted(questions, key=lambda item: item["number"]):
            rows.append({
                "person_id": person_id,
                "question_number": question["number"],
                "question": question["question"],
                "document": question["document"],
                "regression": (person_id, question["number"]) in REGRESSION,
            })
    if len(rows) != 30:
        raise RuntimeError(f"expected 30 questions, got {len(rows)}")
    return rows


def user_text(passages, question):
    _, user = build_minimiser_prompt(passages, question)
    return user


def filter_reply(raw, passages):
    return keep_verbatim_lines(raw or "", passages)


def print_plan(prompts):
    verify_prompt_provenance()
    rows = load_questions()
    print(f"Dry run. {len(rows)} questions (P01-P03 x 10). No retrieval, no Ollama, no cloud.")
    print("Prompts available:", ", ".join(PROMPTS))
    print("Selected for a later --local run:", ", ".join(prompts))
    print(f"MR3 sha256 {MR3_SHA256}")
    print(f"MR6 sha256 {MR6_SHA256} (production; not replaced)")
    print(f"candidate sha256 {sha256(CANDIDATE_SYSTEM_PROMPT)} (experimental; not frozen)")
    print("Regression flags (reported elsewhere, not re-measured here):")
    for row in rows:
        if row["regression"]:
            print(f"  {row['person_id']} Q{row['question_number']}: {row['question']}")
    print("Opt in with --local. That calls Ollama only. It does not call DeepSeek.")


def ranked_passages(store, person_id, question):
    found = store.search(person_id, question, k=3)
    return [{"rank": i + 1, "text": item["text"], "sha256": sha256(item["text"]),
             "document": item.get("document")} for i, item in enumerate(found)]


def ollama_identity():
    import httpx
    version = httpx.get(f"{config.OLLAMA_URL}/api/version", timeout=2).json()
    tags = httpx.get(f"{config.OLLAMA_URL}/api/tags", timeout=2).json()
    match = [item for item in tags.get("models", []) if item.get("name") == config.OLLAMA_MODEL]
    return {"version": version, "model_name": config.OLLAMA_MODEL, "model": match[0] if match else None}


def call_ollama(system, user):
    """Local /api/chat only. Does not import or call the cloud client."""
    from src.privacy.mode4_minimisation import ask_local_model
    return ask_local_model(system, user, model=config.OLLAMA_MODEL)


def one_prompt_result(system, passages, question, raw=None, call=True):
    if call:
        raw = call_ollama(system, user_text(passages, question))
    filtered = filter_reply(raw, passages)
    return {
        "raw": raw,
        "filtered": filtered,
        "classification": classify(raw, filtered),
        "chars": char_metrics(raw, filtered, passages),
        "human_assessment": None,
    }


def run_cases(cases, prompt_names, passages_for, call):
    verify_prompt_provenance()
    unknown = [name for name in prompt_names if name not in PROMPTS]
    if unknown:
        raise SystemExit(f"unknown prompt name: {', '.join(unknown)}")
    output = []
    for case in cases:
        passages = passages_for(case)
        item = dict(case)
        item["passages"] = passages
        item["prompts"] = {}
        for name in prompt_names:
            supplied = case.get("raw", {}).get(name) if isinstance(case.get("raw"), dict) else None
            item["prompts"][name] = one_prompt_result(
                PROMPTS[name], passages, case["question"], raw=supplied, call=call and supplied is None)
        output.append(item)
    return output


def save_artifact(payload, out_dir):
    out_dir = Path(out_dir)
    if out_dir.name in PROTECTED or any(part in PROTECTED for part in out_dir.parts):
        raise SystemExit("refusing to write over a stored pilot or study file")
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    path = out_dir / f"diagnostic_{stamp}.json"
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n")
    return path


def settings_block():
    return {
        "temperature": OLLAMA_OPTIONS["temperature"],
        "num_ctx": OLLAMA_OPTIONS["num_ctx"],
        "keep_alive": OLLAMA_KEEP_ALIVE,
        "timeout_seconds": OLLAMA_TIMEOUT_SECONDS,
        "top_k": 3,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="P01-P03 local Mode 4 diagnostic. Default is a dry run.")
    parser.add_argument("--local", action="store_true",
                        help="Call local Ollama. Does not call the cloud.")
    parser.add_argument("--passages", help="JSON file of cases with passages, instead of retrieving.")
    parser.add_argument("--prompts", default="mr6",
                        help="Comma-separated: mr3, mr6, candidate. Default mr6.")
    parser.add_argument("--out", default="results/mode4_local_diagnostic")
    args = parser.parse_args(argv)
    names = [part.strip() for part in args.prompts.split(",") if part.strip()]
    if not args.local and not args.passages:
        print_plan(names)
        return 0
    if args.passages and not args.local:
        cases = json.loads(Path(args.passages).read_text())
        payload = {
            "mode": "filter_only",
            "note": "No Ollama call. Raw text is taken from the fixture when present.",
            "settings": settings_block(),
            "cases": run_cases(cases, names, lambda case: case["passages"], call=False),
        }
        path = save_artifact(payload, config.ROOT / args.out)
        print(f"Wrote {path}")
        return 0
    identity = ollama_identity()
    if args.passages:
        cases = json.loads(Path(args.passages).read_text())

        def passages_for(case):
            return case["passages"]
    else:
        from src.rag.store import PassageStore
        store = PassageStore()
        cases = load_questions()

        def passages_for(case):
            return ranked_passages(store, case["person_id"], case["question"])
    payload = {
        "mode": "local",
        "ollama": identity,
        "settings": settings_block(),
        "retrieval": "fixture" if args.passages else "PassageStore top 3 on this machine; not a claim about another index",
        "cases": run_cases(cases, names, passages_for, call=True),
    }
    path = save_artifact(payload, config.ROOT / args.out)
    print(f"Wrote {path}")
    for case in payload["cases"]:
        if not case.get("regression"):
            continue
        print(f"{case['person_id']} Q{case['question_number']}: {case['question']}")
        for name, result in case["prompts"].items():
            print(f"  {name}: {result['classification']} filtered_chars={result['chars']['filtered_chars']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
