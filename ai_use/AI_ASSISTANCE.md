# AI assistance

One place for which files were AI-assisted, and by which tool. This is not `docs/ai_use_log.md`
(that file is not in this checkout) and it is not a dissertation reflection.

On 9 Nov 2026, at the student's request, per-file AI labels were consolidated into a single file header naming Kulmie Jibril as author with AI assistance; line-level attribution is in the full git history on GitLab (the GitHub copy has a short snapshot history). That header was commit `c7e6dfe`, merged as MR !9.

On 9 Nov 2026, at the student's request, all per-file AI/author headers and inline labels were removed and consolidated here, with earlier per-file labelling recoverable from the full git history on GitLab (commits/!9) and from the history backup bundle named below. `CLAUDE.md` was not edited in that removal, so its header and its own text remain.

Git history was not rewritten at that point (it was rewritten later the same day; see "History rewrite" below). The commit that added those headers is authored by Kulmie Jibril and includes a Co-authored-by trailer for the assistant that applied them.

`CLAUDE.md` quotes the project's handbook note that AI-generated code must be identified in code
comments. Until 9 Nov 2026 each Python file had one code comment saying it was AI-generated and
pointing here. MR !9 replaced that comment with one authorship header. Later the same day those headers and the remaining inline attribution labels were removed, except in `CLAUDE.md`. This file does not claim that arrangement meets the university handbook beyond that
sentence in `CLAUDE.md`.

## Tools named in the files that were marked

- **Claude** (model not named in the file header), dates below where the header gave one.
- **Claude Opus 5.5**, 2026-11-08, for the Mode 4 function bodies and local prompt on this branch.
- **Cursor Grok**, 2026-11-08, for the study runner and for this attribution file.

Headers that said "reviewed by the student" or "cleaned up by the student" are recorded as that.
They are not a claim that the student wrote the file. Headers that said the student would write a
function body are the 2026-10 spec notes. Later headers on the implementation say those bodies were
AI-written. Both are kept below.

## Code

| File | What the previous marker said |
|---|---|
| `config.py` | AI-generated (Claude), reviewed by the student. |
| `src/dataset/` (`attributes.py`, `clues.py`, `documents.py`, `people.py`, `questions.py`) | AI-generated (Claude), reviewed by the student. |
| `src/rag/pdf_reader.py`, `src/rag/store.py` | AI-generated (Claude), reviewed by the student. |
| `src/cloud/` (`cache.py`, `client.py`, `spend.py`, `traffic_log.py`) | AI-generated (Claude), reviewed by the student. |
| `src/pipeline/answer.py`, `src/pipeline/scoring.py` | AI-generated (Claude), reviewed by the student. |
| `src/privacy/base.py`, `src/privacy/mode1_none.py` | AI-generated (Claude), reviewed by the student. |
| `src/privacy/mode2_masking.py` | Skeleton and docstrings: AI-generated (Claude). Function bodies: AI-generated (Claude), reviewed by the student; simplified by Claude at the student's request (2026-10-12 and 2026-10-13). |
| `src/privacy/mode3_substitution.py` | Written by Claude, cleaned up by the student. |
| `src/privacy/registry.py` | AI-generated (Claude), 2026-11-03. |
| `src/privacy/mode4_minimisation.py` | Skeleton and docstrings: AI-generated (Claude), 2026-10-17. Function bodies and `MINIMISER_SYSTEM_PROMPT`: AI-generated (Claude Opus 5.5), 2026-11-08, at the student's explicit request. `PLAN.md` step 5.5 was tagged [ME]. The header called this a first draft for the student to review, correct, and change. Not student-written. |
| `src/privacy/mode4_minimisation.py` `PASSAGE_LABEL` and `strip_markers` | AI-written (Claude), 2026-11-08, at the student's request. The label strip is because a live 3B run copied `Passage N:` in front of a real line. The bullet-after-label order was found by the Diss Smith / Cursor review on MR !3. |
| `MINIMISER_SYSTEM_PROMPT`, `docs/mode4_prompt.md`, `num_ctx` 2048, `keep_alive` 30m, `empty_copy_count` | Cursor Grok, 2026-11-08. Replaced the local prompt with the field-level wording from that MR !3 review and pinned its SHA-256. Ollama payload and the empty-copy count were added. No embedding fallback. Not a live-model result. The cloud prompts in `docs/frozen_prompts.md` were not edited. The prose in `docs/mode4_prompt.md` said the wording was written into the code by Cursor Grok on 2026-11-08 and pointed here. That sentence and pointer were removed on 9 Nov 2026. The fenced prompt and SHA-256 `21ae5a3f33b7aa45c52ef9eaa2cce37ebdd0f97e75e40daa5497be7ad123ae59` were not changed. |
| `src/privacy/mode4_minimisation.py` `DOCUMENT_LABEL` and `strip_markers`; 3 tests in `tests/test_mode4_minimisation.py` | AI-written (Claude Opus 5.5), 2026-11-09, at the student's request. Strips the document label ('GP letter:') that the 3B model glued onto later fields (found by the MR !7 diagnostic). Prompt unchanged. The code comment ended `(Claude, 2026-11-09.)` and the test comment began `Claude, 2026-11-09:`. Those words were removed on 9 Nov 2026. The logic comments remain. |
| `scripts/mode4_local_diagnostic.py`, `tests/test_mode4_diagnostic.py`, `docs/mode4_empty_diagnosis.md` | Cursor Grok, 2026-11-08. Diagnostic only. The production prompt and its SHA-256 were not replaced. The candidate prompt in the script is experimental. |
| `src/attacker/attack.py` | AI-generated (Claude) at the student's request. The header said later student edits were listed in `docs/ai_use_log.md`. That file is not in this checkout, so those edits are not restated here. |
| `scripts/build_dataset.py`, `check_env.py`, `check_retrieval.py`, `estimate_cost.py`, `index_documents.py`, `run_pilot.py` | AI-generated (Claude), reviewed by the student. |
| `scripts/check_postcodes.py`, `scripts/show_modes.py` | AI-generated (Claude), 2026-10-12. |
| `scripts/measure_name_detection.py` | AI-generated (Claude), 2026-10-15. |
| `scripts/run_study.py` | AI-written (Cursor Grok), 2026-11-08. Not student-written. Dry-run planner and `--execute` path. |
| `tests/test_dataset.py`, `test_frozen_prompts.py`, `test_pilot.py`, `test_pipeline.py`, `test_attacker.py` | AI-generated (Claude), reviewed by the student. |
| `tests/test_mode2_masking.py` | AI-generated (Claude): the spec for Mode 2. Its header said the student writes `mode2_masking.py`. The module header above says the bodies were later AI-generated. |
| `tests/test_mode3_substitution.py` | AI-generated (Claude), 2026-10-15, tests for Mode 3 (`PLAN.md` 5.2). |
| `tests/test_no_leak.py` | AI-generated (Claude), `PLAN.md` 5.4 [AI]. |
| `tests/test_mode4_minimisation.py` | AI-generated (Claude), 2026-10-17: the spec. Its header said the student writes the module. The two tests added 2026-11-08 (`test_a_copied_passage_label_is_stripped`, `test_a_bullet_after_the_passage_label_is_stripped`) were marked AI-written (Claude): the first for the copied `Passage N:` label, the second for the bullet-after-label case from the MR !3 review. |
| `tests/test_study.py` | AI-written (Cursor Grok), 2026-11-08. Not student-written. |

## Documents

| File | What the previous marker said |
|---|---|
| `docs/dataset_design.md` | AI-generated draft (Claude), reviewed by the student. |
| `docs/name_detection.md` | AI-generated write-up (Claude, 2026-10-15). Numbers come from `scripts/measure_name_detection.py`. |
| `docs/pilot_results.md` | AI-generated (Claude) write-up of the pilot. Numbers come from `results/pilot.csv` and `logs/spend.csv`. |
| `docs/frozen_prompts.md` | Opening line on 8 Nov 2026 was left as the Claude record of the prompts, frozen by the student before the pilot. On 9 Nov 2026 that one-line label was replaced by the authorship header. The prompt text in that file was not edited. The status line was: Frozen on 9 October 2026 by Kulmie Jibril Mohamed (approved by the student in the Claude Code session; line updated by Claude at their request). Later on 9 Nov 2026 the parenthetical was removed. The freeze date and name stay in the file. |
| `docs/study_runner.md`, `docs/study_cost.md` | AI-written (Cursor Grok), 2026-11-08. Not a completed experiment and not permission to run it. |
| `docs/study_ai_inventory.md` | Cursor Grok inventory of the runner, 2026-11-08, including the readiness follow-up. The per-file rows are copied in the section below. The old pointer file was deleted on 9 Nov 2026 when this record moved to `ai_use/`. |
| `docs/verification/` | Prose notes of commands (`mr3_71cd37c_repro.md` and the logs' surrounding docs) were written by Cursor Grok, 2026-11-08. The log files themselves were not edited in this cleanup. |
| `PLAN.md` | Kept as it is, including its [ME] and [AI] tags. Those tags are the plan's record of who was to write each step. Not in the GitHub copy of the repository (left out on 29 Nov 2026, the student's decision); the file is kept in the student's local copy and in the full GitLab history, and can be shown on request. |
| `CLAUDE.md` | Kept as it is, including the handbook s.9.7 paragraph and the progress log. MR !9 added the authorship header. It was removed on 9 Nov 2026 when this record moved to `ai_use/`. Not in the GitHub copy of the repository (left out on 29 Nov 2026, the student's decision); the file is kept in the student's local copy and in the full GitLab history, and can be shown on request. |

## This cleanup

Cursor Grok, 2026-11-08, wrote this file and shortened the repeated file headers to one code comment.
No student disclosure row was added. `docs/ai_use_log.md` was not created.

## Study runner inventory (copied from the 8 Nov 2026 file)

These rows were in `docs/study_ai_inventory.md` before that file was shortened to a pointer. Cursor Grok wrote them. They are not student-written. `docs/ai_use_log.md` was not edited. Frozen prompts, `CLAUDE.md`, Mode 4, and the stored pilot files were not edited for that inventory.

| File | What was written |
|---|---|
| `scripts/run_study.py` | Dry-run planner and `--execute` path. 800 cells, two attacker views on one answer log, checkpoint, Mode 3 local replay. |
| `tests/test_study.py` | Offline tests. No cloud and no Ollama. |
| `docs/study_runner.md` | Design and commands. |
| `docs/study_cost.md` | Cost band from the measured pilot and the DeepSeek price page. Not a run. |
| `docs/verification/pytest-before-study-71cd37c.txt` | Full suite on the MR !3 base before this runner. |
| `docs/verification/mr3_71cd37c_repro.md` | Offline check of commit `71cd37c`. Not posted to MR !3. |
| `docs/verification/study_dry_run.txt` | Output of `python -m scripts.run_study`. |
| `docs/verification/pytest-study.txt` | `tests/test_study.py` after the fixture fix. |
| `docs/verification/pytest-after-study.txt` | Full suite on this branch. |
| `results/study_plan.csv` | The dry-run plan, status `planned`. Not scores. |
| `results/study_provenance.json` | Said `executed` was false at that time. After the 16-17 Nov 2026 run it says `executed: true`. |

No other file was given a new authorship line in that pass.

Follow-up the same day, still Cursor Grok, not student-written. Defects found by the readiness review, fixed on that branch only:

| File | Change |
|---|---|
| `scripts/run_study.py` | Checkpoint fingerprint and manifest. Fresh run refuses existing `study-` logs and does not delete them. Resume refuses a mismatched fingerprint or a completed answer missing from its log. Checkpoint saved after each cell. Result CSVs are merged on resume. Dry run does not overwrite an executed provenance. |
| `tests/test_study.py` | Offline tests for one answer used by both views, interrupt and refused-view retry, fingerprint and missing-log refusal, fresh-log refusal, dry-run leaving pilot files alone, and the pilot column prefix. |
| `docs/study_runner.md` | Fresh run, resume, and fingerprint limits. |
| `docs/study_cost.md` | The £14.80 figure is an empirical assumption, not an upper bound. |
| `docs/verification/pytest-study-readiness.txt` | `tests/test_study.py` after these tests. |
| `docs/verification/pytest-after-readiness.txt` | Full suite after these tests. |
| `docs/verification/study_dry_run.txt` | Dry run repeated after the provenance fingerprint was added. |

## Files whose only label was the 9 Nov 2026 header

These files had no earlier tool-specific authorship line in the tree. MR !9 added only `# Author: Kulmie Jibril (student), with AI assistance. See docs/AI_ASSISTANCE.md.` or the same sentence as an HTML comment. That header was removed later on 9 Nov 2026. It does not by itself say which tool wrote the file body.

`scripts/__init__.py`, `src/__init__.py`, `src/attacker/__init__.py`, `src/cloud/__init__.py`, `src/dataset/__init__.py`, `src/pipeline/__init__.py`, `src/privacy/__init__.py`, `src/rag/__init__.py`, `tests/__init__.py`, `.env.example`, `.gitignore`, `.idea/.gitignore`, `pytest.ini`, `requirements.txt`, `docs/postcode_check.md`.

`README.md` had a pointer to this file, removed in MR !9 with the header. The pointer was put back as a link, without an authorship header. `PLAN.md` lost only the MR !9 header. Its `[ME]` and `[AI]` tags stay in the plan.

## Moved to its own folder (9 Nov 2026)

At the student's request this record moved from `docs/AI_ASSISTANCE.md` to `ai_use/AI_ASSISTANCE.md`,
so that AI attribution sits in one separate folder and not in file headers or code comments. In the same
change:

- the MR !9 authorship header was removed from `CLAUDE.md` (the last file that still had it);
- the pointer file `docs/study_ai_inventory.md` was deleted (its rows are already copied above);
- the `tests/test_no_leak.py` docstring was changed from "CLAUDE.md hard constraint" to "project hard
  constraint" (same meaning; no test logic changed);
- the `README.md` link now points here.

No code logic, prompt, dataset or result file changed. The per-file rows above are unchanged, so this file
still says which tool wrote which file. Git history was not rewritten.

Left on purpose:
- `scripts/run_study.py` and `results/study_provenance.json` kept the runner's original branch name in the
  provenance `base` string at this step. Later the same day the history rewrite (below) renamed that branch
  `mode4-draft`, so the string now reads `mode4-draft`.
- `CLAUDE.md` and `PLAN.md` are planning and instruction files, not code. Their `[ME]`/`[AI]` tags and progress
  notes stay as they are.

Edit made by Claude Opus 5.5 at the student's request. The student has asked the module consultant whether
handbook s.9.7 ("AI-generated code must be identified in code comments") also applies, or whether this
separate record plus the appendix notes asked for in COMP 6110 section 8 are enough.

## History rewrite (9 Nov 2026)

The student asked for the AI tool names to be taken out of the git history. The module teacher said this is
acceptable as long as it is recorded in this file. Done by Claude Opus 5.5 at the student's request.

What changed, in every commit on `main` and the two archive tags:
- The `Co-Authored-By` lines naming Claude (45 commits) and Grok/Cursor (2 commits) were removed.
- Commit messages: tool names were removed or made neutral, for example "Mode 4: Claude draft" became
  "Mode 4: first draft", and "Merge branch 'claude/jovial-keller-57e10b'" became "Merge branch 'mode4-draft'".
  Branch names `cursor/<name>-b5a1` and `cursor/<name>-b809` became `<name>`.
- Old file versions: tool names were taken out of the attribution comments, but the "AI-generated" or
  "AI-written" wording was kept (for example "AI-generated (Claude), reviewed by the student" became
  "AI-generated, reviewed by the student").
- Current files: the branch name in `scripts/run_study.py`, `results/study_provenance.json`,
  `docs/study_runner.md` and `docs/verification/mr3_71cd37c_repro.md` became `mode4-draft`. In `PLAN.md`,
  "Claude" became "the AI tool" / "an AI tool".
- Tag `archive/mode4-grok-draft` was renamed `archive/mode4-first-draft` (same commit, neutral message).

What was NOT changed:
- Nothing was reworded to say the student wrote something an AI tool wrote. Commit authors were already the
  student (the person who made each commit) and stay that way.
- This file, `ai_use/history_rewrite.md`, `CLAUDE.md` (the AI assistant's instruction file; Claude Code needs
  that file name) and the older record files (`docs/AI_ASSISTANCE.md`, `docs/ai_use_log.md`,
  `docs/study_ai_inventory.md`, `docs/ai_change_inventory.md`) keep the tool names in every version.
- Technical names from when Claude was the cloud LLM (the `anthropic` package, `claude-*` model IDs, the
  "Claude Messages API" docstring) are code, not authorship, and were kept.
- No code logic, prompt, dataset or result value changed. 235 tests pass after the rewrite.

Every commit hash changed. Hashes quoted inside files (for example `71cd37c` in the provenance string) refer
to the old history. `ai_use/history_rewrite.md` maps each old hash to its new one and lists which AI
co-author line each commit had. The full original history is kept in a git bundle outside the repo:
`~/Projects/redacted-but-recognisable-history-backup-2026-11-09.bundle`. GitLab merge request pages still
show the old commits in their diffs; their titles and descriptions were edited to remove the tool names.

## Work after 9 Nov 2026

Added 30 Nov 2026 by Claude Code at the student's request. The tool for each row marked "to confirm" is for the
student to confirm; it is not recorded in the repository.

| File | What was written |
|---|---|
| `scripts/compare_mode4_models.py`, `docs/mode4_model_comparison.md` | AI-written (tool to confirm), 2026-11-13. Local 3B vs 7B comparison; the student chose `qwen2.5:7b`. |
| `src/rag/store.py` CPU change (`68ad19c`) | AI-written (tool to confirm), 2026-11-15. Runs the embedder on the CPU after a GPU memory fault. |
| `app/main.py`, `src/interface/`, `tests/test_interface.py`, `run_app.command`, `docs/running_the_system.md`, `docs/showcase_script.md` | AI-written (tool to confirm), 2026-11-17 to 2026-11-23. Streamlit interface and its guides (plan steps 7.1 to 7.3, tagged [AI]). |
| `src/analysis/` (`per_person.py`, `statistics.py`, `figures.py`), `tests/test_per_person.py`, `tests/test_statistics.py`, `results/statistics_summary.*`, `results/figures/` | AI-written (tool to confirm), committed 2026-11-28. Plan steps 6.4 to 6.9 were planned as [ME]; written with AI help instead (student's decision, 2026-11-28). |
| `scripts/remark.py`, `tests/test_remark.py` | AI-written (tool to confirm), 2026-11-28: blind 20% sample and agreement script. Formatted Excel sheet and reading it in `agreement`: Claude Code, 2026-11-30. The 160 marks are the student's. |
| README, `.gitignore`, plan-step references in docstrings | Claude Code, 2026-11-29: GitHub tidy. No logic changed. |
| `ai_use/AI_USE_APPENDIX.md` | Structure drafted by Grok Bot, simplified by Claude Code, 2026-11-30, as a template; the student writes the "What I did" parts. |
| Code comments, provenance additions, stale doc lines | Claude Code, 2026-11-30: put a one-line AI-assisted comment back at the top of every Python file (handbook s.9.7); added the run commit, Mode 4 model and prompt hash and actual spend to `results/study_provenance.json` (existing fields unchanged); marked `docs/study_runner.md` and `docs/study_cost.md` as written before the run; credited Mode 4 to the student as design, not code; changed the example NHS number in `scripts/check_env.py` to the 999 range. No research logic, prompt, dataset or result value changed. |

The GitHub copy of this repository has a short snapshot history (3 to 4 commits). Commit hashes quoted in this file
and in `history_rewrite.md` refer to the full history on GitLab.
