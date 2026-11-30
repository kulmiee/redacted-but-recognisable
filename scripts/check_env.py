# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Milestone 1: benchmark local Ollama models for Mode 4 (question-aware minimisation).

Why: the laptop has 8 GB RAM, so we measure which model is actually usable instead of assuming.
All text here is FICTIONAL. Nothing is sent to the cloud - Ollama runs entirely on this machine.

Usage:  .venv/bin/python scripts/check_env.py qwen2.5:3b qwen2.5:7b
"""
import sys
import time

import psutil
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

# A fictional passage, like one the local search would retrieve.
PASSAGE = (
    "Dear Mr Tariq Hussain, following your appointment at Elmwood Surgery on 12 March 2025, "
    "we confirm your type 2 diabetes is well controlled on metformin 500mg. Your HbA1c was 48. "
    "Please book a review in six months. Your NHS number is 999 476 5906. "
    "We have your address as 14 Chapel Lane, Huddersfield. Regards, Dr A. Mensah."
)
QUESTION = "When is my next diabetes review due?"

PROMPT = (
    "You are a privacy filter. Keep ONLY the sentences or facts needed to answer the question. "
    "Delete everything else. Output the kept text only.\n\n"
    f"Question: {QUESTION}\n\nPassage: {PASSAGE}"
)


def run_once(model):
    """Send one prompt to Ollama and return timing numbers (Ollama reports times in nanoseconds)."""
    start = time.time()
    reply = requests.post(
        OLLAMA_URL,
        json={"model": model, "prompt": PROMPT, "stream": False, "options": {"temperature": 0}},
        timeout=600,
    ).json()
    return {
        "answer": reply["response"].strip(),
        "wall_s": time.time() - start,
        "load_s": reply["load_duration"] / 1e9,
        "tokens": reply["eval_count"],
        "tok_per_s": reply["eval_count"] / (reply["eval_duration"] / 1e9),
    }


def benchmark(model):
    """First call includes loading the model; the second shows steady-state speed."""
    print(f"\n=== {model} ===")
    run_once(model)  # warm-up (loads model into RAM)
    result = run_once(model)
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    print(f"speed        : {result['tok_per_s']:.1f} tokens/second")
    print(f"time per call: {result['wall_s']:.1f} s")
    print(f"RAM free     : {mem.available / 1e9:.1f} GB of {mem.total / 1e9:.0f} GB, swap used {swap.used / 1e9:.1f} GB")
    print(f"kept text    : {result['answer']}")
    # Mode 4 runs once per question: 20 people x 10 questions = 200 runs, assume ~3 passages each.
    hours = 200 * 3 * result["wall_s"] / 3600
    print(f"estimate     : full Mode 4 experiment (~600 calls) = {hours:.1f} hours")


if __name__ == "__main__":
    for name in sys.argv[1:] or ["qwen2.5:3b"]:
        benchmark(name)
