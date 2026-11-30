# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Mode 3 - realistic substitution (CON-QA style, Singh et al., 2025): the same detection as Mode 2, but each
entity is replaced by a realistic fake value of the same type instead of a tag.

    'Dear Ms Ruth Griffiths, your NHS number is 483 503 0567.'
        -> 'Dear Ms Alice Walker, your NHS number is 999 214 7731.'

The swap table {real value: fake value} stays on the laptop for one session (one person's questions in a row).
After the cloud answers, restore() swaps the fake values in the answer back to the real ones. end_session()
discards the table.

Design decisions (tests/test_mode3_substitution.py and tests/test_no_leak.py check them):
  - The fake values are chosen from the session id, so the same session always gets the same fakes (a rerun
    sends identical text and hits the cache for free) and different sessions get different ones.
  - The same real value has the same fake for the whole session, not only within one question. This is the
    difference from Mode 2, whose tags are numbered per question.
  - A surname on its own ('Dear Mr Reed') gets the surname of the fake that 'Thomas Reed' got; a first name on its
    own ('Dear Thomas') gets its first name. A surname or first name shared by two people is not linked.
  - NHS numbers and phone numbers come from the ranges that are never issued (999..., Ofcom's 07700 900xxx),
    so a fake can never be a real person's. Other IDs keep their letters and punctuation and get random digits.
  - A fake is never equal to a real value in the text or to another fake in the session, so restoring is unambiguous.
  - Known limits: a title is not matched to the gender of the fake first name, and an answer that reformats a fake
    value ('9992147731' for '999 214 7731') is not restored.
"""
import random
import re
import zlib

from faker import Faker

from src.dataset.people import make_nhs_number, make_nino
from src.privacy.base import PrivacyMode
from src.privacy.mode2_masking import (add_known_values, build_analyzer, entity_values, find_entities, give_tags,
                                       mask, trusted_names, values_to_spread)


def pour(new, template):
    """Write the letters and digits of `new` into `template`, keeping its spaces and punctuation.

    pour('9992147731', '483 503 0567') -> '999 214 7731'. Returns None if the counts differ.
    """
    chars = [c for c in new if c.isalnum()]
    if len(chars) != sum(c.isalnum() for c in template):
        return None
    chars = iter(chars)
    return "".join(next(chars) if c.isalnum() else c for c in template)


class SubstitutionMode(PrivacyMode):
    """Mode 3. prepare() runs before the cloud, restore() after; both run on the laptop."""
    name = "mode3_substitution"

    def __init__(self):
        """Build the analyzer once (loading the language model takes a few seconds)."""
        self.analyzer = build_analyzer()
        self.start_session("default")

    def start_session(self, session_id):
        """Start with an empty swap table and a random generator seeded from the session id."""
        seed = zlib.crc32(session_id.encode())
        self.rng = random.Random(seed)
        self.faker = Faker("en_GB")
        self.faker.seed_instance(seed)
        self.fake_for = {}          # the swap table: real value -> fake value
        self.text = ""              # the real text of the current prepare() call; fakes must not appear in it
        self.full_name_of = {}      # 'Reed' -> 'Thomas Reed', for the surnames of the trusted names
        self.first_name_of = {}     # 'Thomas' -> 'Thomas Reed', the same for first names

    def end_session(self):
        """Discard the swap table and everything else kept from the last question."""
        self.fake_for = {}
        self.full_name_of = {}
        self.first_name_of = {}
        self.text = ""

    def prepare(self, passages, question):
        """Replace entities in all passages with fakes; return (text_to_send, {fake: real})."""
        self.text = "\n".join(p["text"] for p in passages)
        found = [find_entities(self.analyzer, p["text"]) for p in passages]
        trusted = trusted_names(passages)
        surnames = [name.split()[1] for name in trusted if len(name.split()) == 2]
        self.full_name_of = {name.split()[1]: name for name in trusted
                             if len(name.split()) == 2 and surnames.count(name.split()[1]) == 1}   # skip shared surnames
        first_names = [name.split()[0] for name in trusted if len(name.split()) == 2]
        self.first_name_of = {name.split()[0]: name for name in trusted
                              if len(name.split()) == 2 and first_names.count(name.split()[0]) == 1}

        for p, entities in zip(passages, found):                  # everything Presidio found, in reading order
            give_tags(p["text"], entities, self.fake_for, self.replacement)
        spread = values_to_spread(entity_values(passages, found), trusted)
        swapped = [mask(p["text"], add_known_values(p["text"], entities, spread), self.fake_for, self.replacement)
                   for p, entities in zip(passages, found)]
        return "\n\n".join(swapped), {fake: real for real, fake in self.fake_for.items()}

    def restore(self, answer, restore_info):
        """Put the real values back in one pass (longest fake first), so a restored value is never swapped again."""
        if not restore_info:
            return answer
        fakes = sorted(restore_info, key=len, reverse=True)
        pattern = "|".join(re.escape(fake) for fake in fakes)
        return re.sub(rf"(?<!\w)(?:{pattern})(?!\w)", lambda m: restore_info[m.group(0)], answer)

    def replacement(self, kind, value, fake_for):
        """A fake of this type for `value` that is not already taken. (The `replace` function for give_tags/mask.)"""
        if kind == "PERSON" and (value in self.full_name_of or value in self.first_name_of):
            full = self.full_name_of.get(value) or self.first_name_of[value]      # a bare surname or first name:
            if full not in fake_for:                                              # reuse that part of the fake
                fake_for[full] = self.replacement("PERSON", full, fake_for)
            parts = fake_for[full].split()
            return parts[-1] if value in self.full_name_of else parts[0]
        for _ in range(200):
            fake = self.make_fake(kind, value)
            if self.is_free(kind, fake, value, fake_for):
                return fake
        raise RuntimeError(f"could not find a free fake for a {kind}")

    def make_fake(self, kind, value):
        """One candidate fake of the right type, in the same format as the real value."""
        if kind == "PERSON":
            if len(value.split()) == 1:
                return self.faker.first_name()
            return f"{self.faker.first_name()} {self.faker.last_name()}"
        if kind == "EMAIL_ADDRESS":
            return f"{self.faker.user_name()}@example.com"
        if kind == "PHONE_NUMBER":
            fake = pour(f"07700900{self.rng.randint(0, 999):03d}", value)
        elif kind == "UK_NHS":
            fake = pour(make_nhs_number(self.rng), value)
        elif kind == "UK_NINO":
            fake = pour(make_nino(self.rng), value)
        else:
            fake = None
        return fake or re.sub(r"\d", lambda m: str(self.rng.randint(0, 9)), value)

    def is_free(self, kind, fake, value, fake_for):
        """True if the fake is not the real value, not in the real text and not already another value's fake.

        For a person it is stricter: no single name word may be shared with another fake or with the text, so a
        bare surname in the answer can only mean one person.
        """
        if fake == value or fake in self.text or fake in fake_for.values():
            return False
        if kind != "PERSON":
            return True
        taken_words = {word for other in fake_for.values() for word in other.split()}
        return not any(word in taken_words or word in self.text for word in fake.split())
