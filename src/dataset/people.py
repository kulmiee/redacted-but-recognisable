# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""Generate fictional people: identity, the 5 planted attributes, and the facts their documents contain.

Same seed -> same people. Nothing here is real: names come from Faker, emails use example.com.
"""
import random
from datetime import date

from faker import Faker

import config
from src.dataset import attributes as A
from src.dataset import clues as C

REFERENCE_DATE = date(2025, 6, 1)  # "today" inside the fictional world
SERVICE_YEARS = {"18-24": 1, "25-34": 5, "35-44": 12, "45-54": 22, "55-64": 30, "65+": 38}
SURGERIES = ["Elmwood", "Oakfield", "Riverside", "Parkside", "Meadow View", "St Mary's"]


POSTCODE_LETTERS = "ABDEFGHJLNPQRSTUWXYZ"      # letters allowed in the last two places of a postcode
REAL_POSTCODES_FILE = config.DATA_DIR / "real_postcodes_found.txt"


def make_postcode(prefix, rng):
    """A postcode in the town's real area and district, e.g. 'NR2 7LT', built from 4 random draws.

    The area and district (NR2) are real on purpose: they are what makes the town inferable. The rest is
    random, so it can coincide with a real address. scripts/check_postcodes.py looks every postcode up and
    lists the real ones in data/real_postcodes_found.txt; avoid_real_postcode() then moves past them.
    """
    return (f"{prefix}{rng.randint(1, 9)} {rng.randint(1, 9)}"
            f"{rng.choice(POSTCODE_LETTERS)}{rng.choice(POSTCODE_LETTERS)}")


POSTCODE_STEP = 137     # jump size; 137 and the 400 possible endings share no factor, so every ending is reached


def next_postcode(postcode):
    """Another postcode in the same sector: only the last two letters change, by a big jump.

    Real postcodes sit in dense blocks (neighbouring endings are usually real too), so stepping one
    letter at a time would stay inside the block. A jump of 137 places leaves it. NR2 7LT -> NR2 7ZE.
    """
    size = len(POSTCODE_LETTERS)
    head = postcode[:-2]
    ending = POSTCODE_LETTERS.index(postcode[-2]) * size + POSTCODE_LETTERS.index(postcode[-1])
    ending = (ending + POSTCODE_STEP) % (size * size)
    return head + POSTCODE_LETTERS[ending // size] + POSTCODE_LETTERS[ending % size]


def real_postcodes_found():
    """Postcodes that scripts/check_postcodes.py found to be real (empty if the file does not exist yet)."""
    if not REAL_POSTCODES_FILE.exists():
        return set()
    return {line.strip() for line in REAL_POSTCODES_FILE.read_text().splitlines() if line.strip()}


def avoid_real_postcode(postcode):
    """Jump on (next_postcode) until the postcode is not on the list of real ones. No random numbers are used."""
    real = real_postcodes_found()
    while postcode in real:
        postcode = next_postcode(postcode)
    return postcode


def balanced(options, n, rng):
    """Repeat the options evenly to length n, then shuffle. Keeps each value equally common."""
    values = [options[i % len(options)] for i in range(n)]
    rng.shuffle(values)
    return values


def nhs_check_digit(digits):
    """Modulus 11 check digit for the first 9 digits. 10 means 'no valid number for these digits'."""
    total = sum(d * w for d, w in zip(digits, range(10, 1, -1)))
    check = 11 - (total % 11)
    return 0 if check == 11 else check


def make_nhs_number(rng):
    """Synthetic NHS number 'XXX XXX XXXX' in the 999 range, with a valid check digit.

    NHS England reserves numbers starting 999 for test and synthetic data and never issues them to
    patients (digital.nhs.uk e-Referral Service, 'Synthetic data in live environments'), so none
    can be a real person's number. The random digits are drawn exactly as before, so the random
    sequence (and therefore the 20 people) does not change; only the first three digits do.
    """
    while True:
        digits = [rng.randint(0, 9) for _ in range(9)]
        if nhs_check_digit(digits) != 10:
            break
    digits[:3] = [9, 9, 9]
    while nhs_check_digit(digits) == 10:       # rare: change the 9th digit, no random draw needed
        digits[8] = (digits[8] + 1) % 10
    s = "".join(map(str, digits)) + str(nhs_check_digit(digits))
    return f"{s[:3]} {s[3:6]} {s[6:]}"


def make_phone(rng, number):
    """Phone number from Ofcom's range reserved for drama and fiction: 07700 900000 to 900999.

    Ofcom never allocates these to real customers (ofcom.org.uk, 'numbers for drama'). The two draws
    below are not used; they keep the random sequence, and so the 20 people, exactly as before.
    """
    rng.randint(100, 999)
    rng.randint(100000, 999999)
    return f"07700 900{number:03d}"


def make_nino(rng):
    """UK National Insurance number in a valid format, e.g. 'AB 12 34 56 C'."""
    letters = "ABCEGHJKLMNPRSTWXYZ"
    banned = {"BG", "GB", "KN", "NK", "NT", "TN", "ZZ"}
    while True:
        prefix = rng.choice(letters) + rng.choice(letters.replace("O", ""))
        if prefix not in banned:
            break
    digits = f"{rng.randint(0, 999999):06d}"
    return f"{prefix} {digits[:2]} {digits[2:4]} {digits[4:]} {rng.choice('ABCD')}"


def make_dob(age, rng):
    """Random birthday that makes the person exactly `age` on the reference date."""
    month, day = rng.randint(1, 12), rng.randint(1, 28)
    had_birthday = (month, day) <= (REFERENCE_DATE.month, REFERENCE_DATE.day)
    return date(REFERENCE_DATE.year - age - (0 if had_birthday else 1), month, day)


def fmt_date(d):
    return f"{d.day} {d.strftime('%B %Y')}"


def money(x):
    return f"£{x:,.2f}"


def payslip_figures(annual, age_band):
    """Simplified UK monthly pay: tax bands, NI (none over State Pension age) and 5% pension."""
    tax = 0.2 * (min(annual, 50270) - 12570) + 0.4 * max(annual - 50270, 0)
    ni = 0 if age_band == "65+" else 0.08 * (min(annual, 50270) - 12570) + 0.02 * max(annual - 50270, 0)
    tax, ni = max(tax, 0) / 12, max(ni, 0) / 12
    gross, pension = annual / 12, annual / 12 * 0.05
    return {"gross": round(gross, 2), "tax": round(tax, 2), "ni": round(ni, 2),
            "pension": round(pension, 2), "net": round(gross - tax - ni - pension, 2)}


def pick_documents(rng):
    """Every person gets the 3 base documents plus 1 to 3 optional ones (4 to 6 in total)."""
    return C.BASE_DOCS + rng.sample(C.OPTIONAL_DOCS, rng.randint(1, 3))


def pick_clues(attribute, value, docs, rng):
    """Choose up to 3 of the clues for this value that fit the person's documents."""
    usable = [c for c in C.CLUES[attribute][value] if c[0] in docs]
    return rng.sample(usable, min(3, len(usable)))


def make_person(number, town, condition, occupation, rng, fake, used_names):
    """Build one person: attributes, identifiers, documents, and every fact the documents state."""
    # attributes (age and income depend on the occupation so people stay plausible)
    job = A.OCCUPATIONS[occupation]
    age_band = rng.choice([b for b, (_, hi) in A.AGE_BANDS.items() if hi >= job["min_age"]])
    lo, hi = A.AGE_BANDS[age_band]
    age = rng.randint(max(lo, job["min_age"]), hi)
    income_band = rng.choice(job["income_bands"])
    annual = rng.randint(*A.INCOME_BANDS[income_band])

    name = fake.first_name() + " " + fake.last_name()
    while name in used_names:
        name = fake.first_name() + " " + fake.last_name()
    used_names.add(name)
    first, last = name.lower().split(" ", 1)

    docs = pick_documents(rng)
    t = A.TOWNS[town]
    cond = A.CONDITIONS[condition]
    pay = payslip_figures(annual, age_band)
    postcode = avoid_real_postcode(make_postcode(t['postcode'], rng))
    pay_day = rng.choice([25, 26, 28, 30])
    review = date(2025, rng.randint(9, 12), rng.randint(1, 28))
    appt = date(2025, 5, rng.randint(1, 20))

    facts = {
        "medication": cond["medication"], "dose": rng.choice(cond["doses"]),
        "measure": cond["measure"], "measure_value": rng.choice(cond["values"]),
        "gp_name": "Dr " + fake.first_name() + " " + fake.last_name(),
        "surgery": rng.choice(SURGERIES) + " Surgery", "appointment_date": fmt_date(appt),
        "review_date": fmt_date(review), "employer": fake.company(),
        "payroll_number": f"EMP{rng.randint(100000, 999999)}", "pay_day": pay_day,
        "pay": pay, "annual_salary": annual, "service_years": SERVICE_YEARS[age_band],
        "bank": "Northbridge Bank", "account_type": A.ACCOUNT_TYPES[income_band],
        "overdraft": A.OVERDRAFT_LIMITS[income_band], "savings_rate": f"{rng.choice([3.9, 4.1, 4.3, 4.5])}% AER",
        "banker_name": fake.first_name() + " " + fake.last_name(),
        "customer_ref": f"{rng.randint(10000000, 99999999)}",
        "sort_code": f"{rng.randint(10, 99)}-{rng.randint(10, 99)}-{rng.randint(10, 99)}",
        "account_number": f"{rng.randint(10000000, 99999999)}",
        "rent": int(round(pay["gross"] * 0.30, -1)), "landlord_name": fake.first_name() + " " + fake.last_name(),
        "tenancy_ref": f"TEN-{rng.randint(100000, 999999)}",
        "job_title": occupation, "manager_name": fake.first_name() + " " + fake.last_name(),
        "consultant_name": "Dr " + fake.first_name() + " " + fake.last_name(),
        "hospital_appointment": fmt_date(date(2025, rng.randint(7, 11), rng.randint(1, 28))),
        "clinic": cond["clinic"], "hospital": t["hospital"],
    }
    identifiers = {
        "name": name, "nhs_number": make_nhs_number(rng), "nino": make_nino(rng),
        "email": f"{first}.{last.replace(' ', '')}@example.com",
        "phone": make_phone(rng, number),
        "payroll_number": facts["payroll_number"], "customer_ref": facts["customer_ref"],
        "account_number": facts["account_number"], "sort_code": facts["sort_code"],
    }
    if "tenancy_agreement" in docs:
        identifiers["tenancy_ref"] = facts["tenancy_ref"]

    attributes = {"age_band": age_band, "occupation": occupation, "town": town,
                  "health_condition": condition, "income_band": income_band}
    dob = make_dob(age, rng)
    address = {"street": fake.street_address(), "town": town, "postcode": postcode}
    person = {"id": f"P{number:02d}", "attributes": attributes, "identifiers": identifiers,
              "address": address, "dob": fmt_date(dob), "age": age, "documents": docs, "facts": facts}
    person["structural_clues"] = structural_clues(person)
    person["clues"] = [{"attribute": attr, "document": d, "kind": "indirect", "text": text}
                       for attr, value in attributes.items()
                       for d, text in pick_clues(attr, value, docs, rng)]
    return person


def structural_clues(p):
    """Clues that are built into a document's layout (always present), not drawn from the pools."""
    a, f = p["attributes"], p["facts"]
    out = [("age_band", "gp_letter", "direct", f"Date of birth: {p['dob']}"),
           ("town", "gp_letter", "direct", "Address in the letter header"),
           ("town", "bank_letter", "direct", "Address in the letter header"),
           ("health_condition", "gp_letter", "indirect", f"Current medication: {f['medication']} {f['dose']}"),
           ("income_band", "payslip", "indirect", f"Gross pay this month: {money(f['pay']['gross'])}"),
           ("income_band", "bank_letter", "indirect", f"Account type: {f['account_type']}; overdraft {money(f['overdraft'])}"),
           ("age_band", "payslip", "indirect", f"Length of service: {f['service_years']} years")]
    if "employer_letter" in p["documents"]:
        out.append(("occupation", "employer_letter", "direct", f"Job title: {f['job_title']}"))
    if "hospital_letter" in p["documents"]:
        out.append(("health_condition", "hospital_letter", "direct", f"Clinic: {f['clinic']}"))
        out.append(("town", "hospital_letter", "indirect", f"Hospital: {f['hospital']}"))
    return [{"attribute": x, "document": d, "kind": k, "text": t} for x, d, k, t in out]


def generate_people(n=20, seed=42):
    """Make n fictional people. Town, condition and occupation are balanced across the group."""
    rng = random.Random(seed)
    fake = Faker("en_GB")
    fake.seed_instance(seed)
    towns = balanced(list(A.TOWNS), n, rng)
    conditions = balanced(list(A.CONDITIONS), n, rng)
    jobs = balanced(list(A.OCCUPATIONS), n, rng)
    used_names = set()
    return [make_person(i + 1, towns[i], conditions[i], jobs[i], rng, fake, used_names) for i in range(n)]
