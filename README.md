# Redacted but Recognisable

COMP 6110 Senior Project, BSc Computer Science.

AI assistance is recorded in [ai_use/AI_ASSISTANCE.md](ai_use/AI_ASSISTANCE.md).

**Research question:** in a hybrid RAG system that hides personal details before sending text to
a cloud LLM, can an AI attacker still infer who the person is from the clues that remain? And does
that leakage build up over a session?

All data in this project is **fictional**. No real people's data is used or sent anywhere.

## Status

| Milestone | Status |
|---|---|
| 1. Environment | Done |
| 2. Fictional dataset + ground truth | Done |
| 3. RAG pipeline + Mode 1 + cloud logging | Done |
| 4. Attacker, scoring, 3-person pilot | Done: pilot passed (100% in Mode 1) |
| 5. Privacy modes 2-4 | Done (Mode 4 on qwen2.5:7b) |
| 6. Experiment + statistics | Done: 800 runs (16-17 Nov 2026), statistics and figures in `results/` |
| 7. User interface | Built: `app/main.py` (see [docs/running_the_system.md](docs/running_the_system.md)) |

## Setup

Requires macOS or Linux, Python 3.11 (3.12 should also work but was not tested) and [Ollama](https://ollama.com).
The install downloads PyTorch and spaCy's large English model, about 2-3 GB, so it takes a while.
Create the `.venv` below before using `run_app.command`: the launcher runs `.venv/bin/streamlit`.

```bash
python3.11 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env          # then add your DeepSeek API key; .env is never committed
ollama serve &                 # local model server
ollama pull qwen2.5:7b        # the Mode 4 model (config.OLLAMA_MODEL)
```

## Usage

Everything runs from the terminal:

```bash
.venv/bin/python scripts/check_env.py qwen2.5:3b     # benchmark a local model
.venv/bin/python -m scripts.build_dataset            # rebuild the fictional dataset
.venv/bin/python -m scripts.check_postcodes           # confirm no fictional postcode is a real one (needs internet, free)
.venv/bin/python -m scripts.index_documents          # index PDFs into the local vector store
.venv/bin/python -m scripts.check_retrieval          # retrieval hit rate (free)
.venv/bin/python -m scripts.estimate_cost            # cost of the full experiment (free)
.venv/bin/python -m scripts.run_pilot                # Milestone 4 pilot (PAID; cached reruns are free)
.venv/bin/python -m scripts.run_study               # the full study (PAID; cached reruns are free)
.venv/bin/python -m src.analysis.statistics          # statistics -> results/statistics_summary.md (free)
.venv/bin/python -m src.analysis.figures             # figures -> results/figures/ (free)
.venv/bin/streamlit run app/main.py                  # the working system's interface, http://localhost:8501
.venv/bin/pytest -q                                  # run all tests
```

## Project layout

The code follows the six steps of the system (step numbers in brackets).

```
config.py             all settings (paths, models, budget, prices; cloud LLM = DeepSeek deepseek-v4-pro, provider configurable); secrets come from .env
src/
  dataset/            fictional people, planted clues, PDF documents, questions
  rag/                [2] read PDFs, split into passages, local vector search
  privacy/            [3, 5] the four privacy modes (prepare before the cloud, restore after)
  cloud/              [4, 6] the only path to the cloud: traffic log, cache, budget
  pipeline/           [1-6] one question end to end, answer scoring
  attacker/           curious cloud provider: guesses the 5 attributes from the traffic log
  analysis/           per-person scores, statistical tests (H1-H3), figures
scripts/              command-line entry points (see Usage)
tests/                pytest tests (all use a free offline provider)
data/
  people/             generated PDFs (what the RAG system reads)
  ground_truth/       true attributes + identifiers (never sent to the cloud)
  questions/          10 questions per person with expected answers
  attribute_options.json   the fixed lists the attacker chooses from
results/              experiment outputs (see 'Results files' below)
docs/                 design notes, run guides, verification logs
ai_use/               record of AI assistance (handbook s.9.7)
```

Not in Git (regenerated locally): `.env` (API key), `.venv/`, `chroma_db/`, `cache/`, `logs/`.

## Results files

| File | What it is |
|---|---|
| `results/statistics_summary.md` | **Start here:** every test result and the verdict on H1, H2, H3 |
| `results/figures/` | the four figures used in the dissertation |
| `results/study_answers.csv` | answer correct or not, for all 800 runs |
| `results/study_attacker_cumulative.csv`, `study_attacker_single.csv` | the attacker's guesses after each question (whole session so far / that question only) |
| `results/per_person_scores.csv` | one score per person and mode (the unit of the statistics) |
| `results/remark/` | manual re-mark of 20% of answers (step 6.3): the agreement report is added here once the marking is finished |

Supporting records (kept because the scripts and the provenance file point to these exact paths):

| File | What it is |
|---|---|
| `results/pilot*.csv`, `results/pilot*_output.txt` | the 3-person pilot that came before the full study, one file per mode |
| `results/pilot_mode4_3b_*`, `results/mode4_model_comparison/` | the 3B vs 7B comparison used to choose the Mode 4 model |
| `results/pilot_mode4_7b_2026-11-15_memory_error*` | a Mode 4 pilot spoiled by a GPU memory fault; kept as a record, **not** used in any result |
| `results/study_run_*.log`, `study_provenance.json`, `study_checkpoint*`, `study_plan.csv` | run records: what ran, when, from which commit |
| `docs/verification/` | saved test-suite output before and after each change to the study runner |

## Known limitations

These are reported in full in the dissertation; they are listed here so nobody has to find them in the code.

- **One name got past Modes 2 and 3.** Presidio checks one passage at a time. For P05 and P09 the name sits
  in a letter heading with no sentence around it, and it is not detected. In the study P09's full
  (fictional) name was sent to the cloud on question 6, once in Mode 2 and once in Mode 3. `tests/test_no_leak.py` records both
  cases as expected failures; the modes were not changed after the study, so the results match the code.
- **One retrieval miss.** For P01 and P02, "Which doctor wrote to me after my appointment?" does not find
  the GP-letter signature passage, so that answer is wrong in every mode.
- **Six attacker replies needed a retry** in the study (five of them in Mode 4) because the reply could not
  be read. All six succeeded on retry.
- **Small, fictional sample.** 20 made-up people with planted clues, one run per person and mode, and one
  cloud model (DeepSeek). Results show the risk is real; they do not measure how often it happens with
  real documents.

## Method

Design Science Research, in two-week build-and-evaluate cycles.
