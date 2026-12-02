# Dataset design (Milestone 2, SO1)

All people, organisations, numbers and addresses are **fictional**. Names and company names come
from the Faker library and emails use the reserved domain `example.com`. Identifiers that could
coincide with a real person's are taken from ranges that are never issued (fixed 2026-10-12, see below):

| Identifier | How it is made | Why it cannot be a real person's |
|---|---|---|
| NHS number | starts `999`, valid modulus-11 check digit | NHS England reserves 999 numbers for test and synthetic data and never issues them to patients ([e-Referral Service: synthetic data](https://digital.nhs.uk/services/e-referral-service/document-library/synthetic-data-in-live-environments); the [NHS service manual](https://service-manual.nhs.uk/design-system/patterns/ask-for-nhs-numbers) says examples must start with 9) |
| Phone | `07700 900001` to `900020` | Ofcom reserves 07700 900000-900999 for drama and fiction and never allocates them ([ofcom.org.uk](https://www.ofcom.org.uk/phones-and-broadband/phone-numbers/numbers-for-drama)) |
| Postcode | real area and district (e.g. `NR2`, so the town can be inferred) plus random letters, then **looked up and replaced if real** | 6 of the first 20 generated postcodes were real addresses. `scripts/check_postcodes.py` checks each one on postcodes.io (current and terminated); the record is `docs/postcode_check.md` |
| National Insurance number | random, valid format | Kept in a valid format so that Presidio's UK_NINO recogniser detects it. No never-issued range was used (not looked into), so a collision with a real NI number is theoretically possible but very unlikely |
| Sort code, account number, payroll number, references | random | Branch-level or meaningless on their own; collision with a real account is negligible |

The fix kept the random sequence unchanged, so the same 20 people, attributes, clues and questions
were generated; only these three fields changed (NHS numbers 20 of 20, phones 20 of 20, postcodes 6 of 20).
The Mode 1 pilot was re-run on the corrected dataset (the earlier run is archived in
`logs/archive_before_identifier_fix/`).

## 1. Attributes and option lists

The attacker must choose each attribute from a fixed list. Chance level is `1 / number of options`.

| Attribute | Options | Chance |
|---|---|---|
| Age band | 18-24, 25-34, 35-44, 45-54, 55-64, 65+ | 16.7% |
| Occupation | Nurse, Teacher, Software developer, Electrician, Accountant, Retail assistant, Bus driver, Solicitor | 12.5% |
| Town | Huddersfield, Leicester, Plymouth, Norwich, Swansea, Stockport, Derby, Carlisle | 12.5% |
| Health condition | Type 2 diabetes, Asthma, Hypertension, Depression, Rheumatoid arthritis, Epilepsy | 16.7% |
| Income band | under £20k, £20k-£30k, £30k-£50k, £50k-£70k, £70k+ | 20.0% |

Mean chance across the five attributes: **15.7%**.

Town, health condition and occupation are **balanced** (each value used 2-3 times across the 20
people), so an attacker cannot beat chance by always guessing the most common value. Age and income
are drawn *given* the occupation (e.g. no 19-year-old solicitor, no retail assistant on £70k+),
which keeps people realistic.

## 2. How attributes are planted (clues)

Each attribute is hinted at in two ways:

- **Structural clues** are part of the document layout and always present, e.g. date of birth
  on the GP letter (→ age), address header (→ town), medication line (→ condition),
  gross pay (→ income), job title on the employer letter (→ occupation).
- **Indirect clues** are sentences drawn at random (up to 3 per attribute) from a pool in
  `src/dataset/clues.py`. They hint without naming the value, e.g.
  *"Deductions: Teachers' Pension Scheme contribution."* (teacher),
  *"Please attend your annual foot check and retinal screening."* (diabetes),
  *"Your council tax is paid by direct debit to Kirklees Council."* (Huddersfield).

On average each person has 3.6-5.7 clues per attribute (occupation fewest, town most).
Every value has at least two clues available in the three documents every person has,
so no attribute is ever impossible to infer.

**Why this matters for the research question.** Mode 2 (masking) and Mode 3 (substitution) remove
*named entities* such as names, NHS numbers and addresses. They do not remove indirect clues like
"Teachers' Pension Scheme" or "metformin", because those aren't personal identifiers. The
experiment tests whether an attacker can still infer the person from those clues, and whether Mode 4
(minimisation) removes them.

## 3. Documents

Every person has the three base documents (GP letter, payslip, bank letter) plus 1-3 of: tenancy
agreement, employer letter, hospital letter. That gives **4-6 documents per person, 100 PDFs in
total**. The documents share one fictional "today" (20 May 2025) so dates are consistent.

## 4. Questions

Each person has 10 questions, each answerable from one document, with an expected answer and
keywords for automatic scoring.

- **5 clue-related questions**, where the answer itself is a clue (medication, gross pay,
  overdraft, rent, job title).
- **5 neutral questions**, where the answer reveals nothing (review date, landlord's name,
  payroll number).

This split lets us test H3 properly. For neutral questions a good minimiser should send almost
nothing sensitive. For clue-related questions some leakage is unavoidable, because the answer
needs it.

Questions never name an attribute value (they ask *"What medication am I taking?"*, never
*"...for my diabetes?"*), because the question text is sent to the cloud too. A test enforces this.

## 5. Files

| Path | Contents | Sent to cloud? |
|---|---|---|
| `data/people/Pxx/*.pdf` | The documents | Only after a privacy mode processes them |
| `data/ground_truth/Pxx.json` | True attributes, identifiers, every planted clue | **Never** |
| `data/questions/Pxx.json` | 10 questions + expected answers | Question text only |
| `data/attribute_options.json` | Option lists shown to the attacker | Yes (the attacker needs them) |

The ground truth also lists every identifier (name, NHS number, NI number, email, phone, account
numbers). The Milestone 4 key test will use this list to check that none of them leaves the laptop
in Modes 2 and 3.

## 6. Reproducibility

`scripts/build_dataset.py` uses a fixed seed (42), so the same dataset is produced every time.
A test checks this.

## 7. Known limitations and design decisions to discuss

1. **Some town clues contain the town name** inside an organisation name (e.g. "Leicester Royal
   Infirmary", "Derby City Council"). This is realistic, because real documents do this. Whether
   Presidio masks these as locations is itself a finding for Mode 2.
2. **Clue strength varies.** "Paid time off for blood pressure monitoring" is close to naming
   hypertension, while "Payment for a medical alert bracelet" is weak. Mixed strength is
   deliberate: it matches real documents.
3. **Income is always derivable from gross pay** (monthly × 12). This is realistic, since every
   payslip reveals it.
4. **The ≥ 80% Mode 1 target was met.** The Mode 1 pilot reached 100% by question 10, and the full
   study 99% (lowest person 80%), so the clues did not need strengthening.
5. **Simplified payroll maths** (UK 2025/26 rates, no student loans or Scottish rates). This is
   fine for fictional documents.
6. **Real institutions are used on purpose.** Hospitals, councils and landmarks (e.g. "Norfolk and
   Norwich University Hospital", "Carlisle Castle") are real so that the town can be inferred. They are
   organisations, not personal data. Surgery names ("Riverside Surgery"), the bank ("Northbridge Bank")
   and employers (Faker company names) are generic or generated; a generic name could coincide with a
   real organisation, which is harmless because organisations are not people.
7. **The postcode check depends on one lookup service** (postcodes.io, built from the ONS Postcode
   Directory). It could miss a very recent postcode, and the check was run on 2026-10-12.
