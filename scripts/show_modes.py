# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Show what each privacy mode would send to the cloud for one question (free: nothing is sent anywhere).

Usage:  .venv/bin/python -m scripts.show_modes [person] [question number]     e.g.  P01 3
"""
import json
import sys

import config
from src.privacy.registry import get_mode_class
from src.rag.store import PassageStore

MODE_KEYS = ["mode1", "mode2", "mode3"]          # add "mode4" here when it exists


def main(person_id="P01", number=3):
    questions = json.loads((config.DATA_DIR / "questions" / f"{person_id}.json").read_text())
    question = [q for q in questions if q["number"] == number][0]["question"]
    passages = PassageStore().search(person_id, question)       # step 2: local search, top 3
    print(f"\nPerson {person_id}, question {number}: {question}\n")
    for key in MODE_KEYS:
        mode = get_mode_class(key)()
        mode.start_session(f"show-{person_id}")
        sent, restore_info = mode.prepare(passages, question)
        print("=" * 100)
        print(f"{mode.name}: what the cloud would receive")
        print("=" * 100)
        print(sent)
        if restore_info:
            print("\nKept on the laptop to restore the answer:", restore_info)
        print()


if __name__ == "__main__":
    args = sys.argv[1:]
    main(args[0] if args else "P01", int(args[1]) if len(args) > 1 else 3)
