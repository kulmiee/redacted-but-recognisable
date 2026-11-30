# AI assistance

Which parts of the repository were written with AI tools. The dissertation's AI-use appendix
(`AI_USE_APPENDIX.md`) and the prompt log say how each tool was used and what I did with the output.
Every Python file also has a one-line comment pointing here.

Tools: **Claude** (Claude Code), **Cursor Grok** (Cursor Agent with Grok), and another tool for the first Mode 2 bodies.

## Code

| Files | Tool | What AI wrote |
|---|---|---|
| `config.py`, `src/dataset/`, `src/rag/`, `src/cloud/`, `src/pipeline/`, `src/privacy/base.py`, `mode1_none.py`, `registry.py` | Claude | The code, from my specification |
| `scripts/` (dataset, index, retrieval, cost, pilot, postcode, name-detection and preview scripts) | Claude | The scripts |
| `src/attacker/attack.py` | Claude | Skeleton, function bodies and attacker prompt |
| `src/privacy/mode2_masking.py` | Another tool, then Claude | First function bodies; Claude simplified them and fixed name and number leaks |
| `src/privacy/mode3_substitution.py` | Claude | The module |
| `src/privacy/mode4_minimisation.py` | Claude, then Cursor Grok | Claude: skeleton, bodies, label-stripping fixes. Cursor Grok: the frozen local prompt. The Mode 4 design is mine |
| `scripts/mode4_local_diagnostic.py` | Cursor Grok | Diagnostic script |
| `scripts/run_study.py` | Cursor Grok | The study runner |
| `scripts/compare_mode4_models.py` | To confirm | 3B vs 7B comparison |
| `src/analysis/` | To confirm | Per-person scores, statistical tests, figures |
| `scripts/remark.py` | To confirm, then Claude | Re-mark sample and agreement script; Claude added the Excel sheet. The marks are mine |
| `app/main.py`, `src/interface/`, `run_app.command` | To confirm | The user interface |
| `tests/` | Same tool as the code each file tests | The tests |

## Documents

| Files | Tool | What AI wrote |
|---|---|---|
| `docs/` design notes, pilot and name-detection write-ups, frozen-prompt record | Claude | The write-ups |
| `docs/study_runner.md`, `docs/study_cost.md`, `docs/mode4_prompt.md`, `docs/mode4_empty_diagnosis.md`, `docs/verification/` | Cursor Grok | The write-ups and verification notes |
| `docs/mode4_model_comparison.md`, `docs/running_the_system.md`, `docs/showcase_script.md` | To confirm | The write-ups |
| `README.md` | Claude | Most of the text |
| This file and `AI_USE_APPENDIX.md` | Cursor Grok, Claude, Grok Bot | Structure and wording; I fill in what I did |

## Git history

At my request, AI tool names and co-author lines were taken out of the commit history; my module teacher agreed
on condition that it is recorded. `history_rewrite.md` maps old commit hashes to new ones. The full history is on
GitLab; the GitHub copy has a short snapshot history, so hashes quoted in the repository resolve only on GitLab.
An earlier, more detailed version of this file is in that history.
