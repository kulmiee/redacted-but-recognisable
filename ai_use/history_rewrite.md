# History rewrite of 9 Nov 2026: what was removed

Companion to `ai_use/AI_ASSISTANCE.md`. On 9 Nov 2026, with the module teacher's agreement that this is
fine as long as it is recorded here, the git history was rewritten to take the AI tool names out of commit
messages, branch names in files, and old file headers. Nothing was added in their place: no commit or file
was changed to say the student wrote something an AI tool wrote. This table keeps what was removed.

- Old hash: the commit before the rewrite (kept in the backup bundle
  `~/Projects/redacted-but-recognisable-history-backup-2026-11-09.bundle`, outside the repo).
- New hash: the same commit after the rewrite (if it is on `main` or an archive tag).
- AI co-author removed: the `Co-Authored-By` line(s) that commit had.

| Date | Old hash | New hash | AI co-author removed | Subject before the rewrite |
|---|---|---|---|---|
| 2026-09-30 | `73684f59dc` | `ecad80ec95` | Claude Opus 5.5 | Milestones 1-2: environment, fictional dataset generator and tests |
| 2026-10-01 | `6cbcfe3bbf` | `3c63ecc36c` | Claude Opus 5.5 | Milestone 3: local RAG, cloud layer (log, cache, budget), Mode 1, reproducible PDFs |
| 2026-10-01 | `3d5e99e8aa` | `77735e3127` | Claude Opus 5.5 | Plan follows PDD order; AI-use log and authorship headers; attacker skeleton and spec test |
| 2026-10-01 | `2b2c48014f` | `e0e6c1a2a2` | Claude Opus 5.5 | Add code walkthrough study guide |
| 2026-10-04 | `45a1dc13c4` | `e1c9384960` | Claude Opus 5.5 | Apply prompt audit: PDD build order, safer output cap and caching, structured outputs for  |
| 2026-10-04 | `4e119fbfbc` | `9306c674fe` | Claude Opus 5.5 | Fix test count in walkthrough |
| 2026-10-04 | `d696f65545` | `c601a29749` | Claude Opus 5.5 | Correct passing-test count in handoff notes |
| 2026-10-04 | `e45f3b80aa` | `edb0a0e73e` | Claude Opus 5.5 | Attacker functions 4.1-4.4 (AI-generated at student's request, logged); PyCharm run config |
| 2026-10-04 | `e5c4a69876` | `33443d776d` | Claude Opus 5.5 | Tidy code: one-line AI headers, fix misplaced docstring in traffic_log, stale refs; log se |
| 2026-10-04 | `67db4e63c9` | `8907868142` | Claude Opus 5.5 | Describe each package, mark data as resources in PyCharm, update README status and layout |
| 2026-10-08 | `073d09fe76` | `79226a554a` | Claude Opus 5.5 | Pre-pilot fixes from validity review; pilot runner; frozen-prompt record and hash test |
| 2026-10-08 | `f754bcc853` | `4699070d98` | Claude Opus 5.5 | Use DeepSeek (deepseek-v4-pro) as the cloud LLM; attacker prompt describes JSON format; do |
| 2026-10-09 | `5a77033339` | `6fda361936` | Claude Opus 5.5 | Budget cap can be lowered from .env to match the real account balance |
| 2026-10-09 | `60f9748355` | `b4ba4cb84b` | Claude Opus 5.5 | Freeze answer and attacker prompts before the pilot (approved by the student) |
| 2026-10-09 | `25b24bb08c` | `3d5d53674b` | Claude Opus 5.5 | Milestone 4: pilot passed (Mode 1 attacker 100% by Q10, £0.28); results, revised cost esti |
| 2026-10-09 | `b5cabc449b` | `b54c2bc9a3` | Claude Opus 5.5 | Handoff notes: Milestone 4 done, decisions from PDD review, next steps for Milestone 5 |
| 2026-10-12 | `d27a52cabb` | `411cc722ca` | Claude Opus 5.5 | PyCharm run buttons in numbered folders, folder colours, how-to-run guide; restore .env.ex |
| 2026-10-12 | `9b30bc8b3f` | `02b170a413` | Claude Opus 5.5 | Move project out of iCloud-synced Desktop to ~/Projects; drop iCloud conflict copy; restor |
| 2026-10-12 | `fd8265bf89` | `4c2e9d12f3` | Claude Opus 5.5 | Milestone 5 set-up: Presidio + spaCy model, key no-leak test, Mode 2 skeleton and spec tes |
| 2026-10-12 | `b4fc2f885e` | `4ac93467d1` | Claude Sonnet 5.5 | Merge code tidy-up from second Claude session (done in the Desktop copy) |
| 2026-10-12 | `5d072ed55e` | `dc5ee8181f` | Claude Sonnet 5.5 | Log the merge of the two Claude sessions; PyCharm project interpreter now the ~/Projects v |
| 2026-10-12 | `a465c79675` | `2375068b45` | Claude Sonnet 5.5 | Make dataset identifiers non-real: NHS 999 range, Ofcom fiction phones, postcodes looked u |
| 2026-10-12 | `17ca8d20cb` | `1c6e6e7872` | Claude Sonnet 5.5 | Log the dissertation Word skeleton |
| 2026-10-12 | `1f30c3dffd` | `37b4d57baa` | Claude Sonnet 5.5 | Re-run pilot on the corrected dataset: still PASS (100% by Q10, answers 93%, £0.21) |
| 2026-10-12 | `54cd6c48e5` | `bd42f9d739` | Claude Opus 5.5 | Mode 2 masking: AI-generated function bodies (student-supplied), key no-leak test still fa |
| 2026-10-12 | `c9c672ad27` | `3f9750f620` | Claude Opus 5.5 | Simplify Mode 2 masking (226 -> 149 lines, same behaviour); log it and retag 5.1/5.3 as AI |
| 2026-10-12 | `06cb2ac9e2` | `4e666b8680` | Claude Opus 5.5 | Mode 2: mask 8-digit customer and account numbers via label-anchored patterns |
| 2026-10-12 | `923b912496` | `8cad8a5dab` | Claude Opus 5.5 | Mode 2: names masked consistently; KEY no-leak test passes for all 20 people |
| 2026-10-12 | `cbbffbb89a` | `ba888f8840` | Claude Opus 5.5 | Add free demo: show what each privacy mode sends for one question |
| 2026-10-13 | `602d11d82f` | `2043a87249` | Claude Sonnet 5.5 | Mode 2: simplify masking (226 -> 186 lines), test that questions carry no planted values |
| 2026-10-15 | `d7ac44e3f8` | `4046bb6f7b` | Claude Sonnet 5.5 | run_pilot: choose the privacy mode with --mode (mode1 default, mode2) |
| 2026-10-15 | `8705e8b239` | `3fa13332e2` | Claude Sonnet 5.5 | Log 2026-10-15 session in the AI-use log |
| 2026-10-15 | `68d14fdb51` | `c15918ed3b` | Claude Sonnet 5.5 | Mode 3: realistic substitution with a per-session swap table |
| 2026-10-15 | `f3faec0bfb` | `6fc0cb2340` | Claude Sonnet 5.5 | PyCharm: reorganise run and test buttons into six numbered folders |
| 2026-10-16 | `b353ee6016` | `7634c28467` | Claude Sonnet 5.5 | Name detection: drop false PERSON detections in Modes 2 and 3 (133/324 -> 16/243), add mea |
| 2026-10-17 | `84a237b868` | `1960157aae` | Claude Sonnet 5.5 | Mode 4 (5.5): skeleton, docstrings and spec tests; function bodies left for the student |
| 2026-11-03 | `95e56b8cc2` | `d851eea26d` | Claude Sonnet 5.5 | Tidy before Mode 4: mode switch, stricter number scoring, Mode 3 fixes, fewer docs and run |
| 2026-11-03 | `3d784b49a4` | `fb71fd88ea` | Claude Sonnet 5.5 | Re-run Mode 1-3 pilots after the name fix; Mode 3 links first names |
| 2026-11-08 | `baf3fcc72a` | `e8e03b524a` | Claude Opus 5.5 | Mode 4 (5.5): first draft of the minimiser bodies, AI-written for the student to revise |
| 2026-11-08 | `88172b83a3` | `ab2502bb8f` | Claude Opus 5.5 | Mode 4: strip a copied 'Passage N:' label before the verbatim check |
| 2026-11-08 | `71cd37c5ae` | `1e61ea1bb9` | Claude Opus 5.5 | Mode 4: strip a bullet that comes after the 'Passage N:' label |
| 2026-11-08 | `7d273dcd68` | `b5ddf6a8fc` | - | feat: add dry-run full study runner for 800 cells |
| 2026-11-08 | `7ab4525602` | `bbbe684cd5` | - | fix: refuse incompatible study checkpoints and keep resume rows |
| 2026-11-08 | `f5b6ac2fbd` | `df93618a84` | - | docs: consolidate AI attribution into one file |
| 2026-11-08 | `bbb59df6d7` | `7a32359fd5` | - | feat: pin the field-level Mode 4 local prompt |
| 2026-11-08 | `253173f858` | `f2c29daaf1` | - | feat: add a local-only Mode 4 empty-copy diagnostic |
| 2026-11-09 | `e3d2538e27` | `8a33a63de6` | - | Merge branch 'claude/jovial-keller-57e10b' into 'main' |
| 2026-11-09 | `6077c4c36f` | `d4f678c52f` | - | Merge branch 'cursor/full-study-runner-b5a1' into 'main' |
| 2026-11-09 | `705d8d0936` | `b3a77cd988` | - | Merge branch 'cursor/ai-attribution-b5a1' into 'main' |
| 2026-11-09 | `30fd67fe99` | `bc46ba70c3` | - | Merge branch 'cursor/mode4-field-prompt-b5a1' into 'main' |
| 2026-11-09 | `656602dcf0` | `33d8c3b813` | - | Merge branch 'cursor/mode4-empty-diag-b5a1' into 'main' |
| 2026-11-09 | `87904447c1` | `9a8e9c44b0` | Claude Opus 5.5 | Mode 4: strip a copied document label ('GP letter:') before the verbatim check |
| 2026-11-09 | `8523ded2f6` | `3ec269bb27` | - | Merge branch 'claude/mode4-doc-label-fix' into 'main' |
| 2026-11-09 | `dcfd5cb22b` | `f4257f5368` | Claude Opus 5.5 | PyCharm: hide the .claude folder (Claude's working copies) from the project |
| 2026-11-09 | `a9fb5a6b56` | `fc276cbce7` | - | Edit mode4_local_diagnostic.py |
| 2026-11-09 | `c7e6dfee16` | `e43f5e270f` | Grok 4.7 (Cursor Agent) | Add student authorship headers with AI-assistance note |
| 2026-11-09 | `d9414e842f` | `e273b6ec88` | - | Merge branch 'authorship-headers' into 'main' |
| 2026-11-09 | `dcf532a870` | `06deb3f0b9` | Grok 4.7 (Cursor Agent) | Consolidate AI-assistance record into docs/AI_ASSISTANCE.md |
| 2026-11-09 | `234402e44c` | `f05a6df977` | - | Merge branch 'ai-attribution-single-record' into 'main' |
| 2026-11-09 | `c6c10b752f` | `0dd80838d0` | Claude Opus 5.5 | Move the AI-assistance record into ai_use/ and drop the last header |
| 2026-11-09 | `1c25703c03` | `e1831d8900` | - | Merge branch 'remove-ai-headers' into 'main' |
| 2026-11-09 | `535e9f3279` | `f77b39e469` | Claude Opus 5.5 | Add .mailmap so the student's commits show under one name |
| 2026-11-09 | `f9e16ad75f` | `62e7b21c8b` | - | Merge branch 'tidy-mailmap' into 'main' |
| 2026-11-06 | `aa3f954654` | `ac29c17705` | - | feat: add Mode 4 local minimiser and sentence-selection fallback |
| 2026-11-08 | `4086981a8d` | `cae2aac0d2` | - | chore: tidy setup docs without changing experiment behaviour |
| 2026-11-08 | `5a8dc6ef49` | `4bde17132f` | - | docs: record combined tidy and Mode 4 offline suite |
