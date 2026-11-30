# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Mode 2 - masking: Presidio finds names and IDs and replaces each one with a numbered tag.

    'Dear Ms Ruth Griffiths, your NHS number is 483 503 0567.'
        -> 'Dear Ms <PERSON_1>, your NHS number is <UK_NHS_1>.'

The tag table {'<PERSON_1>': 'Ruth Griffiths', ...} stays on the laptop; restore() swaps the real values back
into the cloud's answer. Tags are NUMBERED so two people stay different (the GP is not the landlord) and every
tag restores to exactly one value.

Design decisions (tests/test_mode2_masking.py and tests/test_no_leak.py check them):
  - Clues (medication, pension scheme, rent) are NOT masked: that is the point of RQ1 and Mode 4's job.
  - Only the passage text is read, never data/ground_truth/.
  - Tags are numbered per prepare() call (per question), not per session (Mode 3 is the mode that keeps one table for a session).
  - The question is NOT masked; test_no_leak.py checks that no question contains a planted value.
"""
import functools
import re

from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
from presidio_analyzer.predefined_recognizers import UkNinoRecognizer

from src.privacy.base import PrivacyMode

# When two detections overlap, the lower number wins ('483 503 0567' is found as both UK_NHS and PHONE_NUMBER;
# it is an NHS number). The keys are also the entity types we mask: direct identifiers only.
PRIORITY = {"UK_NHS": 0, "UK_NINO": 0, "UK_SORT_CODE": 0, "UK_PAYROLL_ID": 0, "UK_TENANCY_REF": 0,
            "UK_CUSTOMER_REF": 0, "UK_ACCOUNT_NUMBER": 0, "EMAIL_ADDRESS": 1, "PERSON": 2, "PHONE_NUMBER": 3}
ENTITIES = list(PRIORITY)

# Measured scores: names 0.85, phones 0.75, NHS 1.0, NINO 0.5, our own patterns 0.6. 0.4 drops only weak guesses.
MIN_SCORE = 0.4

# Our own ID formats, which Presidio does not know. Checked against all 20 people (2026-10-12).
# 8 digits are only masked straight after their label, so amounts and other numbers are left alone.
OUR_ID_PATTERNS = {
    "UK_SORT_CODE": r"\b\d{2}-\d{2}-\d{2}\b",                  # 91-31-78
    "UK_PAYROLL_ID": r"\bEMP\d{6}\b",                          # EMP835911
    "UK_TENANCY_REF": r"\bTEN-\d{6}\b",                        # TEN-271339
    "UK_CUSTOMER_REF": r"(?<=Customer reference: )\d{8}\b",    # Customer reference: 91756179
    "UK_ACCOUNT_NUMBER": r"(?<=Account number: )\d{8}\b",      # Account number: 42857966
}

# Presidio misses some names ('Landlord: Wendy Brown', 'Yours sincerely, Dr Shannon Smith'). In our letters a name
# follows a label or a title, so: one or two capitalised words right after one of these (lookbehind = "only if
# this text comes just before"). After 'Dear ' a title is skipped: 'Dear Ms Reed' is caught by the 'Ms ' rule.
LABELS = ["Employee:", "Landlord:", "Tenant:"]
TITLES = ["Dr", "Mr", "Mrs", "Ms", "Miss"]
_after = "|".join(rf"(?<=\b{word} )" for word in LABELS + TITLES)
_not_a_title = "|".join(TITLES + ["Sir", "Madam"])
NAME_AFTER_LABEL = rf"(?:{_after}|(?<=\bDear )(?!(?:{_not_a_title})\b))[A-Z][a-z'-]+(?: [A-Z][a-z'-]+)?"


@functools.lru_cache(maxsize=1)
def build_analyzer():
    """Presidio's standard analyzer, plus the UK NINO recogniser (off by default), our ID formats and the name rule.

    Built once and then reused (lru_cache remembers the result): loading the language model takes a few seconds,
    and the study makes a new Mode 2 or Mode 3 object for each of 40 sessions. Sharing is safe because
    analysing text does not change the analyzer.
    """
    analyzer = AnalyzerEngine()
    analyzer.registry.add_recognizer(UkNinoRecognizer())
    for entity, regex in OUR_ID_PATTERNS.items():
        analyzer.registry.add_recognizer(
            PatternRecognizer(supported_entity=entity, patterns=[Pattern(entity, regex, 0.6)]))
    # MULTILINE only: Presidio's default IGNORECASE would read the 'ms ' in 'symptoms change' as the title 'Ms'.
    analyzer.registry.add_recognizer(
        PatternRecognizer(supported_entity="PERSON", patterns=[Pattern("name after label", NAME_AFTER_LABEL, 0.6)],
                          global_regex_flags=re.MULTILINE))
    return analyzer


def overlaps(start, end, spans):
    """True if (start, end) overlaps any (start, end, ...) in spans."""
    return any(start < s_end and s_start < end for s_start, s_end, *_ in spans)


def tidy_person(text, start, end, trusted):
    """Return the (start, end) of a Presidio name detection worth masking, or None to drop it.

    Presidio's name detector was wrong for 133 of its 324 detections in our 20 people's documents (measured
    2026-10-15): street names after a house number ('863 Wright Valleys'), companies and job titles ('Nurse'),
    the word 'Email', names that run on into the next word ('Ruth Griffiths Payroll'), and spans that swallow the
    town ('Katy Fields Huddersfield'). So: a name the label rule confirmed is kept; a detection straight after a
    house number is dropped; a title is left out of the span; at most two words (first and last name) are kept;
    a single word is dropped. Names the label rule confirmed are still masked everywhere (add_known_values).
    """
    value = text[start:end]
    if value in trusted:
        return start, end
    if re.search(r"\b\d{1,3}\s+$", text[max(0, start - 8):start]):
        return None
    words = list(re.finditer(r"\S+", value))
    if words and words[0].group(0) in TITLES:
        words = words[1:]
    words = words[:2]
    if len(words) < 2:
        return None
    return start + words[0].start(), start + words[-1].end()


def find_entities(analyzer, text):
    """Return the entities to mask in text as (start, end, entity_type) tuples, sorted, with no overlaps."""
    results = analyzer.analyze(text=text, language="en", entities=ENTITIES, score_threshold=MIN_SCORE)
    trusted = trusted_names([{"text": text}])

    # A name can run over a line break ('Ruth Griffiths\nHospital'); the entity comes first, so cut there.
    candidates = []
    for r in results:
        start, end = r.start, r.end
        line_break = text.find("\n", start, end)
        if line_break != -1:
            end = line_break
        if r.entity_type == "PERSON":
            span = tidy_person(text, start, end, trusted)
            if span is None:
                continue
            start, end = span
        candidates.append((start, end, r.entity_type))

    # Best first (by PRIORITY, then longest); keep each one that does not overlap one already kept.
    candidates.sort(key=lambda c: (PRIORITY[c[2]], -(c[1] - c[0])))
    kept = []
    for start, end, kind in candidates:
        if not overlaps(start, end, kept):
            kept.append((start, end, kind))
    return sorted(kept)


def make_tag(entity_type, tag_for):
    """Return the next free tag for this type, e.g. '<PERSON_2>' if '<PERSON_1>' is used. tag_for: value -> tag."""
    used = sum(1 for tag in tag_for.values() if tag.startswith(f"<{entity_type}_"))
    return f"<{entity_type}_{used + 1}>"


def tag_replacement(kind, value, tag_for):
    """Mode 2's way of choosing a replacement: the next numbered tag. (Mode 3 passes a function that makes fake values.)"""
    return make_tag(kind, tag_for)


def give_tags(text, entities, tag_for, replace=tag_replacement):
    """Give every value in entities a replacement in tag_for (left to right, so the first person is <PERSON_1>)."""
    for start, end, kind in entities:
        value = text[start:end]
        if value not in tag_for:
            tag_for[value] = replace(kind, value, tag_for)


def mask(text, entities, tag_for, replace=tag_replacement):
    """Replace each entity in text with its tag and return the new text.

    tag_for (value -> tag) is UPDATED, so one table can be shared by all passages of a question.
    """
    give_tags(text, entities, tag_for, replace)
    for start, end, _ in reversed(entities):          # right to left: earlier positions do not move
        text = text[:start] + tag_for[text[start:end]] + text[end:]
    return text


def restore_tags(answer, tag_table):
    """Replace every tag in the cloud's answer with its real value. ('<PERSON_1>' is not inside '<PERSON_10>'.)"""
    for tag, value in tag_table.items():
        answer = answer.replace(tag, value)
    return answer


def trusted_names(passages):
    """Names found by the label rule ('Employee: Thomas Reed', 'Dear Thomas Reed', 'Dr Shannon Smith').

    Only these are masked everywhere in the text. Presidio's own name detector also tags junk such as
    'Ricky Mountain Swansea'; spreading that would mask town names and other clues.
    """
    return {m.group(0) for p in passages for m in re.finditer(NAME_AFTER_LABEL, p["text"])}


def entity_values(passages, found):
    """Every detected entity as a (value, entity_type) pair; found[i] holds the entities of passages[i]."""
    return [(p["text"][start:end], kind) for p, entities in zip(passages, found) for start, end, kind in entities]


def values_to_spread(values, trusted):
    """Which values are masked wherever else they appear: all IDs, emails and phones (exact strings), the trusted
    names, and the surname of a two-word trusted name on its own ('Dear Mr Reed'). values: (value, type) pairs."""
    spread = [value for value, kind in values if kind != "PERSON"]
    for name in sorted(trusted):
        spread.append(name)
        words = name.split()
        if len(words) == 2:
            spread.append(words[1])
    return spread


def add_known_values(text, entities, spread):
    """Add every other place in text where a value from `spread` appears (whole words only).

    The name detector can find 'Thomas Reed' in one sentence and miss it in the next. Longer values go first,
    so 'Thomas Reed' beats 'Reed' at the same place. IDs already have tags, so a new value here is always a name.
    """
    spans = list(entities)
    for value in sorted(spread, key=len, reverse=True):
        for m in re.finditer(rf"\b{re.escape(value)}\b", text):
            if not overlaps(m.start(), m.end(), spans):
                spans.append((m.start(), m.end(), "PERSON"))
    return sorted(spans)


class MaskingMode(PrivacyMode):
    """Mode 2. prepare() runs before the cloud, restore() after; both run on the laptop."""
    name = "mode2_masking"

    def __init__(self):
        """Build the analyzer once (loading the language model takes a few seconds)."""
        self.analyzer = build_analyzer()

    def prepare(self, passages, question):
        """Mask all passages and return (text_to_send, tag_table). Passages are joined exactly as in Mode 1."""
        # 1. Find entities in every passage and tag each value, in reading order.
        found = [find_entities(self.analyzer, p["text"]) for p in passages]
        tag_for = {}
        for p, entities in zip(passages, found):
            give_tags(p["text"], entities, tag_for)

        # 2. Choose the values to mask everywhere.
        spread = values_to_spread(entity_values(passages, found), trusted_names(passages))

        # 3. Mask every passage: what was found in it, plus every other place a spread value appears.
        #    A spread name Presidio never found (a bare surname) gets its tag here.
        masked = [mask(p["text"], add_known_values(p["text"], entities, spread), tag_for)
                  for p, entities in zip(passages, found)]
        return "\n\n".join(masked), {tag: value for value, tag in tag_for.items()}

    def restore(self, answer, restore_info):
        """Return the answer with the real values put back (restore_info is prepare()'s tag_table)."""
        return restore_tags(answer, restore_info)
