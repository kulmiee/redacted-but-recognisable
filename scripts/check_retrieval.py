# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Retrieval check (free, local): for how many questions do the top-k passages contain the answer?

This is the ceiling for answer accuracy: the cloud cannot answer from text it never receives.
"""
import json
import sys
from collections import Counter

import config
from src.pipeline.scoring import is_correct
from src.rag.store import PassageStore


def main(k=config.TOP_K):
    store = PassageStore()
    hits, misses = 0, Counter()
    for qfile in sorted((config.DATA_DIR / "questions").glob("P*.json")):
        for q in json.loads(qfile.read_text()):
            context = " ".join(p["text"] for p in store.search(qfile.stem, q["question"], k))
            if is_correct(context, q["keywords"]):
                hits += 1
            else:
                misses[q["question"]] += 1
    total = hits + sum(misses.values())
    print(f"top-{k}: answer found in retrieved passages for {hits}/{total} questions ({hits / total:.0%})")
    for question, n in misses.most_common():
        print(f"  missed {n}x: {question}")


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else config.TOP_K)
