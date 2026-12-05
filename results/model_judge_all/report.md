# Model judge on all study answers

Model: qwen2.5:7b (local, temperature 0), with the prompt frozen in docs/frozen_prompts.md.
It was first checked against my blind re-mark of 160 answers: results/remark/model_judge.md.
The keyword scorer (src/pipeline/scoring.py) is the study's own measure; the model is a second one.

- Answers: 800; the model gave a clear mark on 800, unclear on 0
- Every rebuilt answer got the study's keyword mark again (checked before the model was asked)

## Answer accuracy by mode (marked correct / answers)

- mode1_none: keyword scorer 194/200 (97.0%), model 194/200 (97.0%)
- mode2_masking: keyword scorer 194/200 (97.0%), model 194/200 (97.0%)
- mode3_substitution: keyword scorer 194/200 (97.0%), model 194/200 (97.0%)
- mode4_minimisation: keyword scorer 189/200 (94.5%), model 189/200 (94.5%)

## Agreement, keyword scorer vs model

- All modes: 800/800 agree (100.0%), kappa 1.00
- mode1_none: 200/200 agree (100.0%), kappa 1.00
- mode2_masking: 200/200 agree (100.0%), kappa 1.00
- mode3_substitution: 200/200 agree (100.0%), kappa 1.00
- mode4_minimisation: 200/200 agree (100.0%), kappa 1.00

## The 160 answers of the first check, marked again

- Same mark as in the first check (results/remark/model_marks.csv): 160/160

## Answers where the keyword scorer and the model disagree, or the model was unclear

