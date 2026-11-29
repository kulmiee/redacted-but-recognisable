# Mode 4 model comparison (project plan step 5.6)

Local measurement only. Not a pilot, not answer accuracy, and no cloud call was made.

Run on 13 November 2026 on the project laptop (M1, 8 GB RAM, Ollama 0.35.0), from commit `f0d6388`.
Script: `scripts/compare_mode4_models.py`. Raw replies: `results/mode4_model_comparison/comparison_2026-11-13.json`.

## What was run

The 30 pilot questions (P01–P03 × 10). For each question the top 3 passages were retrieved once and the same
passages were given to each model with each prompt. 2 models × 2 prompts × 30 questions = 120 local calls.
Settings are the Mode 4 settings: `temperature` 0, `num_ctx` 2048.

- Models: `qwen2.5:3b`, `qwen2.5:7b`.
- Prompts: `mr6` is the frozen wording in `docs/mode4_prompt.md`. `candidate` is the experimental wording in
  `scripts/mode4_local_diagnostic.py`.

## Result

| Model | Prompt | Reply kept by filter | Answer still in kept text | Text kept | Seconds per call (mean / max) | Failed calls |
|---|---|---|---|---|---|---|
| 3B | mr6 | 28 of 30 | 25 of 28 | 9% | 1.6 / 5.6 | 0 |
| 3B | candidate | 25 of 30 | 21 of 28 | 8% | 1.3 / 2.9 | 0 |
| 7B | mr6 | 30 of 30 | 28 of 28 | 8% | 6.5 / 23.8 | 0 |
| 7B | candidate | 27 of 30 | 26 of 28 | 7% | 15.5 / 63.6 | 0 |

"Of 28": the retrieved passages contained the expected answer for 28 of the 30 questions. The two without it are
"Which doctor wrote to me after my appointment?" for P01 and P02 (the known retrieval miss). No minimiser can keep
an answer that was not retrieved.

"Answer still in kept text" uses the project's keyword scorer (`src/pipeline/scoring.py`) on the text Mode 4 would
send. "Text kept" is characters kept divided by characters in the three passages, averaged over the 30 questions.

## Answers lost when the passages had them

| Model | Prompt | Question | What happened |
|---|---|---|---|
| 3B | mr6 | P02 Q3 hospital appointment | Joined two fields into one line; filter rejected it |
| 3B | mr6 | P03 Q8 which doctor wrote | Copied a different sentence |
| 3B | mr6 | P03 Q9 bank relationship contact | Reply rejected by the filter |
| 3B | candidate | P01 Q4, P03 Q5 take-home pay | Copied the "Notes:" line instead |
| 3B | candidate | P02 Q5 take-home pay | Added "Passes 1:" in front; filter rejected it |
| 3B | candidate | P01 Q9, P02 Q7, P03 Q2 landlord | Replied "Nothing" |
| 3B | candidate | P03 Q9 bank relationship contact | Reply rejected by the filter |
| 7B | candidate | P01 Q2, P03 Q1 payroll number | Changed the label to "PAYROLL number"; filter rejected it |
| 7B | mr6 | none | |

## Memory

Swap in use while each model was loaded (`sysctl vm.swapusage`): 12.8 GB with the 3B, 15.4 GB with the 7B.
Other applications were open, so these are not clean figures for the models alone. Ollama reported 2.1 GB (3B) and
4.6 GB (7B) for the loaded model. No call failed or timed out.

## Limits

- One run, 30 questions, three people. These three people are also in the full study.
- It measures what Mode 4 would send, not whether the cloud model then answers correctly.
- It does not measure attacker accuracy. "Text kept" is only a rough sign of how much is exposed.
- Timing was taken with the laptop already swapping.

## Decision

Decided by the student on 13 November 2026.

- **Model: `qwen2.5:7b`** (`config.OLLAMA_MODEL`). With the frozen prompt it kept the answer for 28 of the 28
  questions whose passages contained it; the 3B kept 25. Both sent about the same share of the text (8% and 9%),
  so the gain in kept answers did not come from sending more.
- **Prompt: the frozen `mr6` wording is kept.** The candidate wording kept fewer answers on both models.
- **Fallback (project plan step 5.7): not built.** The PDD asks for it only if Ollama is too slow or unstable. No call failed
  or timed out, and the 7B averaged 6.5 s per call.
- **Cost accepted:** the 7B is about four times slower and uses more memory, so other applications are closed
  for the full run. The runner can resume if it stops.

## Paid pilot on the 7B (15 November 2026)

The local measurement above shows what is sent, not whether the cloud model then answers correctly. So the Mode 4
pilot (`scripts/run_pilot.py --mode mode4`, P01–P03) was re-run on the 7B.

| Model | Answer accuracy | Attacker accuracy after Q10 | Empty kept copy | Cost |
|---|---|---|---|---|
| 3B (6 November) | 70% | 53% | 2 | £0.58 |
| 7B (15 November, clean run) | 93% | 47% | 0 | £0.41 |

The two wrong answers on the 7B are "Which doctor wrote to me after my appointment?" for P01 and P02, the retrieval
miss above. Modes 1–3 also scored 93% in the pilot. All 30 questions were sent exactly the text the 7B kept in the
local comparison. Files: `results/pilot_mode4.csv` (7B) and `results/pilot_mode4_3b_2026-11-06.csv` (3B).

**A first 7B run that day was not used.** It printed three Apple GPU "Insufficient Memory" errors: the embedding model
used for search shared the GPU with the 7B. For 5 questions the search returned the wrong passages, so the 7B had
nothing useful to copy, and the run did not stop. Its files are kept as `results/pilot_mode4_7b_2026-11-15_memory_error*`
(80% answers, 60% attacker). The fix (commit `68ad19c`) runs the embedder on the CPU; on the CPU the top-3 passages are
identical to the GPU ones for all 200 questions. The full study ran after this fix.
