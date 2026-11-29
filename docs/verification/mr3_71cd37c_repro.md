# MR !3 commit 71cd37c, offline check

Not posted to MR !3. Detached worktree only. No model call.

Live head of `mode4-draft` on 2026-11-08, after fetch, was
`71cd37c5ae527a19bf268f9bd15f2e9235c40492`, which is the commit named in the request.
Parent `88172b83a3648ca29960f0dfd0064a9e7a6285b9aeff`. The commit adds `strip_markers`:
one bullet, then one `Passage N:` label, then one bullet.

Fixture: the two `PASSAGES` in `tests/test_mode4_minimisation.py` (Norwich GP line;
`Clinic: Cardiology Outpatients  Consultant: Leanne Foster`).

| Input | Output |
|---|---|
| `Passage 2: - Consultant: Leanne Foster` | `Consultant: Leanne Foster` |
| `Passage 2: * Consultant: Leanne Foster` | `Consultant: Leanne Foster` |
| `Passage 2: Consultant: Leanne Foster` | `Consultant: Leanne Foster` |
| `- Passage 2: Consultant: Leanne Foster` | `Consultant: Leanne Foster` |
| `- - Consultant: Leanne Foster` | `Consultant: Leanne Foster` |
| `Passage 2: Passage 1: Consultant: Leanne Foster` | `` |
| `passage 2: Consultant: Leanne Foster` | `` |
| `PASSAGE 2: Consultant: Leanne Foster` | `` |

The bullet-after-label cases that returned `''` at `88172b8` now keep the consultant line.
A second `Passage N:` label, and a label that is not exactly `Passage` plus digits, are still dropped.
That is one `re.match` of `Passage \d+:` in `strip_markers`, then a substring check.

```bash
cd /tmp/mr3-71cd37c
.venv/bin/python -m pytest tests/test_mode4_minimisation.py -v --tb=line \
  -k 'not test_ask_local_model_returns_text and not test_real_model_keeps_the_answer_and_drops_the_rest'
```

**42 passed, 2 deselected, 0 failed**, 0.32s. Python 3.12.3, pytest 9.1.1.
The two deselected tests are the live Ollama tests. They were not run.

Full suite on the same commit, live tests left to the skip marker (Ollama was not running):

```bash
.venv/bin/python -m pytest -v --tb=line -ra
```

**202 passed, 2 skipped, 0 failed**, 25.04s. Skips: `test_ask_local_model_returns_text` and
`test_real_model_keeps_the_answer_and_drops_the_rest`, reason `Ollama with qwen2.5:3b is not running`.
Log: `docs/verification/pytest-before-study-71cd37c.txt`.
