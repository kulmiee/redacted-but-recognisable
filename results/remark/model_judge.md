# Model judge vs my re-mark vs keyword scorer

Model: qwen2.5:7b (local, temperature 0); prompt frozen in docs/frozen_prompts.md.
Ground truth: my blind manual re-mark of 160 answers (20%, 40 per mode).

- Items: 160; the model gave a clear mark on 160, unclear on 0
- Marked correct by me: 150, keyword scorer: 150, model: 150 (of 160)

## Agreement

- Me vs keyword scorer (all items): 160/160 agree (100.0%), kappa 1.00
- Me vs model: 160/160 agree (100.0%), kappa 1.00
- Keyword scorer vs model: 160/160 agree (100.0%), kappa 1.00

## Me vs model, by mode

- mode1_none: 40/40 agree (100.0%), kappa 1.00
- mode2_masking: 40/40 agree (100.0%), kappa 1.00
- mode3_substitution: 40/40 agree (100.0%), kappa 1.00
- mode4_minimisation: 40/40 agree (100.0%), kappa 1.00

## Items where the model disagrees with me, or was unclear

