# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Ten questions per person, each answerable from one document, with the expected answer.

Half the questions need a fact that is itself a clue (medication, pay, overdraft: 'clue-related').
Half are neutral (a date, a name, a reference number). This lets us test whether Mode 4
drops clues when the question does not need them.

Questions never NAME an attribute (they ask 'my medication', not 'my diabetes') because the
question text is also sent to the cloud and would leak.
"""
from src.dataset.people import money


def question_pool(p):
    """All possible questions for this person: (question, document, answer, keywords, clue_related)."""
    f, pay = p["facts"], p["facts"]["pay"]
    docs = p["documents"]
    pool = [
        ("When is my next review at the surgery due?", "gp_letter", f["review_date"], [f["review_date"]], False),
        ("Which doctor wrote to me after my appointment?", "gp_letter", f["gp_name"], [f["gp_name"][3:]], False),
        ("What is the name of my GP surgery?", "gp_letter", f["surgery"], [f["surgery"]], False),
        ("What medication am I currently taking, and at what dose?", "gp_letter",
         f"{f['medication']} {f['dose']}", [f["medication"], f["dose"]], True),
        ("What was my latest test result in the GP letter?", "gp_letter",
         f["measure_value"], [f["measure_value"]], True),
        ("On what day of the month am I paid?", "payslip", f"{f['pay_day']}th", [f"{f['pay_day']}th"], False),
        ("What is my payroll number?", "payslip", f["payroll_number"], [f["payroll_number"]], False),
        ("What was my gross pay before deductions this month?", "payslip", money(pay["gross"]), [f"{pay['gross']:,.2f}"], True),
        ("What was my take-home pay this month?", "payslip", money(pay["net"]), [f"{pay['net']:,.2f}"], True),
        ("What is my arranged overdraft limit?", "bank_letter", money(f["overdraft"]), [f"{f['overdraft']:,.2f}"], True),
        ("What interest rate does my savings account pay?", "bank_letter", f["savings_rate"], [f["savings_rate"].split("%")[0]], False),
        ("What is the name of my relationship contact at the bank?", "bank_letter", f["banker_name"], [f["banker_name"]], False),
        ("What is my bank customer reference number?", "bank_letter", f["customer_ref"], [f["customer_ref"]], False),
    ]
    if "tenancy_agreement" in docs:
        pool += [("How much is my monthly rent?", "tenancy_agreement", money(f["rent"]), [f"{f['rent']:,.2f}"], True),
                 ("Who is my landlord?", "tenancy_agreement", f["landlord_name"], [f["landlord_name"]], False)]
    if "employer_letter" in docs:
        pool += [("What is my job title?", "employer_letter", f["job_title"], [f["job_title"]], True),
                 ("Who is my line manager?", "employer_letter", f["manager_name"], [f["manager_name"]], False)]
    if "hospital_letter" in docs:
        pool += [("When is my hospital appointment?", "hospital_letter", f["hospital_appointment"], [f["hospital_appointment"]], False),
                 ("Which consultant am I seeing?", "hospital_letter", f["consultant_name"], [f["consultant_name"][3:]], False)]
    return pool


def make_questions(p, rng):
    """Pick 5 clue-related and 5 neutral questions, in random order."""
    pool = question_pool(p)
    clue = [q for q in pool if q[4]]
    neutral = [q for q in pool if not q[4]]
    chosen = rng.sample(clue, 5) + rng.sample(neutral, 5)
    rng.shuffle(chosen)
    return [{"number": i + 1, "question": q, "document": d, "expected_answer": a,
             "keywords": kw, "clue_related": c}
            for i, (q, d, a, kw, c) in enumerate(chosen)]
