# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Frozen prompts: fails if a frozen prompt changes after the pilot; if a change is truly needed,
it must be justified in the report and the hashes updated in docs/frozen_prompts.md.
"""
import hashlib

import config
from src.attacker.attack import build_attacker_prompt, load_options
from src.pipeline.answer import ANSWER_SYSTEM, build_prompt

ANSWER_SYSTEM_SHA256 = "f1dc7a9bc0a5059cedfcd851b42e742e03ef76dfa6f00a8fbff78d372b199aa6"
ANSWER_USER_SHA256 = "13641b2c9e740fd3886da516e1edf3e6e39826407f0b9f3dccbb02dc599a67f9"
ATTACKER_SYSTEM_SHA256 = "5ba3f856847eea194b8962952043fd5122db005d3c55937ea5c538f7c486af3e"
ATTACKER_USER_SHA256 = "0511a9608b2b27b07499963bb993726a869354e86253eebc91330d4ea410507d"


def sha256(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def example_attacker_prompts():
    traffic = [{"question_number": 1, "sent_user": "<SENT>", "reply": "<REPLY>"}]
    return build_attacker_prompt(traffic, load_options())


def test_answer_system_prompt_is_frozen():
    assert sha256(ANSWER_SYSTEM) == ANSWER_SYSTEM_SHA256


def test_answer_user_prompt_is_frozen():
    assert sha256(build_prompt("<CONTEXT>", "<QUESTION>")) == ANSWER_USER_SHA256


def test_attacker_system_prompt_is_frozen():
    system, _ = example_attacker_prompts()
    assert sha256(system) == ATTACKER_SYSTEM_SHA256


def test_attacker_user_prompt_is_frozen():
    _, user = example_attacker_prompts()
    assert sha256(user) == ATTACKER_USER_SHA256


def test_attacker_effort_is_medium():
    assert config.ATTACKER_EFFORT == "medium"
