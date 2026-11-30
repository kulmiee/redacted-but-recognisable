# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Log, in full, everything that is sent to the cloud.

One JSON-lines file per session. The attacker reads ONLY these files,
which is exactly what a curious cloud provider would see.
"""
import json
from datetime import datetime

import config


def log_call(session, system, user, reply, cached, model=None):
    """session is a dict like {"session_id", "person_id", "mode", "question_number", "purpose"}."""
    log_dir = config.LOG_DIR
    log_dir.mkdir(parents=True, exist_ok=True)
    entry = {"time": datetime.now().isoformat(timespec="seconds"), **session,
             "sent_system": system, "sent_user": user, "reply": reply, "from_cache": cached, "model": model}
    with open(log_dir / f"{session['session_id']}.jsonl", "a") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def read_session(session_id):
    path = config.LOG_DIR / f"{session_id}.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text().splitlines()]
