# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Answer accuracy: is the expected answer in the system's reply?

Rule: an answer is CORRECT if every keyword of the expected answer appears in it,
after normalising (lower case, no £ or commas, 'th/st/nd/rd' removed, spaces collapsed).
Why keywords, not an LLM judge: free, deterministic and reproducible.
Numbers must match whole ('9' does not match 'PHQ-9').
Known limitation: a correct answer written in another format (e.g. '12/10/2025') counts as wrong.
"""
import re


def normalise(text):
    text = text.lower().replace("£", "").replace(",", "")
    text = re.sub(r"(\d+)(st|nd|rd|th)\b", r"\1", text)
    return " ".join(text.split())


def contains(answer, keyword):
    """True if the normalised keyword is in the normalised answer.

    A number must match as a whole number: '9' is not found in 'PHQ-9', '14.5' or '2025'.
    Other keywords are plain substring matches.
    """
    if re.fullmatch(r"[\d.]+", keyword):
        return re.search(rf"(?<![\w.-]){re.escape(keyword)}(?![\w-]|\.\d)", answer) is not None
    return keyword in answer


def is_correct(answer, keywords):
    answer = normalise(answer)
    return all(contains(answer, normalise(k)) for k in keywords)
