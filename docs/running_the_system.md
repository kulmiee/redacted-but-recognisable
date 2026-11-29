# Running the working system (project plan Milestone 7)

The system's user interface is a small web page that runs on this laptop: `app/main.py`, built with Streamlit. It uses the same pipeline
as the experiment (search, privacy mode, `ask_cloud`, restore, spy), so the cache, the budget guard and the traffic
log all apply. All people and documents are fictional.

## Start it

Double-click `run_app.command` in the project folder, or in a Terminal:

```bash
cd ~/Projects/redacted-but-recognisable
.venv/bin/streamlit run app/main.py
```

It opens at http://localhost:8501. Close the Terminal window to stop it.

For **Mode 4**, start the local model first in a second Terminal window: `ollama serve`. The page says so on screen if it
is not running.

## What is on the screen

| Part | What it shows |
|---|---|
| Sidebar | Dataset person (P01 to P20) or your own fictional PDF; the privacy mode; real cloud or free offline rehearsal; spend so far |
| Ask a question | The six steps for one question: passages found on the laptop, exactly what was sent (red = this person's real names and IDs, blue = tags or fakes), the table that stays on the laptop, the cloud's reply and the restored answer |
| The spy | The spy's five guesses after each question, marked against the answer key, with its accuracy over the session |
| Compare the four modes | One question through all four modes, prepared on the laptop only. Free; nothing is sent |
| Everything sent to the cloud | The session's traffic log, the only thing the spy is allowed to read |

## Cost: rehearse once, then it is free

Every cloud reply is cached by the exact text sent. The system is set up so that **a dataset person's questions, asked in
order from question 1, give exactly the text the pilot and the full study sent**, so they come from the cache for £0.
Mode 3 is seeded with the study's session name so it picks the study's fake names. (Checked on 17 November 2026: P01
question 1 in Modes 2 and 3, answer and spy, both from the cache.)

Asking questions out of order, a typed question, or an uploaded PDF costs about 1 to 2p per question plus the spy.
Whatever you rehearse is cached too, so **rehearse the exact sequence once before Friday**; on the day it then replays
from the cache and works even if the internet is down.

"Offline rehearsal (fake cloud, free)" never contacts the cloud. Its answers are dummy text; use it to practise clicking.

## The uploaded-PDF guard

An uploaded PDF is indexed in a temporary store on the laptop. Until the box "I confirm these documents are fictional"
is ticked, Ask only shows what *would* be sent; nothing leaves the laptop. Never upload a real person's document.
An uploaded document has no answer key, so the spy's guesses are shown but not marked.

## A five-minute storyline (suggested)

1. **The problem.** P01, Mode 1, questions 1 to 3. Point at the text sent: name, NHS number, everything. Open the spy tab.
2. **Hiding names is not enough (H1).** Mode 2, questions 1 to 3. Zero real names and IDs sent (blue tags), yet the spy
   still guesses the town, job and health condition from the clues (the hospital, the payslip, the medication).
3. **Fake names look natural but leak the same clues.** Mode 3, question 1: the fake consultant is restored to the real one.
4. **Side by side.** Compare tab with question 10 (medication): Mode 1 to 3 send the clue; Mode 4 sends only the dose line.
5. **What the spy sees.** "Everything sent to the cloud" tab: this file is all the curious cloud provider has.
6. **Optional.** Upload a made-up PDF and show the preview guard.

Rehearsal numbers you can quote are in `docs/pilot_results.md` and `docs/mode4_model_comparison.md` (3 people, so not
findings). The full study's numbers are not analysed yet; do not quote them from the screen.

## On the day

- Plug in the charger. Close Chrome tabs you do not need, and PyCharm. The 7B model needs about 4.6 GB of the 8 GB.
- Start `ollama serve` first (only for Mode 4), then `run_app.command`.
- If Mode 4 is slow or the laptop struggles, skip it: the Compare tab still shows Modes 1 to 3.
- "Start a new session" clears that person-and-mode's log, so the spy starts from nothing again.
- The interface writes only `logs/traffic/app-*.jsonl`. It never touches the pilot or study logs.

## Known limits

- The spy and the answers use the same cloud model (DeepSeek), as in the experiment.
- In Mode 3, a number Presidio sees as a phone number but which has a different length gets random digits in the same
  shape (seen with a made-up NHS number in a test PDF).
