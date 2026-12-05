# Appendix A. Use of generative AI tools


## Tools

- **Claude:** Claude Code (Anthropic), Opus 5.5 and Sonnet 5.5 models, one Haiku sub-agent.
- **Cursor Grok:** Cursor Agent with Grok 4.7.
- **Grok Bot:** my Grok Bot assistants and the Cursor cloud agents they launched.


DeepSeek and the local `qwen2.5:7b` model are parts of the system being studied, not AI assistance.

## Where AI was used

### Environment, dataset generator, retrieval, cloud layer, answer pipeline, Mode 1, helper scripts, tests and design notes
- **Tool:** Claude
- **What AI did:** it helped to write the code, tests and notes from my specification
- **What I did:** I oversaw the editing of the code and inputed where i saw need

### Dataset identifier fix
- **Tool:** Claude
- **What AI did:** Replaced real-looking NHS numbers, phone numbers and postcodes; wrote the postcode check
- **What I did:** I reviewed the data generated and swapped the ones that may be real or are real to fakes.

### Attacker module and tests
- **Tool:** Claude
- **What AI did:** Helped to give an idea for the skeleton and tests, same goes for the body of the code
- **What I did:** I observed the code and edited minimally 

### Pilot runner, frozen prompts, DeepSeek provider, pilot write-up
- **Tool:** Claude
- **What AI did:** Proposed prompt fixes; wrote the runner, prompt record and tests; switched to DeepSeek; ran and wrote up the pilot
- **What I did:** Chose the fixes 

### Mode 2 masking, first function bodies
- **Tool:** Claude
- **What AI did:** Wrote the first version of the function bodies
- **What I did:** Reviewed and edited it slightly 

### Mode 2 masking, no-leak test, name detection
- **Tool:** Claude
- **What AI did:** Wrote the skeleton, tests and no-leak test; simplified the bodies; fixed number and name leaks; wrote the name-detection fix and its measurement
- **What I did:** found the false name detections and Reviewed and edited it slightly 

### Mode 3 substitution, tests, mode switch
- **Tool:** Claude
- **What AI did:** Helped with the edits and writing of the section 
- **What I did:** Reviewed and edited it slightly 

### Mode 4 minimisation and tests
- **Tool:** Claude
- **What AI did:** Wrote the skeleton, tests, function bodies, first local prompt and the label-stripping fixes
- **What I did:**  out lined the build of the mode and chose qwen2.5:7b from the local comparison

### Mode 4 prompt wording and empty-copy diagnostic
- **Tool:** Cursor Grok
- **What AI did:** Rewrote the local prompt at field level, pinned its hash, wrote the diagnostic script, tests and note
- **What I did:** Reviewed and edited it slightly 

### Study runner, cost estimate, verification logs
- **Tool:** Cursor Grok
- **What AI did:** Wrote the 800-cell runner with checkpoint and resume, its tests, the cost estimate and logs
- **What I did:** I checked the run and edited it

### Statistics and figures (steps 6.4 to 6.9)
- **Tool:** Claude
- **What AI did:** Wrote per-person scores, Friedman, Wilcoxon-Holm and trend tests, H1 to H3 checks, four figures
- **What I did:**  fixed the test choices and moved around the format

### Re-mark: Excel version
- **Tool:** Claude
- **What AI did:** Made the formatted Excel sheet and made the agreement script read it. 
- **What I did:** I went over it manually and marked it.

### User interface, tests, run guide, showcase script
- **Tool:** Claude 
- **What AI did:** Wrote the Streamlit interface and its guides

### Reviews and advice
- **Tool:** Grok Bot, Claude
- **What AI did:** Code walkthrough for the viva, merge request and repository reviews; Claude's self-assessment against the marking scheme and improvement advice
- **What I did:** Took the advice and implemented it


