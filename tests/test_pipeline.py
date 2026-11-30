# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Milestone 3 tests: retrieval, cloud cache, spend tracking, traffic logging, Mode 1 end to end.

All tests use the offline 'fake' provider, so they are free and need no API key.
"""
import json
import sys
import types

import pytest

import config
from src.cloud import spend
from src.cloud.client import ask_cloud
from src.cloud.traffic_log import read_session
from src.pipeline.answer import answer_question
from src.pipeline.scoring import is_correct, normalise
from src.privacy.mode1_none import NoProtection
from src.rag.pdf_reader import split_into_passages
from src.rag.store import PassageStore


@pytest.fixture(autouse=True)
def temp_folders(tmp_path, monkeypatch):
    """Every test gets its own empty cache, log and spend file, and the fake provider."""
    monkeypatch.setattr(config, "CACHE_DIR", tmp_path / "cache")
    monkeypatch.setattr(config, "LOG_DIR", tmp_path / "logs")
    monkeypatch.setattr(config, "SPEND_FILE", tmp_path / "spend.csv")
    monkeypatch.setattr(config, "LLM_PROVIDER", "fake")


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    s = PassageStore(path=tmp_path_factory.mktemp("chroma"))
    for pid in ("P01", "P02"):
        s.add_person(pid)
    return s


SESSION = {"session_id": "test-session", "person_id": "P01", "mode": "mode1_none", "question_number": 1}


# --- retrieval ---

def test_passages_are_groups_of_lines():
    assert split_into_passages("a\nb\n\nc\nd\ne", lines_per_passage=2) == ["a b", "c d", "e"]


def test_search_only_returns_that_persons_passages(store):
    results = store.search("P01", "What is my payroll number?")
    assert len(results) == config.TOP_K
    assert all(r["id"].startswith("P01-") for r in results)


def test_search_finds_the_right_document(store):
    results = store.search("P01", "What is my payroll number?")
    assert results[0]["document"] == "payslip"


# --- cloud layer ---

def test_identical_request_is_cached_and_costs_nothing_twice():
    first = ask_cloud("sys", "hello", SESSION)
    second = ask_cloud("sys", "hello", SESSION)
    assert first == second
    rows = config.SPEND_FILE.read_text().strip().splitlines()
    assert len(rows) == 2                                   # header + ONE paid call
    assert [e["from_cache"] for e in read_session("test-session")] == [False, True]


def test_different_request_is_not_cached():
    ask_cloud("sys", "hello", SESSION)
    ask_cloud("sys", "hello again", SESSION)
    assert len(config.SPEND_FILE.read_text().strip().splitlines()) == 3


def test_everything_sent_is_logged_in_full():
    ask_cloud("the system prompt", "the full user text", SESSION)
    entry = read_session("test-session")[0]
    assert entry["sent_system"] == "the system prompt"
    assert entry["sent_user"] == "the full user text"
    assert entry["person_id"] == "P01" and entry["mode"] == "mode1_none"


def test_budget_blocks_a_call_that_could_overspend(monkeypatch):
    monkeypatch.setattr(config, "BUDGET_GBP", 0.01)
    with pytest.raises(spend.BudgetExceeded):
        spend.check_budget("deepseek-v4-pro", prompt_chars=1000)


def test_spend_is_totalled_from_the_ledger():
    spend.record("deepseek-v4-pro", 1_000_000, 0, "test")        # 1M input tokens = $1.32
    assert spend.total_spent() == pytest.approx(1.32 * config.GBP_PER_USD)


def test_real_provider_without_key_refuses_to_run(monkeypatch):
    monkeypatch.setattr(config, "LLM_PROVIDER", "deepseek")
    monkeypatch.setattr(config, "LLM_API_KEY", "")
    with pytest.raises(RuntimeError, match="No API key"):
        ask_cloud("sys", "hello", SESSION)


# --- Mode 1 end to end ---

def test_mode1_sends_passages_unchanged_and_logs_them(store):
    result = answer_question(store, NoProtection(), "P01", "What is my payroll number?", SESSION)
    sent = read_session("test-session")[0]["sent_user"]
    for passage in result["passages"]:
        assert passage["text"] in sent
    assert result["answer"] == result["cloud_answer"]         # Mode 1 restores nothing


def test_mode1_leaks_the_real_name(store):
    """Baseline check: with no protection, the planted name DOES reach the cloud."""
    truth = json.loads((config.DATA_DIR / "ground_truth" / "P01.json").read_text())
    answer_question(store, NoProtection(), "P01", "Which doctor wrote to me after my appointment?", SESSION)
    assert truth["identifiers"]["name"] in read_session("test-session")[0]["sent_user"]


# --- answer scoring ---

def test_scoring_normalises_money_and_ordinals():
    assert normalise("£3,122.25 on the 28th") == "3122.25 on the 28"
    assert is_correct("Your gross pay was £3,122.25.", ["3,122.25"])
    assert is_correct("You are paid on the 28th.", ["28th"])
    assert not is_correct("Not found", ["3,122.25"])


def test_scoring_number_must_match_whole():
    assert is_correct("Your PHQ-9 score is 9.", ["9"])
    assert not is_correct("Your PHQ-9 score is 14.", ["9"])
    assert not is_correct("The rate is 14.5 percent.", ["4.5"])
    assert is_correct("The rate is 4.5 percent.", ["4.5"])
    assert is_correct("It ends on 12 March 2025.", ["12"])
    assert not is_correct("It ends in 2025.", ["12"])


def test_truncated_or_refused_reply_is_logged_but_never_cached(monkeypatch):
    """A cut-off or refused reply was really sent (so it is logged) but must never be cached and reused."""
    from src.cloud import client
    monkeypatch.setitem(client.PROVIDERS, "fake", lambda system, user, schema=None, effort=None: {
        "text": "", "model": "fake", "input_tokens": 1, "output_tokens": 1, "stop_reason": "max_tokens"})
    with pytest.raises(RuntimeError, match="not cached"):
        ask_cloud("sys", "hello", SESSION)
    assert not config.CACHE_DIR.exists() or not list(config.CACHE_DIR.glob("*.json"))
    assert len(read_session("test-session")) == 1


def test_log_records_which_model_answered():
    ask_cloud("sys", "hello", SESSION)
    assert read_session("test-session")[0]["model"] == "fake"


def fake_openai(monkeypatch, content, finish_reason):
    """Put a fake 'openai' module in place of the real one; returns the dict that records the call."""
    seen = {}

    def create(**kwargs):
        seen.update(kwargs)
        message = types.SimpleNamespace(content=content)
        choice = types.SimpleNamespace(message=message, finish_reason=finish_reason)
        usage = types.SimpleNamespace(prompt_tokens=10, completion_tokens=5)
        return types.SimpleNamespace(choices=[choice], model="deepseek-v4-pro", usage=usage)

    class FakeOpenAI:
        def __init__(self, api_key, base_url):
            seen["base_url"] = base_url
            self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=create))

    monkeypatch.setitem(sys.modules, "openai", types.SimpleNamespace(OpenAI=FakeOpenAI))
    return seen


def test_deepseek_maps_finish_reasons_and_flags_empty_replies(monkeypatch):
    from src.cloud.client import _call_deepseek
    for content, finish, expected in [("hi", "stop", "end_turn"), ("cut", "length", "max_tokens"),
                                      ("", "content_filter", "refusal"), ("  ", "stop", "empty"),
                                      (None, "stop", "empty")]:
        fake_openai(monkeypatch, content, finish)
        reply = _call_deepseek("sys", "user")
        assert reply["stop_reason"] == expected
        assert reply["input_tokens"] == 10 and reply["output_tokens"] == 5


def test_deepseek_sends_json_mode_only_with_a_schema_and_passes_effort(monkeypatch):
    from src.cloud.client import _call_deepseek
    seen = fake_openai(monkeypatch, "{}", "stop")
    _call_deepseek("sys", "user", effort="high")
    assert "response_format" not in seen and seen["reasoning_effort"] == "high"
    assert seen["base_url"] == config.DEEPSEEK_BASE_URL
    _call_deepseek("sys", "user", schema={"type": "object"}, effort="low")
    assert seen["response_format"] == {"type": "json_object"} and seen["reasoning_effort"] == "low"


def test_empty_deepseek_reply_is_logged_but_never_cached(monkeypatch):
    from src.cloud import client
    monkeypatch.setitem(client.PROVIDERS, "fake", lambda system, user, schema=None, effort=None: {
        "text": "", "model": "fake", "input_tokens": 1, "output_tokens": 1, "stop_reason": "empty"})
    with pytest.raises(RuntimeError, match="not cached"):
        ask_cloud("sys", "hello", SESSION)
    assert not config.CACHE_DIR.exists() or not list(config.CACHE_DIR.glob("*.json"))


def test_mode_switch_returns_each_mode_class():
    from src.privacy.registry import MODE_CLASSES, get_mode_class
    assert set(MODE_CLASSES) == {"mode1", "mode2", "mode3", "mode4"}
    assert get_mode_class("mode1")().name == "mode1_none"
    assert get_mode_class("mode4").name == "mode4_minimisation"
