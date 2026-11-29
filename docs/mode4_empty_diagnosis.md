# Mode 4 empty-copy diagnosis

Not a live re-measurement.

Mac counts reported for `bbb59df` (3 live tests passed; P01–P03 × 10, top 3: MR6 kept 24/30, empty 4, 9% text; MR3 draft kept 25/30, empty 2, 17%; new empties P01 medication, P02 hospital appointment, P03 “which doctor wrote to me”) were not reproduced here. Raw model replies were not available. This note does not treat those counts as a proven cause.

## Proven from this checkout

The filter `keep_verbatim_lines` keeps a line when the collapsed line is a substring of a passage, including a line with no label. It drops a paraphrase and an empty reply. It does not drop `Clinic: Cardiology Outpatients` if that line is what the reply contains. The clinic exclusion is in the prompt, not in the filter.

Source lines below are from the committed PDFs, grouped by `split_into_passages` (4 non-empty lines) and prefixed the way `load_person_passages` prefixes them. They are not a claim that a Mac index returned these three as the top 3.

Hypothetical replies, not observed model output:

| Passage (committed PDF) | Hypothetical reply | Filter output |
|---|---|---|
| P01 `... Current medication: amlodipine 5mg.` | `Current medication: amlodipine 5mg.` | same line kept |
| same | `amlodipine 5mg` | `amlodipine 5mg` kept |
| same | `The medication is amlodipine 5mg.` | empty (not verbatim) |
| same | empty | empty |
| P02 `Hospital letter: Clinic: Cardiology Outpatients Consultant: Dr Samuel Elliott Appointment date: 17 August 2025 ...` | `Appointment date: 17 August 2025` | same line kept |
| same | `17 August 2025` | `17 August 2025` kept |
| same | `Clinic: Cardiology Outpatients` | that clinic line kept |
| same | `Your hospital appointment is 17 August 2025.` | empty |
| P03 `GP letter: Yours sincerely, Dr Geraldine Rees Elmwood Surgery` | `Dr Geraldine Rees` | `Dr Geraldine Rees` kept |
| same | `The doctor is Dr Geraldine Rees` | empty |

The GP name has no `Doctor:` label. Medication and the hospital date do have labels (`Current medication:`, `Appointment date:`). An unlabelled verbatim copy is not what the filter is rejecting.

## Not proven

Whether the reported empties were an empty model reply or a paraphrase the filter dropped. Whether the Mac top 3 contained these lines. The known retrieval miss for “Which doctor wrote to me” is still possible on a given index. P01’s unit-test fixture says `Consultant: Leanne Foster`; the committed P01 hospital PDF says `Consultant: Dr Leanne Foster`. Those are different strings.

## Candidate

`CANDIDATE_SYSTEM_PROMPT` in the diagnostic script allows an unlabelled verbatim span and more than one necessary fact, and still tells the model not to copy a neighbouring field. The positive example is still `Consultant: A. Example` so the clinic line stays excluded. It does not replace `MINIMISER_SYSTEM_PROMPT` or the SHA-256 in `docs/mode4_prompt.md`. It is not a validated protocol.
