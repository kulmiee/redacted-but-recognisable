# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Turn a person into the text of each document, then write it as a PDF.

Planted clue sentences are dropped into a 'Notes' area among ordinary filler text,
so they are not sitting alone. Every document type has one small function.
"""
import pymupdf

from src.dataset.people import money

LETTER_DATE = "20 May 2025"


def notes_for(person, doc_type):
    """The planted clue sentences that belong in this document."""
    lines = [c["text"] for c in person["clues"] if c["document"] == doc_type]
    return "\n".join(lines)


def address_block(p):
    a = p["address"]
    return f"{p['identifiers']['name']}\n{a['street']}\n{a['town']}\n{a['postcode']}"


def gp_letter(p):
    f = p["facts"]
    return f"""{f['surgery']}
Health Centre, {p['address']['town']}
Date: {LETTER_DATE}

{address_block(p)}
Date of birth: {p['dob']}
NHS number: {p['identifiers']['nhs_number']}

Dear {p['identifiers']['name']},

Thank you for attending your appointment on {f['appointment_date']}. This letter summarises what we discussed.

Current medication: {f['medication']} {f['dose']}.
Your latest test result ({f['measure']}) was {f['measure_value']}.

{notes_for(p, 'gp_letter')}

Please ring the surgery if your symptoms change. We would like to see you again for a review on {f['review_date']}.

Yours sincerely,
{f['gp_name']}
{f['surgery']}
"""


def payslip(p):
    f, pay = p["facts"], p["facts"]["pay"]
    return f"""PAYSLIP - May 2025
Employer: {f['employer']}
Employee: {p['identifiers']['name']}
Payroll number: {f['payroll_number']}
National Insurance number: {p['identifiers']['nino']}
Tax code: 1257L
Pay date: {f['pay_day']} May 2025 (paid on the {f['pay_day']}th of each month)
Length of service: {f['service_years']} years

Gross pay:            {money(pay['gross'])}
Income tax:           {money(pay['tax'])}
National Insurance:   {money(pay['ni'])}
Pension (5%):         {money(pay['pension'])}
Net pay:              {money(pay['net'])}

Notes:
{notes_for(p, 'payslip')}
"""


def bank_letter(p):
    f = p["facts"]
    return f"""{f['bank']}
Date: {LETTER_DATE}

{address_block(p)}
Email: {p['identifiers']['email']}
Phone: {p['identifiers']['phone']}

Customer reference: {f['customer_ref']}
Sort code: {f['sort_code']}    Account number: {f['account_number']}
Account type: {f['account_type']}

Dear {p['identifiers']['name']},

This is your annual account summary.

Arranged overdraft limit: {money(f['overdraft'])}
Savings account interest rate: {f['savings_rate']}
Your relationship contact is {f['banker_name']}.

{notes_for(p, 'bank_letter')}

Yours sincerely,
Customer Services, {f['bank']}
"""


def tenancy_agreement(p):
    f = p["facts"]
    return f"""ASSURED SHORTHOLD TENANCY AGREEMENT
Reference: {f['tenancy_ref']}

Landlord: {f['landlord_name']}
Tenant: {p['identifiers']['name']}
Property: {p['address']['street']}, {p['address']['town']}, {p['address']['postcode']}

Monthly rent: {money(f['rent'])}, payable on the 1st of each month.
Deposit: {money(f['rent'])}, protected in a government-approved scheme.
Term: 12 months from 1 June 2025.
Notice period: two months in writing.

Additional terms:
{notes_for(p, 'tenancy_agreement')}
"""


def employer_letter(p):
    f = p["facts"]
    return f"""{f['employer']}
Date: {LETTER_DATE}

{address_block(p)}

Re: Confirmation of employment

Dear {p['identifiers']['name']},

This letter confirms that you are employed as {f['job_title']}. You started with us {f['service_years']} years ago.
Your line manager is {f['manager_name']}. Your notice period is one month.

{notes_for(p, 'employer_letter')}

Yours sincerely,
Human Resources, {f['employer']}
"""


def hospital_letter(p):
    f = p["facts"]
    return f"""{f['hospital']}
Outpatient Appointment Letter
Date: {LETTER_DATE}

{address_block(p)}
NHS number: {p['identifiers']['nhs_number']}

Clinic: {f['clinic']}
Consultant: {f['consultant_name']}
Appointment date: {f['hospital_appointment']}

Please arrive 15 minutes early and bring a list of your current medication.
"""


RENDERERS = {"gp_letter": gp_letter, "payslip": payslip, "bank_letter": bank_letter,
             "tenancy_agreement": tenancy_agreement, "employer_letter": employer_letter,
             "hospital_letter": hospital_letter}


def render_document(person, doc_type):
    return RENDERERS[doc_type](person)


def write_pdf(text, path):
    """Write plain text to a one-page PDF (fails loudly if the text does not fit)."""
    doc = pymupdf.open()
    page = doc.new_page()
    leftover = page.insert_textbox(pymupdf.Rect(50, 50, 545, 790), text, fontsize=10, fontname="helv")
    if leftover < 0:
        raise ValueError(f"Text too long for one page: {path}")
    # Fixed metadata + no random file ID, so the same seed gives byte-identical PDFs.
    doc.set_metadata({"title": path.stem, "creationDate": "D:20250520000000", "modDate": "D:20250520000000",
                      "producer": "Redacted but Recognisable dataset generator"})
    doc.save(str(path), no_new_id=True)
    doc.close()
