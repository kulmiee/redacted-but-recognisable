# Full-study runner

Written before the run. The full study was executed on 16-17 November 2026 (code at commit `68ad19c` in the local and GitLab history): 800/800 answers and 1,600/1,600 attacker records. Results are in `results/study_*.csv` and `results/study_provenance.json`.

This branch starts at MR !3 `71cd37c5ae527a19bf268f9bd15f2e9235c40492`
(`mode4-draft`). That is the Mode 4 draft the runner uses.
MR !1 was not merged. The runner does not change Mode 4.

## What one run is

| Piece | Count | What it is |
|---|---|---|
| Answer cell | 800 | 20 people × 10 questions × 4 modes. One cloud answer each. |
| Cumulative attacker record | 800 | Guesses after seeing this person, this mode, questions 1..n. |
| Single-question attacker record | 800 | Guesses after seeing only this question's answer call. |
| Cloud calls if nothing is cached | 2400 | 800 answers + 800 cumulative + 800 single. |

One answer is shared by both views. The exposure is the text of that answer call.
The two views are two readings of the same log. A second answer call would not be a new exposure,
and it could append a second log line. `select_traffic` would keep only the latest.

The cumulative view reads `study-{person}-{mode name}` only. It does not read another person,
another mode, or the attacker's own log (`{session}-attacker`). The single view keeps only
`question_number` inside that same session. Those rules are the existing `select_traffic`.

Order is P01–P20, then mode1, mode2, mode3, mode4, then question 1–10.
Mode 3's swap table depends on the order values are first seen. A resume replays `prepare()`
for Mode 3 questions that already succeeded. That replay does not call the cloud. It does use
the local search index, so it is not part of the dry run.

## Files

Dry run writes `results/study_plan.csv` and `results/study_provenance.json`.
`--execute` writes `results/study_answers.csv`, `results/study_attacker_cumulative.csv`,
`results/study_attacker_single.csv`, and `results/study_checkpoint.csv`.
None of those names are the stored pilot files.

Attacker files start with the pilot columns (`person_id`, `mode`, `question_number`,
`answer_correct`, `attacker_refused`, the five guesses and scores, `attacker_accuracy`)
and then add `session_id`, `mode_key`, `view`, `record_kind`, `status`, token and cost fields.

`status` is `ok`, `failed`, `refused`, or `skipped`. A refused attacker is the same
`RuntimeError` the pilot records (unusable reply: paid, not cached). A failed answer skips
both views and stops that session: the later questions wait for the retry, so no cumulative view
is computed with a question missing. After each cell its rows are upserted into the result CSVs
and then the checkpoint is written, so an interrupted run keeps the rows of every finished cell.
The next `--execute` retries a failed answer or a view that is not `ok`, and does not repeat a
cell whose answer and both views are `ok`.

## Fresh run and resume

A fresh run has no `results/study_checkpoint.csv`. It refuses to start when any `study-*.jsonl`
file is already in `logs/traffic/`, and it does not delete those files. `pilot-` logs use another
prefix and are not read.

A resume requires the checkpoint and `study_checkpoint.manifest.json` together. The manifest
fingerprint covers the provider, model names, efforts, retrieval settings, the answer system prompt,
the attacker system prompt, the Mode 4 system prompt, and the bytes of the question, ground-truth,
and option files. A different fingerprint is refused. A completed answer whose line is missing from
that study log is refused. The fingerprint does not cover the Chroma index bytes or installed
package versions.

The dry run writes only `results/study_plan.csv` and, when the provenance is not already marked
executed, `results/study_provenance.json`. It does not write the pilot files or the study result CSVs.

## Commands

```bash
.venv/bin/python -m scripts.run_study
.venv/bin/python -m scripts.run_study --execute
```

The first command is the default. It does not load the vector store, Presidio, Ollama, or the cloud.
`--execute` is the only opt-in. It was not used when this file was written; it was used for the full run on 16-17 November 2026. Mode 4 under `--execute` calls Ollama,
and a `deepseek` provider spends money. Cache hits cost £0. There is no automatic retry inside one run.
