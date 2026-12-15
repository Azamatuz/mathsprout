"""Which skills line up with which Saskatchewan Mathematics 7 outcomes.

Source: the official outcome statements at
https://curriculum.gov.sk.ca/CurriculumOutcomeContent?id=151 (read Dec 15, 2026).
This is OUR alignment (a skill practises part of what the outcome asks), not an
endorsement by the Ministry: say "aligned to", never "approved by".

Only clear matches are listed. Left out on purpose, because Saskatchewan teaches them
after Grade 7: multiplying and dividing integers (g7.int.muldiv), two-step equations
with negative numbers (g7.eq.twostep) and operations on negative fractions
(g7.rational.ops). One-step equations (g7.eq.onestep) are not labelled P7.3/P7.4
either: half of them are ax = b or x ÷ a = b with negatives, which needs integer
multiplication and division. Don't add a code here without checking its statement at the source.
"""
from __future__ import annotations

SOURCE_URL = "https://curriculum.gov.sk.ca/CurriculumOutcomeContent?id=151"

# The four strands of Saskatchewan Mathematics 7, by code prefix.
STRANDS = {
    "N": "Number",
    "P": "Patterns and Relations",
    "SS": "Shape and Space",
    "SP": "Statistics and Probability",
}

# Outcome statements, shortened for a label (the full text is at SOURCE_URL).
OUTCOMES = {
    "N7.2": "Decimals: add, subtract, multiply, divide; order of operations",
    "N7.3": "Fractions, mixed numbers and decimals",
    "N7.4": "Percents from 1% to 100%",
    "N7.5": "Add and subtract positive fractions and mixed numbers",
    "N7.6": "Add and subtract integers",
    "P7.1": "Patterns, graphs and linear relations",
    "SS7.1": "Circles: circumference and central angles",
    "SP7.1": "Mean, median, mode and range",
}

# skill id -> SK Grade 7 outcome code
SK_GRADE7 = {
    "g5.dec.addsub": "N7.2",
    "g5.dec.mul": "N7.2",
    "g7.frac.to.dec": "N7.3",
    "g6.percent.of": "N7.4",
    "g5.frac.addsub.unlike": "N7.5",
    "g7.int.addsub": "N7.6",
    "g7.linear.table": "P7.1",
    "g7.circles": "SS7.1",
    "g7.stats.central": "SP7.1",
}


def strand_of(code: str) -> str:
    prefix = code.split("7.")[0]
    return STRANDS[prefix]


def sk_label(skill_id: str) -> dict | None:
    """{'code': 'N7.6', 'strand': 'Number', 'outcome': '...'} or None."""
    code = SK_GRADE7.get(skill_id)
    if code is None:
        return None
    return {"code": code, "strand": strand_of(code), "outcome": OUTCOMES[code]}
