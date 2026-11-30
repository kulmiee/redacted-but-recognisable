# Manual re-mark (step 6.3)

- `remark_sheet.csv`: the blind sheet as generated (160 answers, 20%, seed 6110), no marks.
- `remark_sheet.xlsx`: the same sheet, marked by the student (`my_mark`, `my_note`).
- `auto_marks_key.csv`: the automatic marks and modes, hidden from the student until marking was finished.
- `agreement.md`: output of `python -m scripts.remark agreement`.

Marking was finished on 29 November 2026. The first agreement check gave 159/160 (kappa 0.94). The one
disagreement, item 97 (expected 26 August 2025, shown 20 May 2025), had been marked 1 by mistake; the student
corrected it to 0 after that check, giving 160/160 (kappa 1.00). These files were committed after marking.
