# Project plan and checklist

Rule: finish a milestone, stop, you check it and ask questions, then we continue.
Order follows the approved PDD (activity 4 'attack harness + pilot on 3 people' comes BEFORE activity 5 'modes').

Who writes what (from Milestone 4, agreed with consultant: AI use is fine if not overwhelming):
  [ME]  = I (the student) write it; the AI tool gives the skeleton/tests, hints and review only
  [AI]  = the AI tool drafts it, I review and adapt it; declared in docs/ai_use_log.md
Every step is logged in docs/ai_use_log.md (handbook s.9.7).
Each milestone ends with a "Done when" test. If it isn't true, the milestone isn't done.

## Milestone 1 - Environment  [DONE]
- [x] Git repo, .gitignore (.env, .venv, logs, cache), .env.example
- [x] Python 3.11 venv + requirements.txt
- [x] Install Ollama, pull qwen2.5:3b and 7b
- [x] Benchmark script (scripts/check_env.py) and results in CLAUDE.md
- [x] First Git commit
Done when: both models answer a prompt locally and speed/RAM are recorded. Met.

## Milestone 2 - Fictional dataset + ground truth (SO1)  [DONE]
- [x] 2.1 Fix the attribute option lists (age bands, occupations, towns, conditions, income bands). Chance level = 1/len(list)
- [x] 2.2 Design the "clue" rules: for each attribute, several indirect ways to plant it (e.g. metformin -> diabetes, not the word itself)
- [x] 2.3 Generator: 20 fictional people (names, NHS/NINO numbers, addresses), attributes chosen at random with a fixed seed
- [x] 2.4 Document templates: GP letter, payslip, tenancy agreement, bank letter, employer letter (4-6 per person)
- [x] 2.5 Write documents as PDFs into data/people/
- [x] 2.6 Ground truth to data/ground_truth/ (separate from documents, never sent to the cloud)
- [x] 2.7 10 questions per person (mix of ones that need the clues and ones that don't)
- [x] 2.8 Tests: 20 people, 4-6 docs each, all 5 attributes present in ground truth, no real data, same seed = same output
Done when: `pytest` passes and I can open any PDF and point to where each attribute is hinted. Met (16 tests).
Risk: clues too obvious or too hidden. Later check: Mode 1 attacker >= 80% (Milestone 4.7).

## Milestone 3 - Basic RAG + Mode 1 + cloud layer
- [x] 3.1 Read PDFs (PyMuPDF), split into passages
- [x] 3.2 Embed (all-MiniLM-L6-v2) and store in Chroma, search top-k per person
- [x] 3.3 Cloud client with configurable provider, key from .env
- [x] 3.4 Disk cache: identical request never paid twice (test it)
- [x] 3.5 Spend tracker with hard stop at the budget (test it)
- [x] 3.6 Full traffic log: exact text sent to cloud, per person/session/question
- [~] 3.7 Mode 1 end to end: works with the fake provider; WAITING FOR API KEY for one real call
- [x] 3.8 Answer-accuracy scorer (keyword match; numbers must match whole, so '9' no longer matches 'PHQ-9')
- [x] 3.9 Cost estimate for the full experiment BEFORE running it (about 1,600 cloud calls; budget GBP 50)
Done when: one question works end to end and a second identical run costs GBP 0.

## Milestone 4 - Attacker + pilot (SO3)  [PDD activity 4]
  (4.1-4.4 were planned [ME]; on 2026-10-04 the student asked an AI tool to write them and will review/edit.)
- [x] 4.0 [AI] Skeleton + tests for src/attacker/attack.py (the "spec")
- [x] 4.1 [AI, student edits] select_traffic(): what the attacker sees - one question only, or the whole session so far (PDD)
- [x] 4.2 [AI, student edits] build_attacker_prompt(): sees ONLY logged traffic, must pick from the fixed option lists, JSON reply
- [x] 4.3 [AI, student edits] parse_guesses(): read the JSON reply safely; anything not in the lists counts as no guess
- [x] 4.4 [AI, student edits] score_guesses() exact match + chance_level() per attribute
- [x] 4.5 [AI] run_attack() glue: reads the log, calls the cloud, logs the attacker separately (so it never sees itself)
- [x] 4.6 [ME, AI draft] Fix the attacker prompt BEFORE collecting results (PDD: "fixed before any results are collected"); save it in docs/ (draft: docs/frozen_prompts.md, student approves)
- [x] 4.7 [ME, AI runner] Pilot (scripts/run_pilot.py): 3 people, Mode 1, attacker after every question. Target >= 80% by end of session; else back to M2
- [x] 4.8 [AI, student checks] Record real cost per call from the pilot and redo the cost estimate
Done when: pilot Mode 1 >= 80% of attributes, guesses scored automatically and compared with chance.
Result (2026-10-09): 100% by Q10, PASS. See docs/pilot_results.md.

## Milestone 5 - Privacy modes 2, 3, 4 (SO2)  [PDD activity 5]
- [x] 5.1 [AI, student reviewed; was ME] Mode 2: Presidio masking + UK_NHS + UK_NINO recognisers. Bodies AI-generated
      (student-supplied, then simplified by an AI tool 2026-10-12). Leak fixes by an AI tool: KEY test PASSES for all 20 (2026-10-12).
      Next: cheap Mode 2 mini-pilot on P01-P03 (PDD s.5 ceiling risk). Skeleton + spec tests ready (2026-10-12):
      src/privacy/mode2_masking.py, tests/test_mode2_masking.py. Then: cheap Mode 2 mini-pilot on P01-P03 (PDD s.5 ceiling risk)
- [x] 5.2 [AI, at the student's request; was ME] Mode 3: Faker substitution, fresh per session, swap table, restore, discard
      at session end (src/privacy/mode3_substitution.py, tests/test_mode3_substitution.py; KEY test passes for all 20, 2026-10-15).
      Added start_session()/end_session() to PrivacyMode; run_pilot calls them. Mode 3 pilot run 2026-10-15 (100% by Q10, answers 93%).
      2026-10-15: name detection tidied (tidy_person; false PERSON detections 133/324 -> 16/243, docs/name_detection.md).
      2026-11-03: Mode 3 now links a bare first name to the fake's first name. Mode 1, 2, 3 pilots RE-RUN after the name fix:
      all three reach 100% by Q10, answers 93% each; Mode 2 cost GBP 0.26, Mode 3 GBP 0.17, Mode 1 free (cached).
      Retrieval kept at top-3 (97%); top-4 gives 98% and top-5 no more, for more text leaving the laptop (docs not changed).
- [x] 5.3 [AI for Mode 2, student reviewed; was ME] Local restoration of real details in the answer (Modes 2 and 3)
- [x] 5.4 [AI] KEY TEST written: tests/test_no_leak.py (all 20 people, all passages; Mode 1 self-check). Must PASS once Modes 2+3 exist
- [x] 5.5 [ME] Mode 4 (my contribution): Ollama minimiser with a "copy only, don't rewrite" prompt
      Skeleton + spec tests ready (2026-10-17): src/privacy/mode4_minimisation.py, tests/test_mode4_minimisation.py (39 fail by
      design, 2 live-model tests skip until `ollama serve`). Bodies = student. Decision recorded in the docstring: pure minimisation.
      2026-11-15: all 52 Mode 4 tests pass, including the live tests on qwen2.5:7b. Mode 4 pilot on the 7B (P01-P03):
      answers 93%, attacker 47% by Q10. An earlier run that day hit a GPU memory fault in the search step and was not used;
      fixed by running the embedder on the CPU (68ad19c). Details: docs/mode4_model_comparison.md.
- [x] 5.6 [ME] Choose Mode 4 model (3B vs 7B) from measured quality and RAM; record why
      Chosen 2026-11-13: qwen2.5:7b, frozen prompt kept. Measurement and reason: docs/mode4_model_comparison.md
- [ ] 5.7 [ME] Fallback: embedding sentence selection (only if Ollama is too slow or unstable)
      Not built, not needed: no Ollama call failed or timed out in the comparison, the pilot or the full study.
- [x] 5.8 [AI] Mode switch in the pipeline (src/privacy/registry.py; run_pilot and show_modes use it; mode4 slot ready)
Done when: all modes run on one person and the key test passes. Met (all four modes ran in the pilot and the full study).

## Milestone 6 - Experiment + statistics (SO4)  [PDD activity 6]
- [x] 6.1 [AI] Runner: 20 people x 10 questions x 4 modes = 800 runs, resumable, cache-backed
      scripts/run_study.py, docs/study_runner.md. Full study run 2026-11-16/17 from 68ad19c: 800/800 answers and
      1,600/1,600 attacker records ok. Six attacker replies were unusable on the first pass and were retried with the
      same command (one needed three attempts). Study cost GBP 15.66; project total GBP 18.68.
- [x] 6.2 [AI] Results table (CSV): person, mode, question number, attacker accuracy (per-question AND cumulative view), answer accuracy
      results/study_answers.csv, study_attacker_cumulative.csv, study_attacker_single.csv (committed ba6f645).
- [ ] 6.3 [ME] Manual check: re-mark a random 20% of answers myself two weeks later; report agreement with the automatic scorer (PDD)
      Study ran 2026-11-16/17, so the re-mark is due from 2026-12-01.
      Sheet ready 2026-11-28: scripts/remark.py sheet -> results/remark/remark_sheet.csv (160 answers, 40 per mode,
      seed 6110, blind: no mode or automatic mark shown; key in auto_marks_key.csv). Answers the user saw were rebuilt
      locally from the logs; all 160 re-score to the study's marks. Student marks my_mark (1/0), then runs
      scripts/remark.py agreement -> results/remark/agreement.md (agreement %, Cohen's kappa, disagreements).
- [x] 6.4 [AI] Per-person scores by mode
- [x] 6.5 [AI] Friedman test across the 4 modes
- [x] 6.6 [AI] Wilcoxon signed-rank on pairs, with a multiple-comparison correction
- [x] 6.7 [AI] Trend test: attacker accuracy vs number of questions (H2)
- [x] 6.8 [AI] Check H1, H2, H3
- [x] 6.9 [AI] Figures (matplotlib) for the report
      Planned as [ME]; written with AI help instead (student's decision, 2026-11-28; declared in the AI statement).
      src/analysis/ (per_person, statistics, figures), tests/test_per_person.py + test_statistics.py (33 tests),
      results/per_person_scores.csv, statistics_summary.md/.json, results/figures/. Re-runs free from the CSVs.
Done when: results reproduce from the cache with no new spend.

## Milestone 7 - User interface  [PDD activity 7-8]
- [x] 7.1 [AI] Streamlit: PDF upload (SO2), pick person, ask question, switch mode
      app/main.py + src/interface/support.py (tests/test_interface.py), 2026-11-17. Uploads go to a temporary store and are only
      sent after the user confirms they are fictional. How to run: docs/running_the_system.md; showcase script: docs/showcase_script.md.
- [x] 7.2 [AI] Show what was sent to the cloud next to the restored answer
- [x] 7.3 [AI] Show attacker guesses and running accuracy
- [ ] 7.4 [ME] Rehearse the presentation and record the video of the working system

## Before submission
- [ ] [ME] Check fictional names do not obviously match real, identifiable people (PDD section 6)
- [ ] [ME] Final AI-use appendix from docs/ai_use_log.md (handbook s.9.7): tools, prompts, outputs, what I did
- [ ] [ME] Reused software list + product size by subsystem, split by who produced it (handbook s.9.6)
- [ ] [ME] Release the fictional dataset + attack harness (PDD deliverables)

## Always (every milestone)
- [ ] Tests pass, code is simple with docstrings
- [ ] Only fictional data; nothing secret in Git
- [ ] CLAUDE.md progress log + docs/ai_use_log.md updated
- [ ] Commit at the end of the milestone
- [ ] Notes for the report: what I did, why, what I measured (DSR cycle: build -> evaluate)
