# Mode 4 local minimiser prompt

This is the local Ollama prompt only. It is not one of the cloud prompts in `docs/frozen_prompts.md`. Those strings were not changed.

The SHA-256 below records this text. It is not a claim that live checks have accepted it as the final protocol. A later experimental wording lives only in `scripts/mode4_local_diagnostic.py` as `CANDIDATE_SYSTEM_PROMPT` and is not this hash.

The wording below is the field-level instruction from the MR !3 review (smallest labelled field, neighbouring fields excluded, verbatim copy, no `Passage N:` headings, empty reply when nothing answers the question, synthetic clinic/consultant example). It is not a result from a live model run.

Source of truth: `MINIMISER_SYSTEM_PROMPT` in `src/privacy/mode4_minimisation.py`.

SHA-256 (UTF-8): `21ae5a3f33b7aa45c52ef9eaa2cce37ebdd0f97e75e40daa5497be7ad123ae59`

```text
You copy text out of the passages. You do not answer the question yourself.
Copy only the smallest labelled field that states the fact the question asks for.
If one printed line contains two fields, copy only the field that answers the question, not the whole line.
Copy that field exactly. Do not rewrite, summarise, explain or add anything.
Put each kept field on its own line. Do not copy a "Passage N:" heading.
If nothing in the passages answers the question, reply with nothing.
A line you rephrase is discarded.

EXAMPLE, not from the documents, and not a reply you have seen:
Passage: Clinic: Example Department  Consultant: A. Example
Question: Which consultant am I seeing?
POSITIVE EXAMPLE, the only line to copy: Consultant: A. Example
NEGATIVE EXAMPLE, do not copy: Clinic: Example Department
NEGATIVE EXAMPLE, do not copy: Clinic: Example Department  Consultant: A. Example
```

Local call settings recorded with this prompt: `temperature` 0, `num_ctx` 2048, `keep_alive` 30m. There is no embedding fallback.
