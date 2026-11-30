# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""ask_cloud(): the only function that talks to the cloud LLM.

Every call is logged in full. If the same request was made before, the cached reply is reused
(costs £0); otherwise the budget is checked, the provider is called, and the spend and reply are saved.

Providers: "deepseek" (real, paid) and "fake" (offline and free, for tests). Both return the same
dict: text, model, input_tokens, output_tokens, stop_reason.
"""
import json

import config
from src.cloud import cache, spend, traffic_log


def _call_fake(system, user, schema=None, effort=None):
    """Offline stand-in for tests: free, instant and always the same."""
    if schema:   # a valid JSON reply: the first allowed value for every field
        text = json.dumps({k: v["enum"][0] for k, v in schema["properties"].items()})
        return {"text": text, "model": "fake", "input_tokens": 0, "output_tokens": 0, "stop_reason": "end_turn"}
    text = "FAKE ANSWER based on: " + user[-200:]
    return {"text": text, "model": "fake", "input_tokens": (len(system) + len(user)) // 4,
            "output_tokens": len(text) // 4, "stop_reason": "end_turn"}


def _call_deepseek(system, user, schema=None, effort=None):
    """DeepSeek through the OpenAI SDK (its API is OpenAI-compatible), with thinking switched on.

    JSON mode guarantees valid JSON but not the schema, so the attacker prompt describes the
    format itself and parse_guesses checks every value.
    """
    from openai import OpenAI
    client = OpenAI(api_key=config.LLM_API_KEY, base_url=config.DEEPSEEK_BASE_URL)
    options = {}
    if schema:
        options["response_format"] = {"type": "json_object"}
    response = client.chat.completions.create(
        model=config.LLM_MODEL,
        max_tokens=config.MAX_OUTPUT_TOKENS,
        messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
        reasoning_effort=effort or config.LLM_EFFORT,
        extra_body={"thinking": {"type": "enabled"}},
        **options,
    )
    choice = response.choices[0]
    text = choice.message.content or ""
    if choice.finish_reason == "length":
        stop_reason = "max_tokens"
    elif choice.finish_reason == "content_filter":
        stop_reason = "refusal"
    elif not text.strip():
        stop_reason = "empty"          # JSON mode can occasionally return nothing
    else:
        stop_reason = "end_turn"
    return {"text": text, "model": response.model, "input_tokens": response.usage.prompt_tokens,
            "output_tokens": response.usage.completion_tokens, "stop_reason": stop_reason}


PROVIDERS = {"fake": _call_fake, "deepseek": _call_deepseek}


def ask_cloud(system, user, session, schema=None, effort=None):
    """Send one request to the cloud LLM, or reuse the cached reply. Returns the reply text.

    effort overrides config.LLM_EFFORT for this call (the attacker uses a higher effort).
    """
    effort = effort or config.LLM_EFFORT
    provider = config.LLM_PROVIDER
    model = "fake" if provider == "fake" else config.LLM_MODEL
    if provider != "fake" and not config.LLM_API_KEY:
        raise RuntimeError("No API key: copy .env.example to .env and set LLM_API_KEY")

    request = {"provider": provider, "model": model, "effort": effort,
               "max_tokens": config.MAX_OUTPUT_TOKENS, "system": system, "user": user, "schema": schema}
    key = cache.request_key(request)
    hit = cache.load(key)

    if hit:
        reply = hit["response"]
    else:
        spend.check_budget(model, len(system) + len(user))
        reply = PROVIDERS[provider](system, user, schema, effort)
        reply["cost_gbp"] = spend.record(model, reply["input_tokens"], reply["output_tokens"],
                                         session.get("purpose", ""))
        if reply["stop_reason"] in ("max_tokens", "refusal", "empty"):
            # Sent and paid for, so it is logged, but unusable: never cache it.
            traffic_log.log_call(session, system, user, reply["text"], cached=False, model=reply["model"])
            raise RuntimeError(f"Unusable cloud reply (stop_reason={reply['stop_reason']}); paid for, not cached")
        cache.save(key, request, reply)

    traffic_log.log_call(session, system, user, reply["text"], cached=bool(hit), model=reply["model"])
    return reply["text"]
