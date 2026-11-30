# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Local-only comparison of qwen2.5:3b and qwen2.5:7b for Mode 4 on P01-P03 (project plan step 5.6).

Calls Ollama only. It never calls the cloud and costs nothing. Start Ollama first (`ollama serve`).

    .venv/bin/python -m scripts.compare_mode4_models
    .venv/bin/python -m scripts.compare_mode4_models results/mode4_model_comparison/my_run.json

For each of the 30 pilot questions the same top-3 passages are given to each model with each prompt
(mr6 = the frozen wording in docs/mode4_prompt.md, candidate = the experimental wording in
scripts/mode4_local_diagnostic.py). Measured per call:
  - classification: was the reply kept by the verbatim filter, rejected by it, or empty
  - answer_in_kept: does the kept text still contain the expected answer (the project's keyword scorer)
  - share_kept: characters kept / characters in the three passages
  - seconds: wall-clock time of the local call
This is not answer accuracy: the cloud model is not asked anything here.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

import httpx

import config
from scripts.mode4_local_diagnostic import PEOPLE, PROMPTS, classify, load_questions, ranked_passages, user_text
from src.pipeline.scoring import is_correct
from src.privacy.mode4_minimisation import ask_local_model, keep_verbatim_lines

MODELS = ["qwen2.5:3b", "qwen2.5:7b"]
PROMPT_NAMES = ["mr6", "candidate"]
DEFAULT_OUT = config.ROOT / "results" / "mode4_model_comparison" / "comparison.json"


def keywords_by_question():
    """Return {(person_id, question_number): keywords} for the pilot people."""
    table = {}
    for person_id in PEOPLE:
        questions = json.loads((config.DATA_DIR / "questions" / f"{person_id}.json").read_text())
        for question in questions:
            table[(person_id, question["number"])] = question["keywords"]
    return table


def load_cases():
    """The 30 pilot questions, each with its top-3 passages and whether those passages hold the answer."""
    from src.rag.store import PassageStore
    store = PassageStore()
    keywords = keywords_by_question()
    cases = load_questions()
    for case in cases:
        case["passages"] = ranked_passages(store, case["person_id"], case["question"])
        case["keywords"] = keywords[(case["person_id"], case["question_number"])]
        joined = "\n".join(passage["text"] for passage in case["passages"])
        case["answer_in_passages"] = is_correct(joined, case["keywords"])
    return cases


def memory_snapshot():
    """Text of `ollama ps`, `vm_stat` and swap use, taken while the model is still loaded."""
    commands = {"ollama_ps": ["ollama", "ps"], "vm_stat": ["vm_stat"], "swap": ["sysctl", "vm.swapusage"]}
    return {name: subprocess.run(command, capture_output=True, text=True).stdout
            for name, command in commands.items()}


def unload(model):
    """Ask Ollama to drop a model from memory, so the two models are never loaded together."""
    httpx.post(f"{config.OLLAMA_URL}/api/generate", json={"model": model, "keep_alive": 0}, timeout=60)


def run_one(model, prompt_name, case):
    """One local call, filtered and checked. A failed call is recorded, not raised."""
    start = time.time()
    error = ""
    try:
        raw = ask_local_model(PROMPTS[prompt_name], user_text(case["passages"], case["question"]), model=model)
    except Exception as exc:
        raw, error = "", type(exc).__name__
    seconds = time.time() - start
    kept = keep_verbatim_lines(raw or "", case["passages"])
    passage_chars = sum(len(passage["text"]) for passage in case["passages"])
    return {
        "model": model, "prompt": prompt_name, "person_id": case["person_id"],
        "question_number": case["question_number"], "question": case["question"],
        "keywords": case["keywords"], "answer_in_passages": case["answer_in_passages"],
        "raw": raw, "kept": kept, "classification": classify(raw, kept),
        "answer_in_kept": is_correct(kept, case["keywords"]),
        "share_kept": len(kept) / passage_chars if passage_chars else None,
        "seconds": round(seconds, 2), "error": error,
    }


def save(out, rows, memory):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"rows": rows, "memory": memory}, indent=1, ensure_ascii=False) + "\n")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    out = Path(argv[0]) if argv else DEFAULT_OUT
    cases = load_cases()
    rows, memory = [], {}
    for model in MODELS:
        for other in MODELS:
            unload(other)
        for prompt_name in PROMPT_NAMES:
            for case in cases:
                row = run_one(model, prompt_name, case)
                rows.append(row)
                print(model, prompt_name, case["person_id"], case["question_number"],
                      row["classification"], row["answer_in_kept"], row["seconds"], flush=True)
            save(out, rows, memory)
        memory[model] = memory_snapshot()
        save(out, rows, memory)
    for model in MODELS:
        unload(model)
    print(f"Wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
