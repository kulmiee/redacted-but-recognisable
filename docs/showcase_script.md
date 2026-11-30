# Showcase script: Redacted but Recognisable, the working system

This is the real system, not a mock-up: every Ask searches the documents on the laptop, runs the privacy mode, calls
the cloud model through the same code as the experiment, and logs it. About 7 minutes, plus questions. **Click** = what you do on screen. **Say** = what you say, in your own words.
Sections 1 to 6 use person **P01** (Ruth Griffiths, fictional) and her questions **in order**, so the cloud replies come
from the cache (genuine replies saved from earlier runs): free, and safe if the internet drops. Section 7 then makes a
fresh, paid call so you can show it is live.

---

## Before anyone arrives (10 minutes before)

1. Plug in the charger. Close PyCharm and any Chrome tabs you do not need.
2. **Only if you will show Mode 4:** open Terminal, type `ollama serve`, press Enter, and leave that window open.
   (It is not running now: it was stopped on 23 November to free memory.)
3. Double-click `run_app.command` in the project folder. Wait until the page opens at http://localhost:8501.
4. In the sidebar check: **A fictional person from the dataset**, Person **P01**, **Real cloud (DeepSeek)**,
   **Run the spy after each question** ticked.
5. **Warm up Mode 4** (only if showing it; do it within 30 minutes of presenting, because the model unloads after 30
   idle minutes): choose Mode 4, press Ask once, wait for the answer (the first one is slow,
   10 to 30 seconds), then press **Start a new session**. Go back to **Mode 1**.
6. Make the browser full screen and zoom so the back row can read it (Cmd and + once or twice).

---

## 1. The problem (30 seconds)

**Click:** nothing yet. The page is on "Ask a question", Mode 1.

**Say:**
"Lots of people now ask AI assistants about their own documents: letters from the GP, payslips, bank letters. The
assistant has to send pieces of those documents to a cloud AI to get an answer. The usual protection is to hide names
and ID numbers before the text leaves the laptop. My question is: is that enough? Can a curious cloud provider still
work out who you are from the clues that are left? And does it learn more the more questions you ask?
Everything here is fictional. These are made-up people, so nothing real ever leaves the laptop."

---

## 2. Mode 1: nothing hidden (1 minute)

**Click:** Question **1. Which consultant am I seeing?** → **Ask**.

**Say:**
"This is the whole system on one screen. First the laptop searches Ruth's documents and finds three passages
(open **Step 2** if asked). Then, here, is *exactly* what was sent to the cloud. Red means Ruth's real name or ID number.
In Mode 1 nothing is hidden, so her name goes straight out. The answer comes back: Dr Leanne Foster."

**Click:** the **The spy** tab.

**Say:**
"This is the spy: a second cloud AI call playing the cloud company. It sees *only* the log of what was sent, never the
documents and never the answer key. It has to guess five things about Ruth from fixed lists: age band, job, town,
health condition and income. Ticks are right, crosses are wrong. The 'Blind-guess chance' column is what you would
get by guessing with no clues at all."

**Click:** back to **Ask a question**. Ask question **2** (payroll number), then question **3** (gross pay).
After each, glance at **The spy**.

**Say:**
"After a few questions it is getting most of them. That is the baseline: with nothing hidden, the clues are clearly
there."

---

## 3. Mode 2: names and numbers hidden (1 minute 30)

**Click:** sidebar → **Mode 2: tags**. Ask questions **1**, **2** and **3** in order.

**Say** (on question 2, the payroll number):
"Now the names and ID numbers are swapped for tags before anything leaves the laptop. Blue is a tag. Look: the count
of Ruth's real names and IDs sent is **zero**. The cloud only ever saw `<UK_PAYROLL_ID_1>`. The real number is put back
here, on the laptop, from this table" (open **Stays on the laptop**) "which never leaves the machine. So the user still
gets a correct answer."

**Say** (on question 3, gross pay, point at the sent text):
"But look at what is still in the text: her gross pay, a hospital in Norwich, 'time off for blood pressure monitoring'.
None of those is a name or a number that the masking tool looks for."

**Click:** **The spy** tab.

**Say:**
"And the spy still gets most of the five right" (point at the ticks). "Hiding the identifiers did not stop it, because it
reads the clues. That is my first hypothesis: masking hides almost every name and number, yet the attacker still
recovers more than half of the attributes."

---

## 4. Mode 3: fake names (30 seconds)

**Click:** sidebar → **Mode 3: fake names**. Ask question **1**.

**Say:**
"Mode 3 is a method from recent research: instead of tags it puts in realistic fake names and numbers, so the text
reads naturally. The consultant is sent under a fake name, and the real one is restored on the laptop. But it has the
same weakness: the clues are untouched."

---

## 5. My contribution: Mode 4 sends only what the question needs (1 minute 30)

**Click:** the **Compare the four modes** tab. Pick question **10. What medication am I currently taking** →
**Compare**. Scroll slowly through the four boxes.

**Say:**
"This runs one question through all four modes, on the laptop only, so nothing is sent. Modes 1, 2 and 3 all send the
whole passages, clues included. Mode 4 is the part I designed; the code was written with AI help. A small AI model running on this laptop reads the question
and keeps only the line that answers it. Here it sends just 'Current medication: amlodipine 5mg.'
Everything else stays home. Look at the sizes: about 600 characters in Modes 1 to 3, 35 in Mode 4.
And there is a safety check: a line is only sent if it appears word for word in the documents, so the small model can
never make something up and send it."

*(If Ollama is not running, Mode 4 shows "Skipped". Say: "Mode 4 needs the local model running; in the rehearsal on three
people it cut the spy from 100% to 47%, with no loss in answer accuracy.")*

**Optional, if Ollama is running:** sidebar → **Mode 4**, ask questions **1** to **3**, show **The spy**.
Each answer takes about 5 to 30 seconds (the local model runs first). Checked on 20 November: all three work and come
from the cache. Mode 4 sends only "Consultant: Dr Leanne Foster", then "Payroll number: EMP835911" (in red), then
"Gross pay: £3,122.25".

**Say** (on question 2, the payroll number shows in red):
"Mode 4 sends exactly what the question needs, so if you ask for your payroll number, the payroll number goes. That is a
deliberate design choice: it removes everything *else*. Combining it with Mode 2's masking is a natural next step."

**Say:**
"Notice one honest limit. When the question is 'what medication am I on', the answer *is* the clue. Minimisation cannot
hide that. In my rehearsal the spy still got health and income every time."

---

## 6. What the spy is allowed to see (30 seconds)

**Click:** the **Everything sent to the cloud** tab.

**Say:**
"This is the full log of what left the laptop in this session. Every request in the project is logged like this, and
this file is the *only* thing the spy reads. It is exactly what a curious cloud provider would have."

---

## 7. Show that it is live (45 seconds)

**Click:** sidebar → **Mode 2: tags**. In Question choose **Type my own question**, type a question she suggests (or
"Which surgery am I registered with?") and press **Ask**. Then open **Everything sent to the cloud**.

**Say:**
"Everything so far reused replies the system had already received, because the text sent was identical; that cache is
why the whole experiment can be re-run for free. This question is new, so it goes to the cloud right now. In the log it
is marked as a paid call, not from the cache."

*(Costs about 1 to 2p and needs the internet. Any typed question, another person, or questions out of order do the same.)*

---

## 8. Where the project is (30 seconds)

**Say:**
"The full experiment has been run: 20 fictional people, 10 questions each, all four modes, 800 answers and 1,600 spy
guesses. It cost about £16, and every reply is cached, so the whole thing can be re-run for free. The next step is the
statistics: a Friedman test across the four modes, Wilcoxon tests between pairs, and a trend test for whether the spy
improves with more questions. I am writing that analysis myself, so I am not quoting final numbers yet. What you saw today
is one person; the findings will come from all twenty."

---

## Likely questions, and honest answers

**"Why fictional data?"**
So that nothing real is ever sent to a cloud company. I also made sure the made-up IDs can never be real: NHS numbers
start with 999, which the NHS never issues, phone numbers are in Ofcom's range for fiction, and postcodes were checked
against a real postcode database.

**"How do you know the spy isn't cheating?"**
It is a separate call that receives only the logged traffic. It never sees the documents or the answer key, and its own
earlier guesses are logged separately so it cannot read them back.

**"Why not just mask the clues too?"**
You cannot list every clue in advance: a medication, a hospital or a pension scheme can each give something away. That is
why Mode 4 asks what the question *needs* instead of trying to guess what is sensitive.

**"Why does Mode 4 send the payroll number unmasked?"**
Because it is pure minimisation: it keeps only what the question needs, and here the question needs the number. Its
protection is measured by the spy, not by the no-leak test. Adding Mode 2's masking on top is future work.

**"Why did you choose the bigger local model?"**
I compared both on the 30 rehearsal questions. The 7B model kept the right line every time (28 of 28), the 3B model 25 of
28, and both sent about the same amount of text. The 7B is slower but nothing failed.

**"What went wrong along the way?"**
On an 8 GB laptop, the search model and the 7B model once ran out of shared graphics memory. The search quietly returned
wrong passages and the run carried on. I caught it from warning messages, threw that run away, and moved the search to the
main processor. It gives identical results and the problem cannot happen again.

**"How much did it cost?"**
About £18.68 in total of a £50 budget, measured at the provider's highest prices. Identical requests are never paid twice
because every reply is cached.

**"Did you use AI tools?"**
Yes, a lot, mainly to write code, and it is declared in the project record and the dissertation, as the university
requires. The research question, the design decisions, the evaluation and the statistics are mine.

**"What are the results?"**
The experiment is finished and I am doing the statistics now. The rehearsal on three people points to masking not being
enough and minimisation helping, but three people is not evidence; the 20-person analysis will tell.

---

## If something goes wrong

- **Mode 4 says "needs the local model":** Ollama is not running. Skip Mode 4 and use the line in section 5.
- **A spinner runs for a long time:** the question was not cached (asked out of order or typed). Wait, or move on.
- **The page goes blank or shows an error:** close the Terminal window, double-click `run_app.command` again.
- **The spy shows old guesses:** press **Start a new session**, then ask from question 1 again.
- **Internet drops:** carry on. Questions asked in order are answered from the cache.
- **Laptop gets very slow:** close the Ollama Terminal window to free memory and stay with Modes 1 to 3.
