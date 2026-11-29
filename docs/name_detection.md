# Name detection in Modes 2 and 3: measurement, fix and limits

## The problem

Modes 2 and 3 use Presidio's `PERSON` detector (spaCy `en_core_web_lg`) plus our label rule (`Employee: `, `Landlord: `,
`Dr `, `Dear `...). A look at what Mode 2 sent for P07 question 2 showed the town `Carlisle` masked as a person. Measured
over all passages of all 20 people, **133 of 324 `PERSON` detections (41%) were wrong, and all 20 people were affected**:

| Kind of wrong detection | Count | Example |
|---|---|---|
| Street name straight after a house number (Faker street names look like names) | 44 | `863 [Wright Valleys]` |
| Single word: company, job title, or the word "Email" | 40 | `[Email]:`, `employed as [Nurse]` |
| Correct name that ran on into the next word, swallowing a label | 41 | `[Ruth Griffiths Payroll] number` |
| Span that swallowed the town | 8 | `[Katy Fields Huddersfield]` |

Why it matters: streets and towns are clues the design says Modes 2 and 3 should leave in place (they are measured by the
attacker, not hidden). Masking them by accident, on some documents and not others, changes the comparison between modes.
In Mode 3 a run-on span also removed words from the text (`Employee: Sharon Wells number: EMP...`).

## The fix: `tidy_person()` in `src/privacy/mode2_masking.py`

Only Presidio's `PERSON` detections are tidied, with generic rules (none mentions our dataset's words):

1. A name the label rule confirmed is kept as it is.
2. A detection straight after a house number (1-3 digits) is a street, not a person: dropped. A year (`2025 Mary Wilson`) is not a house number.
3. A leading title is left out of the span, and at most two words (first and last name) are kept.
4. A single word is dropped. Names the label rule confirmed are still masked everywhere in the text (`add_known_values`), so a
   bare surname such as `Dear Mr Reed` is still hidden.

## Result

| | Before | After |
|---|---|---|
| `PERSON` detections | 324 | 243 |
| Correct | 191 | 227 |
| Wrong | 133 (41%) | 16 (7%) |
| People with at least one wrong detection | 20 / 20 | 8 / 20 |

- The key no-leak test passes for all 20 people in Modes 2 and 3 (150 tests pass).
- A separate check for a first name or a surname appearing on its own (the key test only checks the patient's surname and the others' full
  names) found exactly the same two matches before and after, and both are companies that share a word with a person
  ("Holmes, Lloyd and Duncan", "Roberts-Taylor"), not leaks.
- Remaining wrong detections: `St Mary's` (a hospital, 5), `Katy Fields` (a street with no house number, 5), `Natasha Common`,
  `Mumbles Pier`, `Wright Mountain`, `4GS Email`, `Dear Debra`.

## Limits to state in the dissertation

- **Derived from the same 20 people.** The rules were chosen after looking at these documents, so the 7% is not a measure of
  how they would do on real letters (circularity, section 3.6).
- **Recall trade-off.** Dropping single-word detections means a first name on its own that the label rule did not confirm
  (`Hi Ruth`) would not be masked. None occurs in the dataset, but real documents could contain one.
- **Street names without a house number** and organisation names such as `St Mary's` can still be taken for people.
- Presidio itself is unchanged; the transformer model `en_core_web_trf` would probably be more accurate but is too heavy for 8 GB.

## What this changes in earlier results

The Mode 2 and Mode 3 pilots (`results/pilot_mode2.csv`, `results/pilot_mode3.csv`) were run **before** this change, on the old
detection. The text sent to the cloud differs a little now (towns and streets are no longer masked by accident), so those two
pilots should be re-run before their numbers are quoted. The Mode 1 pilot is unaffected.
