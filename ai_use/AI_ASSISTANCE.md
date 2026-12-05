# AI assistance

Which parts of the repository were written with AI tools. The dissertation's AI-use appendix
(`AI_USE_APPENDIX.md`) and the prompt log say how each tool was used and what I did with the output.
Every Python file also has a one-line comment pointing here.

Tools: **Claude** (Claude Code), **Cursor Grok** (Cursor Agent with Grok), and another tool for the first Mode 2 bodies.

## Code

### `config.py`, `src/dataset/`, `src/rag/`, `src/cloud/`, `src/pipeline/`, `src/privacy/base.py`, `mode1_none.py`, `registry.py`
- **Tool:** Claude
- **What AI wrote:** The code, from my specification

### `scripts/` (dataset, index, retrieval, cost, pilot, postcode, name-detection and preview scripts)
- **Tool:** Claude
- **What AI wrote:** The scripts

### `src/attacker/attack.py`
- **Tool:** Claude
- **What AI wrote:** Skeleton, function bodies and attacker prompt

### `src/privacy/mode2_masking.py`
- **Tool:** Another tool, then Claude
- **What AI wrote:** First function bodies; Claude simplified them and fixed name and number leaks

### `src/privacy/mode3_substitution.py`
- **Tool:** Claude
- **What AI wrote:** The module

### `src/privacy/mode4_minimisation.py`
- **Tool:** Claude, then Cursor Grok
- **What AI wrote:** Claude: skeleton, bodies, label-stripping fixes. Cursor Grok: the frozen local prompt. The Mode 4 design is mine

### `scripts/mode4_local_diagnostic.py`
- **Tool:** Cursor Grok
- **What AI wrote:** Diagnostic script

### `scripts/run_study.py`
- **Tool:** Cursor Grok
- **What AI wrote:** The study runner

### `scripts/compare_mode4_models.py`
- **Tool:** To confirm
- **What AI wrote:** 3B vs 7B comparison

### `src/analysis/`
- **Tool:** To confirm
- **What AI wrote:** Per-person scores, statistical tests, figures

### `scripts/remark.py`
- **Tool:** To confirm, then Claude
- **What AI wrote:** Re-mark sample and agreement script; Claude added the Excel sheet. The marks are mine

### `scripts/model_judge.py`, `tests/test_model_judge.py`
- **Tool:** Claude
- **What AI wrote:** The model-judge script (local qwen2.5:7b marks the 160 re-marked answers; agreement and kappa against my marks and the keyword scorer), its tests and the judge prompt, frozen in `docs/frozen_prompts.md`. The idea came from my professor's feedback; the marks it is checked against are mine
- **Added 5 December 2026:** the `all` and `all-report` commands, which rebuild all 800 study answers and have the same judge, with the same frozen prompt, mark every one. Results are in `results/model_judge_all/`. This follows the paper my professor sent (Yousefi, Komninos and Asad, 2026): check an LLM judge against human marks, then use it on every answer

### `app/main.py`, `src/interface/`, `run_app.command`
- **Tool:** To confirm
- **What AI wrote:** The user interface

### `tests/`
- **Tool:** Same tool as the code each file tests
- **What AI wrote:** The tests

## Documents

### `docs/` design notes, pilot and name-detection write-ups, frozen-prompt record
- **Tool:** Claude
- **What AI wrote:** The write-ups

### `docs/study_runner.md`, `docs/study_cost.md`, `docs/mode4_prompt.md`, `docs/mode4_empty_diagnosis.md`, `docs/verification/`
- **Tool:** Cursor Grok
- **What AI wrote:** The write-ups and verification notes

### `docs/mode4_model_comparison.md`, `docs/running_the_system.md`, `docs/showcase_script.md`
- **Tool:** To confirm
- **What AI wrote:** The write-ups

### `README.md`
- **Tool:** Claude
- **What AI wrote:** Most of the text

### This file and `AI_USE_APPENDIX.md`
- **Tool:** Cursor Grok, Claude, Grok Bot
- **What AI wrote:** Structure and wording; I fill in what I did

## Git history

At my request, AI tool names and co-author lines were taken out of the commit history; my module teacher agreed
on condition that it is recorded. The table that maps old commit hashes to new ones (`ai_use/history_rewrite.md`)
is no longer in the current files, but it is still in the repository history on GitLab and GitHub. The full history is on
GitLab; the GitHub copy has a short snapshot history, so hashes quoted in the repository resolve only on GitLab.
An earlier, more detailed version of this file is in that history.
