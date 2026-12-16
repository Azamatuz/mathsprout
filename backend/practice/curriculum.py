"""Official curriculum outcome codes, by province, for the skills we've checked.

The catalogue itself (practice/skills.py) is sorted by grade and topic, K to 8, and says
nothing about any province: the topics follow what Canadian classrooms teach, though a
topic can come a grade earlier or later in a given province. A province's outcome codes
are shown only where they're listed here.

Adding a province: only after checking EACH code against that province's official
curriculum page (record the page in "source_url" and the date you read it). Manitoba is
the easiest next one: like Saskatchewan, Alberta (2016 program) and the territories, its
K-9 math comes from the Western and Northern Canadian Protocol (WNCP), so its Grade 7
outcomes match Saskatchewan's under different codes (e.g. 7.N.6, 7.SS.1, 7.SP.1). Don't
copy codes across provinces without checking them.

This is OUR alignment (a skill practises part of what the outcome asks), not an
endorsement by any Ministry: say "aligned to", never "approved by".

Saskatchewan (Mathematics 7), read Dec 15, 2026. Only clear matches are listed. Left out
on purpose, because Saskatchewan teaches them after Grade 7: multiplying and dividing
integers (g7.int.muldiv), two-step equations with negative numbers (g7.eq.twostep) and
operations on negative fractions (g7.rational.ops). One-step equations (g7.eq.onestep)
are not labelled P7.3/P7.4 either: half of them are ax = b or x ÷ a = b with negatives,
which needs integer multiplication and division. Don't add a code here without checking
its statement at the source.
"""
from __future__ import annotations

OUTCOMES: dict[str, dict] = {
    "SK": {
        "name": "Saskatchewan",
        "source_url": "https://curriculum.gov.sk.ca/CurriculumOutcomeContent?id=151",
        # The four strands of Saskatchewan Mathematics 7, by code prefix.
        "strands": {
            "N": "Number",
            "P": "Patterns and Relations",
            "SS": "Shape and Space",
            "SP": "Statistics and Probability",
        },
        # Outcome statements, shortened for a label (the full text is at source_url).
        "outcomes": {
            "N7.2": "Decimals: add, subtract, multiply, divide; order of operations",
            "N7.3": "Fractions, mixed numbers and decimals",
            "N7.4": "Percents from 1% to 100%",
            "N7.5": "Add and subtract positive fractions and mixed numbers",
            "N7.6": "Add and subtract integers",
            "P7.1": "Patterns, graphs and linear relations",
            "SS7.1": "Circles: circumference and central angles",
            "SP7.1": "Mean, median, mode and range",
        },
        # skill id -> Grade 7 outcome code
        "skills": {
            "g5.dec.addsub": "N7.2",
            "g5.dec.mul": "N7.2",
            "g7.frac.to.dec": "N7.3",
            "g6.percent.of": "N7.4",
            "g5.frac.addsub.unlike": "N7.5",
            "g7.int.addsub": "N7.6",
            "g7.linear.table": "P7.1",
            "g7.circles": "SS7.1",
            "g7.stats.central": "SP7.1",
        },
    },
}


def strand_of(province: str, code: str) -> str:
    prefix = code.split("7.")[0]
    return OUTCOMES[province]["strands"][prefix]


def label(province: str, skill_id: str) -> dict | None:
    """{'code': 'N7.6', 'strand': 'Number', 'outcome': '...'} or None."""
    data = OUTCOMES.get(province)
    code = data and data["skills"].get(skill_id)
    if not code:
        return None
    return {"code": code, "strand": strand_of(province, code), "outcome": data["outcomes"][code]}


def outcomes_for(skill_id: str) -> dict:
    """Every checked province's label for a skill: {'SK': {...}}, or {} when there's none."""
    return {prov: lab for prov in OUTCOMES if (lab := label(prov, skill_id))}
