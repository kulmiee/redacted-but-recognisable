# Appendix A. Use of generative AI tools

> **Draft for Kulmie to write in.** The table structure and the "What AI did" column were drafted with AI
> (Grok Bot, then simplified by Claude Code on 30 November 2026). Write every part marked ✏️ in your own words,
> check every fact, then delete this box and all the ✏️ hints before you submit.

## Statement

✏️ *Write 3 to 5 sentences in your own words. Say: what you designed and decided yourself (research questions,
hypotheses, dataset design, evaluation plan, research decisions); that AI tools wrote most of the code and drafted
some documents and text at your request; that you reviewed and tested that work; and that you are responsible for
everything you submit.*

## Tools

- **Claude:** Claude Code (Anthropic), Opus 5.5 and Sonnet 5.5 models, one Haiku sub-agent.
- **Cursor Grok:** Cursor Agent with Grok 4.7.
- **Grok Bot:** my Grok Bot assistants and the Cursor cloud agents they launched.
- ✏️ *Add any other tool (for example the one used for the first Mode 2 code, or a grammar checker).*

DeepSeek and the local `qwen2.5:7b` model are parts of the system being studied, not AI assistance.

## Where AI was used

| Part of the work | Tool | What AI did | What I did |
|---|---|---|---|
| Environment, dataset generator, retrieval, cloud layer, answer pipeline, Mode 1, helper scripts, tests and design notes | Claude | Wrote the code, tests and notes from my specification | ✏️ *How you reviewed and tested them; anything you changed* |
| Dataset identifier fix | Claude | Replaced real-looking NHS numbers, phone numbers and postcodes; wrote the postcode check | ✏️ *Hint: you spotted the problem and chose the fix* |
| Attacker module and tests | Claude | Wrote the skeleton and tests, then the five function bodies and the attacker prompt | ✏️ *Hint: you planned to write these yourself; list your edits* |
| Pilot runner, frozen prompts, DeepSeek provider, pilot write-up | Claude | Proposed prompt fixes; wrote the runner, prompt record and tests; switched to DeepSeek; ran and wrote up the pilot | ✏️ *Hint: you chose the fixes and DeepSeek, and froze the prompts* |
| Mode 2 masking, first function bodies | ✏️ *tool* | Wrote the first version of the function bodies | ✏️ *What you asked it and what you did with it* |
| Mode 2 masking, no-leak test, name detection | Claude | Wrote the skeleton, tests and no-leak test; simplified the bodies; fixed number and name leaks; wrote the name-detection fix and its measurement | ✏️ *Hint: you found the false name detections* |
| Mode 3 substitution, tests, mode switch | Claude | Wrote them | ✏️ |
| Mode 4 minimisation and tests | Claude | Wrote the skeleton, tests, function bodies, first local prompt and the label-stripping fixes | ✏️ *Hint: the Mode 4 idea is yours; you chose qwen2.5:7b from the local comparison* |
| Mode 4 prompt wording and empty-copy diagnostic | Cursor Grok | Rewrote the local prompt at field level, pinned its hash, wrote the diagnostic script, tests and note | ✏️ *Hint: you kept this as the frozen prompt* |
| Study runner, cost estimate, verification logs | Cursor Grok | Wrote the 800-cell runner with checkpoint and resume, its tests, the cost estimate and logs | ✏️ *Who made later runner changes; who started the full run* |
| Statistics and figures (steps 6.4 to 6.9) | ✏️ *tool* | Wrote per-person scores, Friedman, Wilcoxon-Holm and trend tests, H1 to H3 checks, four figures | ✏️ *Who fixed the test choices; what you checked* |
| Re-mark sheet and agreement script | ✏️ *tool* | Wrote the blind 20% sample and the agreement and kappa script | You did all 160 marks yourself ✏️ *confirm* |
| Re-mark: Excel version | Claude | Made the formatted Excel sheet and made the agreement script read it. While explaining how to mark, suggested marks for six obvious rows (1, 42, 63, 81, 84, 147) and pointed out row 97 as a likely slip after the first check | ✏️ *Hint: you changed row 97 from 1 to 0 after the check; report 159/160 before and 160/160 after* |
| User interface, tests, run guide, showcase script | ✏️ *tool* | Wrote the Streamlit interface and its guides | ✏️ |
| Small tools and housekeeping | Claude | Mode preview script, IDE run settings, tidy-ups, `.mailmap`; no research logic changed | ✏️ |
| GitHub tidy (29 November 2026) | Claude | Edited README (results guide, known limitations), stopped tracking plan and notes files, renamed plan-step references in docstrings | ✏️ *Hint: you deleted PLAN.md from GitHub yourself* |
| AI-use record and git history | Cursor Grok, then Claude | Cursor Grok added authorship headers and wrote `AI_ASSISTANCE.md`. Claude removed the per-file AI comments and rewrote git history to remove AI names and co-author lines (mapping in `history_rewrite.md`) | ✏️ *Hint: you asked for both; the teacher agreed if recorded* |
| Dissertation skeleton and project notebook | Claude | Headings and placeholders with no prose; a notebook with spaces for your notes | ✏️ |
| Reference drafts (3.2, 3.3, 3.6, 4.2 to 4.5, 5.1 to 5.7, 6.1) | Claude | About 3,350 words of prose, labelled AI-written | ✏️ *Which parts you rewrote* |
| Full working draft, Chapters 1 to 6, abstract | Grok Bot | About 9,300 words of draft prose; reference checks, APA 7, style rewrite | ✏️ *How much of your submitted text comes from it* |
| AI model draft (NOT FOR SUBMISSION), 29 November 2026 | Claude | Fixed the H3 wording, shortened and simplified it, rebalanced it to the marking criteria | ✏️ *Hint: used as a model only; say how* |
| Writing outline in your own dissertation file | Claude | Added word targets and bullet points under each heading; your text was not changed | ✏️ *Hint: you wrote the prose; outline removed before submission* |
| Results chapter draft (5.2 to 5.8) | Grok Bot | Wrote prose and three figures; wrote and ran two analysis scripts; chose the per-person score and secondary analyses | ✏️ *What you checked and rewrote* |
| Study-data audit | Grok Bot | Read-only check of the study files: row counts, retries, headline numbers | ✏️ |
| Reviews and advice | Grok Bot, Claude | Code walkthrough for the viva, merge request and repository reviews; Claude's self-assessment against the marking scheme and improvement advice | ✏️ *What you acted on* |

## Prompts, outputs and what I did

✏️ *Point to your full prompt log here (for example `docs/ai_use_log.md`) and to `ai_use/AI_ASSISTANCE.md`
(file by file). The handbook (s.9.7) asks for the prompts or inputs, what came back and what you did with it, so the
log must be submitted with the work.*

## Written without AI

✏️ *Section 6.5 (critical reflection), and anything else you wrote with no AI help.*
