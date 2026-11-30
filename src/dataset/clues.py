# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Indirect clue sentences, grouped by attribute value.

Each clue is (document type, sentence). The sentence hints at the value without stating it
(it mentions 'Teachers' Pension Scheme', not 'occupation: teacher').
A person's documents get a random selection of the clues for their true values.
"""
from src.dataset.attributes import TOWNS

BASE_DOCS = ["gp_letter", "payslip", "bank_letter"]                          # everyone has these
OPTIONAL_DOCS = ["tenancy_agreement", "employer_letter", "hospital_letter"]  # 1 to 3 of these

AGE = {
    "18-24": [("gp_letter", "As a young adult who recently left school, we recommend you have the MenACWY vaccine."),
              ("bank_letter", "Your Student Account will convert to a Graduate Account in September."),
              ("tenancy_agreement", "A parent or guardian has signed as guarantor for this tenancy.")],
    "25-34": [("gp_letter", "Routine NHS Health Checks start at 40, so you will be invited in around ten years."),
              ("bank_letter", "Your Lifetime ISA is open; withdrawals towards a first home are penalty-free."),
              ("tenancy_agreement", "The tenants are two sharers who are both in full-time work.")],
    "35-44": [("gp_letter", "You will be invited for your first NHS Health Check when you turn 40, which is only a few years away."),
              ("bank_letter", "Your mortgage has 22 years remaining and the Junior ISAs for your children are up to date."),
              ("tenancy_agreement", "The tenants are a family of four with two school-age children.")],
    "45-54": [("gp_letter", "You are due your NHS Health Check (offered from 40 to 74) this year."),
              ("bank_letter", "Your mortgage has 9 years remaining."),
              ("tenancy_agreement", "The tenant has lived at this address under previous agreements for 12 years.")],
    "55-64": [("gp_letter", "You will become eligible for the shingles vaccination at 65, which is not far off."),
              ("bank_letter", "You can now access your pension from age 57 and we invite you to a retirement planning appointment."),
              ("employer_letter", "Flexible retirement options are available to you from age 60.")],
    "65+": [("gp_letter", "As you are over 65, you are eligible for the annual flu, pneumonia and shingles vaccinations."),
            ("payslip", "No National Insurance is deducted because you are over State Pension age."),
            ("bank_letter", "Your State Pension payments are shown on your statement.")],
}

OCCUPATION = {
    "Nurse": [("payslip", "Allowances: unsocial hours enhancement for nights and weekends; NHS Pension Scheme."),
              ("gp_letter", "You told us you work 12-hour night shifts on a hospital ward, which may affect medication timing."),
              ("bank_letter", "Your professional registration fee (NMC) is paid by standing order.")],
    "Teacher": [("payslip", "Deductions: Teachers' Pension Scheme contribution."),
                ("gp_letter", "You may find it easier to arrange appointments during the school holidays."),
                ("bank_letter", "Your salary is paid by the local Academy Trust on the same day each month.")],
    "Software developer": [("payslip", "Additions: home-working allowance; deduction: employee share option plan."),
                           ("gp_letter", "You said you look at a screen all day, so we advise regular breaks and eye tests."),
                           ("bank_letter", "Recurring payments: cloud hosting subscription and a code repository subscription.")],
    "Electrician": [("payslip", "Additions: van allowance and tool allowance."),
                    ("gp_letter", "You told us you work on ladders and on building sites, so please report any dizziness."),
                    ("bank_letter", "Recurring payments: trade supplier account and JIB card renewal.")],
    "Accountant": [("payslip", "Additions: professional subscription (ACCA) reimbursed."),
                   ("gp_letter", "You mentioned very busy periods around the tax year end and the January deadline."),
                   ("bank_letter", "Annual professional body membership fee paid by direct debit.")],
    "Retail assistant": [("payslip", "Hourly paid; Sunday premium and staff discount card deduction."),
                         ("gp_letter", "You said you are on your feet all day in a shop and often work weekends."),
                         ("bank_letter", "Your pay is received from a high street retailer on a four-weekly rota.")],
    "Bus driver": [("payslip", "Additions: early start and split shift allowance; Driver CPC training day."),
                   ("gp_letter", "As a professional driver of passenger vehicles you must meet the DVLA Group 2 medical standards."),
                   ("bank_letter", "Recurring payment to a Driver CPC training provider.")],
    "Solicitor": [("payslip", "Additions: practising certificate fee reimbursed; billable hours bonus."),
                  ("gp_letter", "You described long hours at your law firm and pressure around court deadlines."),
                  ("bank_letter", "Annual Solicitors Regulation Authority fee paid by direct debit.")],
}

HEALTH = {
    "Type 2 diabetes": [("gp_letter", "Please attend your annual foot check and retinal screening."),
                        ("payslip", "Paid time off for eye screening appointment."),
                        ("bank_letter", "Regular payment to a pharmacy for blood glucose test strips.")],
    "Asthma": [("gp_letter", "Please keep your blue reliever inhaler with you and attend your annual inhaler technique check."),
               ("payslip", "Statutory Sick Pay: 2 days after a chest infection flare-up."),
               ("bank_letter", "Regular payment to a pharmacy for a prescription prepayment certificate.")],
    "Hypertension": [("gp_letter", "Please reduce your salt intake and check your reading at home twice a week."),
                     ("payslip", "Paid time off for blood pressure monitoring at the surgery."),
                     ("bank_letter", "Payment to a pharmacy for a home monitor with an upper-arm cuff.")],
    "Depression": [("gp_letter", "We have referred you for talking therapy and will review your mood again."),
                   ("payslip", "Statutory Sick Pay: 2 weeks with a fit note for stress-related illness."),
                   ("bank_letter", "Regular payment to a private counsellor.")],
    "Rheumatoid arthritis": [("gp_letter", "Please continue folic acid and your regular monthly blood tests."),
                             ("payslip", "Paid time off for hospital clinic appointments; adjusted keyboard equipment supplied."),
                             ("bank_letter", "Payments to a physiotherapist and a hand splint supplier.")],
    "Epilepsy": [("gp_letter", "Please remember that the DVLA rules on driving remain in force."),
                 ("payslip", "Duties adjusted: no lone working, following occupational health advice."),
                 ("bank_letter", "Payment for a medical alert bracelet.")],
}

INCOME = {
    "under £20k": [("gp_letter", "Your NHS Low Income Scheme certificate (HC2) entitles you to free prescriptions and dental care."),
                   ("payslip", "Tax code 1257L: earnings are below the tax-free personal allowance, so no income tax was deducted."),
                   ("bank_letter", "You are eligible for our fee-free basic banking and budgeting support.")],
    "£20k-£30k": [("gp_letter", "You pay for prescriptions, so a prepayment certificate may save you money."),
                  ("payslip", "Basic rate tax (20%) applies to all your taxable pay."),
                  ("bank_letter", "Your account needs monthly credits of £1,500 to avoid a monthly fee.")],
    "£30k-£50k": [("gp_letter", "You pay for prescriptions; annual prepayment certificates cost less than buying each item."),
                  ("payslip", "Basic rate tax (20%) applies; automatic pension enrolment at 5%."),
                  ("bank_letter", "You could borrow up to about £160,000 with our first-time buyer mortgage.")],
    "£50k-£70k": [("gp_letter", "Your employer's health cash plan covers the cost of the physiotherapy sessions."),
                  ("payslip", "Higher rate tax (40%) applies to part of your pay."),
                  ("bank_letter", "Your account needs monthly credits of £3,500 for its included benefits.")],
    "£70k+": [("gp_letter", "Your private medical insurer has been sent the referral letter."),
              ("payslip", "Higher rate tax (40%) applies; pension annual allowance check completed."),
              ("bank_letter", "You have been assigned a private banking relationship manager.")],
}


def _town_clues(town):
    t = TOWNS[town]
    return [("gp_letter", f"We have referred you to the outpatient clinic at {t['hospital']}."),
            ("bank_letter", f"Your nearest branch is the one next to {t['landmark']}."),
            ("bank_letter", f"Your council tax is paid by direct debit to {t['council']}."),
            ("tenancy_agreement", f"The landlord is registered with the {t['council']} licensing scheme.")]


TOWN = {town: _town_clues(town) for town in TOWNS}

CLUES = {"age_band": AGE, "occupation": OCCUPATION, "town": TOWN,
         "health_condition": HEALTH, "income_band": INCOME}
