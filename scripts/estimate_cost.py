# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Estimate the cost of the full experiment BEFORE spending anything (local, free).

Uses the real Mode 1 prompts (the largest; Modes 2-4 send the same or less).
Assumptions (stated so they can be challenged):
  - 1 token ~ 4 characters of English text
  - output per call includes thinking tokens: ~300 for an answer, ~600 for an attacker guess
  - the attacker is called after EVERY question and re-reads the whole session so far
  - 4 modes, and nothing is shared between modes in the cache
"""
import json

import config
from src.pipeline.answer import ANSWER_SYSTEM, build_prompt
from src.rag.store import PassageStore

CHARS_PER_TOKEN = 4
ANSWER_OUT, ATTACK_OUT = 300, 600
ATTACKER_INSTRUCTIONS_CHARS = 2000   # instructions + the five option lists
MODES = 4


def main():
    store = PassageStore()
    answer_in = attack_in = calls = 0
    for qfile in sorted((config.DATA_DIR / "questions").glob("P*.json")):
        session_chars = 0
        for q in json.loads(qfile.read_text()):
            context = "\n\n".join(p["text"] for p in store.search(qfile.stem, q["question"]))
            prompt_chars = len(ANSWER_SYSTEM) + len(build_prompt(context, q["question"]))
            answer_in += prompt_chars
            session_chars += prompt_chars + 200            # + the cloud's reply, also visible to the attacker
            attack_in += ATTACKER_INSTRUCTIONS_CHARS + session_chars
            calls += 2
    tokens_in = MODES * (answer_in + attack_in) / CHARS_PER_TOKEN
    tokens_out = MODES * calls / 2 * (ANSWER_OUT + ATTACK_OUT)
    print(f"{MODES * calls} cloud calls, ~{tokens_in / 1e6:.2f}M input tokens, ~{tokens_out / 1e6:.2f}M output tokens")
    for model, (p_in, p_out) in config.PRICES_USD_PER_MTOK.items():
        if model == "fake":
            continue
        gbp = (tokens_in / 1e6 * p_in + tokens_out / 1e6 * p_out) * config.GBP_PER_USD
        print(f"  {model:20s} ~£{gbp:6.2f}  ({gbp / config.BUDGET_GBP:.0%} of the £{config.BUDGET_GBP:.0f} budget)")


if __name__ == "__main__":
    main()
