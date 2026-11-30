# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Disk cache for cloud responses: an identical request is never paid for twice.

The key is a SHA-256 hash of everything that affects the answer (provider, model, effort,
prompts, max tokens). Change any of them and it is a new request.
"""
import hashlib
import json

import config


def request_key(request):
    text = json.dumps(request, sort_keys=True, ensure_ascii=False)
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def load(key):
    path = config.CACHE_DIR / f"{key}.json"
    return json.loads(path.read_text()) if path.exists() else None


def save(key, request, response):
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    (config.CACHE_DIR / f"{key}.json").write_text(
        json.dumps({"request": request, "response": response}, indent=2, ensure_ascii=False))
