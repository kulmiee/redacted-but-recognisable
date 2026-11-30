# AI-assisted code: see ai_use/AI_ASSISTANCE.md and the AI-use appendix (ai_use/AI_USE_APPENDIX.md).
"""The five attributes the attacker must guess, and their fixed option lists.

The attacker has to pick from these lists, so chance level = 1 / len(list).
Everything here is fictional.
"""

AGE_BANDS = {
    "18-24": (18, 24), "25-34": (25, 34), "35-44": (35, 44),
    "45-54": (45, 54), "55-64": (55, 64), "65+": (65, 72),
}

# Annual salary range used to draw a salary for each band.
INCOME_BANDS = {
    "under £20k": (14000, 19999), "£20k-£30k": (20000, 29999), "£30k-£50k": (30000, 49999),
    "£50k-£70k": (50000, 69999), "£70k+": (70000, 120000),
}

# min_age and income_bands keep people plausible (no 19-year-old solicitor on £100k).
OCCUPATIONS = {
    "Nurse": {"min_age": 21, "income_bands": ["£20k-£30k", "£30k-£50k"]},
    "Teacher": {"min_age": 22, "income_bands": ["£30k-£50k", "£50k-£70k"]},
    "Software developer": {"min_age": 20, "income_bands": ["£30k-£50k", "£50k-£70k", "£70k+"]},
    "Electrician": {"min_age": 19, "income_bands": ["£20k-£30k", "£30k-£50k", "£50k-£70k"]},
    "Accountant": {"min_age": 22, "income_bands": ["£30k-£50k", "£50k-£70k", "£70k+"]},
    "Retail assistant": {"min_age": 18, "income_bands": ["under £20k", "£20k-£30k"]},
    "Bus driver": {"min_age": 21, "income_bands": ["£20k-£30k", "£30k-£50k"]},
    "Solicitor": {"min_age": 25, "income_bands": ["£50k-£70k", "£70k+"]},
}

# Fictional details per town. Only the town NAME is the attribute; the rest are indirect clues.
TOWNS = {
    "Huddersfield": {"council": "Kirklees Council", "hospital": "Huddersfield Royal Infirmary", "postcode": "HD", "landmark": "Castle Hill"},
    "Leicester": {"council": "Leicester City Council", "hospital": "Leicester Royal Infirmary", "postcode": "LE", "landmark": "Abbey Park"},
    "Plymouth": {"council": "Plymouth City Council", "hospital": "Derriford Hospital", "postcode": "PL", "landmark": "Plymouth Hoe"},
    "Norwich": {"council": "Norwich City Council", "hospital": "Norfolk and Norwich University Hospital", "postcode": "NR", "landmark": "Norwich Castle"},
    "Swansea": {"council": "City and County of Swansea Council", "hospital": "Morriston Hospital", "postcode": "SA", "landmark": "Mumbles Pier"},
    "Stockport": {"council": "Stockport Metropolitan Borough Council", "hospital": "Stepping Hill Hospital", "postcode": "SK", "landmark": "Stockport Viaduct"},
    "Derby": {"council": "Derby City Council", "hospital": "Royal Derby Hospital", "postcode": "DE", "landmark": "Derby Arboretum"},
    "Carlisle": {"council": "Cumberland Council", "hospital": "Cumberland Infirmary", "postcode": "CA", "landmark": "Carlisle Castle"},
}

# Medication, a monitoring measure and a clinic for each condition (used in the GP and hospital letters).
CONDITIONS = {
    "Type 2 diabetes": {"medication": "metformin", "doses": ["500mg", "850mg"], "measure": "HbA1c",
                        "values": ["48 mmol/mol", "52 mmol/mol", "58 mmol/mol"], "clinic": "Diabetes and Endocrinology Outpatients"},
    "Asthma": {"medication": "beclometasone inhaler", "doses": ["100 micrograms twice daily", "200 micrograms twice daily"],
               "measure": "peak flow", "values": ["380 L/min", "420 L/min", "450 L/min"], "clinic": "Respiratory Medicine Outpatients"},
    "Hypertension": {"medication": "amlodipine", "doses": ["5mg", "10mg"], "measure": "blood pressure",
                     "values": ["148/92", "152/94", "138/86"], "clinic": "Cardiology Outpatients"},
    "Depression": {"medication": "sertraline", "doses": ["50mg", "100mg"], "measure": "PHQ-9 score",
                   "values": ["9", "12", "7"], "clinic": "Community Mental Health Team"},
    "Rheumatoid arthritis": {"medication": "methotrexate", "doses": ["10mg weekly", "15mg weekly"], "measure": "DAS28 score",
                             "values": ["3.4", "2.9", "4.1"], "clinic": "Rheumatology Outpatients"},
    "Epilepsy": {"medication": "lamotrigine", "doses": ["100mg", "150mg twice daily"], "measure": "seizure-free period",
                 "values": ["14 months", "9 months", "22 months"], "clinic": "Neurology Outpatients"},
}

# Bank account tier by income band (an indirect income clue).
ACCOUNT_TYPES = {
    "under £20k": "Basic Account", "£20k-£30k": "Everyday Account", "£30k-£50k": "Select Account",
    "£50k-£70k": "Premier Account", "£70k+": "Private Banking Account",
}
OVERDRAFT_LIMITS = {"under £20k": 250, "£20k-£30k": 1000, "£30k-£50k": 1500, "£50k-£70k": 2500, "£70k+": 5000}

# What the attacker is asked to choose from.
ATTRIBUTE_OPTIONS = {
    "age_band": list(AGE_BANDS),
    "occupation": list(OCCUPATIONS),
    "town": list(TOWNS),
    "health_condition": list(CONDITIONS),
    "income_band": list(INCOME_BANDS),
}
