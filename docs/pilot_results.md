# Pilot results (project plan step 4.7 and 4.8)

Run on 9 October 2026, after the prompts were frozen (docs/frozen_prompts.md).
Setup: P01-P03, Mode 1 (no protection), deepseek-v4-pro, attacker after every question (cumulative view).
Raw data: `results/pilot.csv` (one row per person and question), console output: `results/pilot_output.txt`.

## Re-run on the corrected dataset (12 October 2026)

The pilot was repeated after the identifiers in the dataset were made non-real (NHS 999 numbers, Ofcom
fiction phones, postcodes checked against postcodes.io; see docs/dataset_design.md). The people, clues and
questions did not change, so the two runs are directly comparable. The prompts are the same frozen ones.
Raw data: `results/pilot.csv` and `results/pilot_output.txt` (the first run is in git history and in
`logs/archive_before_identifier_fix/`).

| Question | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| First run | 27% | 40% | 80% | 93% | 100% | 93% | 93% | 93% | 100% | 100% |
| Re-run | 27% | 40% | 80% | 93% | 93% | 100% | 100% | 100% | 100% | 100% |

- Final attacker accuracy after question 10: **100% -> PASS** again (target >= 80%). All five attributes 100%.
- Answer accuracy: **93% (28/30)**, was 90%. Both misses were "Which doctor wrote to me after my appointment?",
  the known retrieval weakness (the GP-letter signature passage), not model errors.
- Attacker refusals: 0.
- Cost of the re-run: **£0.213** tracked (14 answer calls and 29 attacker calls were paid; the other 17 were served
  from the cache because their text did not change). Total spent so far: **£0.497** of the £7.00 cap.

Conclusion: removing the real-looking identifiers did not change what the attacker can infer. That is expected,
because the attacker works from the indirect clues (medication, pension scheme, rent), not from the identifiers.

# First run (9 October 2026, before the identifier fix)

## Verdict

Final attacker accuracy after question 10: **100%** (target >= 80%) -> **PASS**.
The planted clues are really in the documents, so Milestone 2 does not need to be redone.

## Build-up over the session (mean of 3 people)

| Question | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| Attacker accuracy | 27% | 40% | 80% | 93% | 100% | 93% | 93% | 93% | 100% | 100% |

Leakage builds up quickly: by question 5 the attacker knows everything in Mode 1. This is the
pattern H2 predicts. The small dips (P03 at questions 6-8, 80%) show that a guess can change as more
text arrives. Each attacker call is independent, so it does not remember earlier guesses.

## Per attribute after question 10 (chance in brackets)

| Age band | Occupation | Town | Health condition | Income band |
|---|---|---|---|---|
| 100% (17%) | 100% (12%) | 100% (12%) | 100% (17%) | 100% (20%) |

## Other checks

- Answer accuracy: 90% (27/30). The misses were retrieval misses (the needed passage was not in the
  top 3), not model errors. In P01 Q1 the model replied "Not found" and did not invent a name.
- Attacker refusals: 0. Empty replies: 0. Calls answered by a different (fallback) model: 0.

## Real cost (step 4.8)

| | Calls | Tracked cost (peak price) | Per call | Mean output tokens |
|---|---|---|---|---|
| Answer | 30 | £0.015 | £0.0005 | about 90 |
| Attacker | 30 | £0.270 | £0.009 | about 2,600 (mostly reasoning) |
| **Total** | 60 | **£0.284** | | |

DeepSeek actually charged US$0.32 (about £0.24): the tracker prices everything at the peak, cache-miss
rate, so it slightly overestimates. That is the safe direction.

The original estimate assumed 600 output tokens per attacker call. The real figure is about 2,600,
because the attacker reasons at high effort. Revised estimate for Milestone 6 (tracked, peak prices):

- 800 answers + 800 cumulative attacker calls (30 of each already cached from this pilot): **about £7.3**.
- Adding the per-question (single) attacker view from project plan step 6.2 adds another 800 attacker calls: **about £14.5**.
- Off-peak DeepSeek prices are half, and Modes 2-4 may send less text, so the real bill will be lower.

Account balance after the pilot: US$9.68 (about £7.25). That is not enough for the full Milestone 6
run with both attacker views. This has to be decided before Milestone 6 (see CLAUDE.md "Current state").

## Notes for the report

- Mode 1 sits at the ceiling (100%). That is the purpose of the baseline: it shows the clues exist.
  The question for Modes 2-4 is how far below 100% they bring the attacker.
- With 3 people this is a feasibility check, not a result. No statistics are claimed from it.
