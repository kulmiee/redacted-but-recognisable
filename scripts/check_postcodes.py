# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Check that none of the fictional people's postcodes is a real one, and replace any that are.

Why: the postcode area and district (e.g. NR2) are real so that the town can be inferred, but the rest is
random, so a postcode can coincide with a real address. The project promises fictional data only.

How: each postcode is looked up on postcodes.io (a free, open-source service built from the ONS Postcode
Directory). A postcode counts as REAL if it is current OR terminated there. Only invented postcode strings
are sent; nothing personal. Real ones are added to data/real_postcodes_found.txt; the generator then steps
past them (src/dataset/people.py) and the new postcodes are checked again, until none is real.

Usage:  .venv/bin/python -m scripts.check_postcodes
Writes: data/real_postcodes_found.txt (only if some were real) and docs/postcode_check.md (the record).
"""
import time
from datetime import date
from urllib.parse import quote

import requests

import config
from src.dataset import people

API = "https://api.postcodes.io"
MAX_ROUNDS = 60
REPORT = config.ROOT / "docs" / "postcode_check.md"


def is_real(postcode):
    """True if postcodes.io lists the postcode as current or terminated.

    A failed lookup raises an error: not knowing must never be treated as 'not real'.
    """
    code = quote(postcode)
    current = requests.get(f"{API}/postcodes/{code}/validate", timeout=15)
    current.raise_for_status()
    if current.json()["result"]:
        return True
    terminated = requests.get(f"{API}/terminated_postcodes/{code}", timeout=15)
    if terminated.status_code == 404:
        return False
    terminated.raise_for_status()
    return True


def current_postcodes():
    """The postcode of every generated person, as the generator makes them right now."""
    return {person["id"]: person["address"]["postcode"] for person in people.generate_people()}


def remember_real(found):
    """Add postcodes found to be real to the list the generator avoids."""
    already = people.real_postcodes_found()
    people.REAL_POSTCODES_FILE.write_text("\n".join(sorted(already | set(found))) + "\n")


def write_report(final, rounds):
    """Write the record of the check, for the report and for the next person to read."""
    lines = ["# Postcode check", "",
             f"Run on {date.today().isoformat()} with `scripts/check_postcodes.py`.", "",
             "Every postcode in the dataset was looked up on postcodes.io (built from the ONS Postcode Directory). "
             "A postcode counts as real if it is current or terminated there. Real ones were replaced and the new "
             "ones checked again, until none was real.", "",
             "| Round | Newly looked up | Real in the current set |", "|---|---|---|"]
    lines += [f"| {n} | {checked} | {real} |" for n, checked, real in rounds]
    lines += ["", "Final postcodes (none exist on postcodes.io):", ""]
    lines += [f"- {pid}: {postcode}" for pid, postcode in sorted(final.items())]
    REPORT.write_text("\n".join(lines) + "\n")


def main():
    rounds = []
    known = {}                                    # postcode -> real?  Each one is looked up only once
    for number in range(1, MAX_ROUNDS + 1):
        final = current_postcodes()
        new = [postcode for postcode in sorted(set(final.values())) if postcode not in known]
        for postcode in new:
            known[postcode] = is_real(postcode)
            time.sleep(0.2)                       # be polite to a free service
        real = [postcode for postcode in set(final.values()) if known[postcode]]
        rounds.append((number, len(new), len(real)))
        print(f"Round {number}: {len(new)} looked up, {len(real)} real in the current set")
        if not real:
            write_report(final, rounds)
            print(f"None real. Record written to {REPORT.relative_to(config.ROOT)}")
            return
        remember_real(real)
    raise SystemExit("Still finding real postcodes after the maximum number of rounds")


if __name__ == "__main__":
    main()
