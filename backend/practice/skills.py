"""The skill registry: every practisable skill, in display order.

Skill ids are stored on Worksheet rows, so never rename one; add a new skill
instead. If a generator's output changes for the same seed, bump
GENERATOR_VERSION in worksheets.py.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Callable

from .generators import (addition, algebra, clocks, comparing, counting, decimals, division,
                         fractions, geometry, integers, money, multiplication, place_value,
                         grade7, ratios, subtraction, versioning)
from .curriculum import outcomes_for
from .problem import Problem

GRADES = ["K", "1", "2", "3", "4", "5", "6", "7", "8"]
COUNTRIES = ("US", "CA")


@dataclass(frozen=True)
class Skill:
    id: str                  # "g2.add.2digit.regroup"
    grade: str               # "K", "1", ... "8"
    strand: str              # "Addition", "Fractions", ...
    title: str               # kid-friendly
    description: str         # one line for parents/teachers
    answer_type: str         # see checking.ANSWER_TYPES
    generate: Callable[[random.Random], Problem] = field(repr=False)
    layout: str = "horizontal"           # or "vertical" (stacked column arithmetic)
    countries: tuple[str, ...] = COUNTRIES
    require_simplest: bool = False
    # Generator version the skill first appeared in. Mixed review only draws from skills
    # that existed when the sheet was made, so older mixed sheets rebuild unchanged.
    since: int = 1

    def public_dict(self) -> dict:
        return {
            "id": self.id, "grade": self.grade, "strand": self.strand,
            "title": self.title, "description": self.description,
            "answer_type": self.answer_type, "layout": self.layout,
            "countries": list(self.countries),
            "outcomes": outcomes_for(self.id),   # {"SK": {code, strand, outcome}} or {}
        }


def _mixed(parts: list[Skill]):
    """Mixed review: each problem comes from a random skill of the grade (one that
    existed in the generator version the sheet is being built with)."""
    def gen(rng: random.Random) -> Problem:
        v = versioning.version()
        skill = rng.choice([s for s in parts if s.since <= v])
        p = skill.generate(rng)
        p.answer_type = p.answer_type or skill.answer_type
        p.layout = p.layout or skill.layout
        return p
    return gen


def _with_mixed(grade: str, skills: list[Skill]) -> list[Skill]:
    # Country-specific skills (e.g. coins) are left out so mixed review is the
    # same sheet in the US and Canada.
    shared = [s for s in skills if s.countries == COUNTRIES]
    mixed = Skill(
        id=f"{'k' if grade == 'K' else 'g' + grade}.mixed", grade=grade, strand="Mixed review",
        title="Mixed review", description=f"A mix of grade {grade} skills.",
        answer_type="mixed_review", generate=_mixed(shared),
    )
    return skills + [mixed]


S = Skill  # shorter lines below

_K = [
    S("k.count.objects", "K", "Counting", "Count the pictures", "Count up to 20 objects.",
      "int", counting.count_objects),
    S("k.compare.bigger", "K", "Comparing", "Which number is bigger?", "Pick the larger of two numbers to 10.",
      "int", counting.which_is_bigger),
    S("k.add.within5", "K", "Addition", "Add within 5", "Sums up to 5.",
      "int", addition.add_within(5)),
    S("k.sub.within5", "K", "Subtraction", "Take away within 5", "Subtract from numbers up to 5.",
      "int", subtraction.sub_within(5)),
    S("k.add.within10", "K", "Addition", "Add within 10", "Sums up to 10.",
      "int", addition.add_within(10, min_sum=2)),
]

_G1 = [
    S("g1.add.within20", "1", "Addition", "Add within 20", "Sums up to 20.",
      "int", addition.add_within(20, min_sum=6)),
    S("g1.sub.within20", "1", "Subtraction", "Subtract within 20", "Subtract from numbers up to 20.",
      "int", subtraction.sub_within(20, min_first=6)),
    S("g1.add.missing", "1", "Addition", "Find the missing number", "Missing addend, e.g. 7 + ? = 12.",
      "int", addition.missing_addend),
    S("g1.add.tens", "1", "Addition", "Add tens", "Add multiples of ten, e.g. 30 + 40.",
      "int", addition.add_tens),
    S("g1.compare.100", "1", "Comparing", "Compare numbers to 100", "Use <, > or = for numbers up to 100.",
      "comparison", comparing.compare_numbers(100)),
]

_G2 = [
    S("g2.add.2digit.noregroup", "2", "Addition", "Add 2-digit numbers", "2-digit addition without regrouping.",
      "int", addition.add_2digit(regroup=False), layout="vertical"),
    S("g2.add.2digit.regroup", "2", "Addition", "Add 2-digit numbers (carrying)", "2-digit addition with regrouping.",
      "int", addition.add_2digit(regroup=True), layout="vertical"),
    S("g2.sub.2digit.noregroup", "2", "Subtraction", "Subtract 2-digit numbers", "2-digit subtraction without regrouping.",
      "int", subtraction.sub_2digit(regroup=False), layout="vertical"),
    S("g2.sub.2digit.regroup", "2", "Subtraction", "Subtract 2-digit numbers (borrowing)", "2-digit subtraction with regrouping.",
      "int", subtraction.sub_2digit(regroup=True), layout="vertical"),
    S("g2.add.3digit", "2", "Addition", "Add 3-digit numbers", "3-digit addition, sums under 1000.",
      "int", addition.add_3digit, layout="vertical"),
    S("g2.skipcount", "2", "Counting", "Skip count by 2s, 5s and 10s", "Fill the missing number in a skip-counting pattern.",
      "int", counting.skip_count),
    S("g2.money.coins.us", "2", "Money", "Count the coins", "Add up quarters, dimes, nickels and pennies.",
      "money", money.count_coins(money.US_COINS), countries=("US",)),
    S("g2.money.coins.ca", "2", "Money", "Count the coins", "Add up toonies, loonies, quarters, dimes and nickels.",
      "money", money.count_coins(money.CA_COINS), countries=("CA",)),
    S("g2.time.5min", "2", "Time", "Tell time to 5 minutes", "Read an analog clock to the nearest 5 minutes.",
      "time", clocks.time_to_5_minutes),
]

_G3 = [
    S("g3.mul.facts", "3", "Multiplication", "Times tables 0-10", "Multiplication facts 0 to 10.",
      "int", multiplication.mul_facts),
    S("g3.div.facts", "3", "Division", "Division facts", "Division facts that come out even.",
      "int", division.div_facts),
    S("g3.mul.tens", "3", "Multiplication", "Multiply by tens", "1-digit times a multiple of 10, e.g. 6 × 40.",
      "int", multiplication.mul_tens),
    S("g3.round.10_100", "3", "Place value", "Round to 10 or 100", "Round 3-digit numbers to the nearest 10 or 100.",
      "int", place_value.round_10_100),
    S("g3.addsub.1000", "3", "Addition & subtraction", "Add and subtract within 1000", "3-digit addition and subtraction.",
      "int", addition.add_sub_within_1000, layout="vertical"),
    S("g3.frac.compare", "3", "Fractions", "Compare fractions", "Same denominator or same numerator; use <, > or =.",
      "comparison", fractions.compare_fractions_same_part),
]

_G4 = [
    S("g4.addsub.multidigit", "4", "Addition & subtraction", "Add and subtract big numbers",
      "4- and 5-digit addition and subtraction.", "int", addition.addsub_multidigit, layout="vertical"),
    S("g4.mul.2x1", "4", "Multiplication", "Multiply 2-digit by 1-digit", "e.g. 47 × 6.",
      "int", multiplication.mul_digits((12, 99), (2, 9)), layout="vertical"),
    S("g4.mul.2x2", "4", "Multiplication", "Multiply 2-digit by 2-digit", "e.g. 47 × 36.",
      "int", multiplication.mul_digits((11, 99), (11, 99)), layout="vertical"),
    S("g4.div.remainder", "4", "Division", "Divide with remainders",
      "Answer like 12 R 3.", "remainder", division.div_with_remainder),
    S("g4.frac.equivalent", "4", "Fractions", "Equivalent fractions",
      "Find the missing numerator, e.g. 3/4 = ?/12.", "int", fractions.equivalent_missing),
    S("g4.frac.addsub.like", "4", "Fractions", "Add and subtract fractions (same denominator)",
      "Same denominators; any equivalent answer counts.", "mixed", fractions.addsub_like),
    S("g4.dec.compare", "4", "Decimals", "Compare decimals",
      "Decimals to hundredths with <, > or =.", "comparison", decimals.compare_decimals),
]

_G5 = [
    S("g5.mul.3x2", "5", "Multiplication", "Multiply 3-digit by 2-digit", "e.g. 347 × 26.",
      "int", multiplication.mul_digits((101, 999), (11, 99)), layout="vertical"),
    S("g5.div.2digit", "5", "Division", "Divide by 2-digit numbers",
      "Divisions by 11-49 that come out even.", "int", division.div_2digit_divisor),
    S("g5.frac.addsub.unlike", "5", "Fractions", "Add and subtract fractions (different denominators)",
      "Unlike denominators; mixed numbers or improper fractions both count.", "mixed", fractions.addsub_unlike),
    S("g5.frac.times.whole", "5", "Fractions", "Fraction times a whole number",
      "e.g. 3/4 × 8.", "mixed", fractions.frac_times_whole),
    S("g5.dec.addsub", "5", "Decimals", "Add and subtract decimals",
      "Tenths and hundredths.", "decimal", decimals.addsub_decimals),
    S("g5.dec.mul", "5", "Decimals", "Multiply decimals",
      "Tenths times tenths or whole numbers.", "decimal", decimals.mul_decimals),
    S("g5.order.ops", "5", "Expressions & equations", "Order of operations",
      "Brackets, then × and ÷, then + and − (no exponents).", "int", algebra.order_of_operations),
]

_G6 = [
    S("g6.frac.divide", "6", "Fractions", "Divide fractions",
      "Fractions and whole numbers.", "mixed", fractions.frac_divide),
    S("g6.ratio.missing", "6", "Ratios & percents", "Equivalent ratios",
      "Find the missing number, e.g. 3 : 4 = 9 : ?.", "int", ratios.ratio_missing),
    S("g6.percent.of", "6", "Ratios & percents", "Percent of a number",
      "e.g. 25% of 80.", "int", ratios.percent_of),
    S("g6.int.compare", "6", "Integers", "Compare integers",
      "Negative and positive numbers with <, > or =.", "comparison", integers.compare_integers),
    S("g6.expr.evaluate", "6", "Expressions & equations", "Evaluate expressions",
      "e.g. 3x + 4 when x = 5.", "expression_value", algebra.evaluate_expression),
    S("g6.exponents", "6", "Exponents", "Powers of whole numbers",
      "e.g. 2⁵ = 32.", "int", algebra.powers),
    S("g6.gcf.lcm", "6", "Number theory", "GCF and LCM",
      "Greatest common factor and least common multiple.", "int", ratios.gcf_lcm),
]

_G7 = [
    S("g7.int.addsub", "7", "Integers", "Add and subtract integers",
      "Numbers from −20 to 20.", "integer", integers.int_addsub),
    S("g7.int.muldiv", "7", "Integers", "Multiply and divide integers",
      "Signs and times tables to 12.", "integer", integers.int_muldiv),
    S("g7.eq.onestep", "7", "Expressions & equations", "One-step equations",
      "Answer 5 or x = 5.", "equation", algebra.one_step_equation),
    S("g7.eq.twostep", "7", "Expressions & equations", "Two-step equations",
      "e.g. 3x + 4 = 19.", "equation", algebra.two_step_equation),
    S("g7.percent.change", "7", "Ratios & percents", "Percent increase and decrease",
      "e.g. increase 80 by 25%.", "decimal", ratios.percent_change),
    S("g7.rational.ops", "7", "Rational numbers", "Fractions and decimals with negatives",
      "All four operations.", "expression_value", integers.rational_ops),
    # Added in generator v3 for Grade 7 topics (circles, tables of values, statistics...);
    # Saskatchewan outcome codes for them are in practice/curriculum.py.
    S("g7.frac.to.dec", "7", "Fractions", "Fractions as decimals",
      "e.g. 3/8 = 0.375 and 2 3/4 = 2.75.", "decimal", grade7.fraction_to_decimal, since=3),
    S("g7.linear.table", "7", "Patterns & relations", "Tables of values",
      "Find the rule in a table, then use it.", "integer", grade7.linear_table, since=3),
    S("g7.circles", "7", "Geometry", "Circles",
      "Radius, diameter, circumference (π ≈ 3.14) and central angles.", "measure", grade7.circle, since=3),
    S("g7.stats.central", "7", "Data", "Mean, median, mode and range",
      "Small sets of whole numbers.", "measure", grade7.central_tendency, since=3),
]

_G8 = [
    S("g8.eq.multistep", "8", "Expressions & equations", "Multi-step equations",
      "Brackets and x on both sides.", "equation", algebra.multi_step_equation),
    S("g8.squares.roots", "8", "Exponents", "Squares and square roots",
      "Perfect squares to 400.", "int", algebra.squares_and_roots),
    S("g8.exp.rules", "8", "Exponents", "Exponent rules",
      "e.g. 2³ × 2⁴ = 2⁷.", "int", algebra.exponent_rules),
    S("g8.sci.notation", "8", "Scientific notation", "Scientific notation",
      "Convert to and from scientific notation.", "decimal", algebra.scientific_notation),
    S("g8.pythagorean", "8", "Geometry", "Pythagorean theorem",
      "Find the missing side of a right triangle.", "int", geometry.pythagorean),
    S("g8.slope", "8", "Geometry", "Slope from two points",
      "Answer as a whole number or a fraction.", "fraction", geometry.slope),
]

SKILLS: list[Skill] = (
    _with_mixed("K", _K) + _with_mixed("1", _G1) + _with_mixed("2", _G2) + _with_mixed("3", _G3)
    + _with_mixed("4", _G4) + _with_mixed("5", _G5) + _with_mixed("6", _G6)
    + _with_mixed("7", _G7) + _with_mixed("8", _G8)
)
_BY_ID = {s.id: s for s in SKILLS}
assert len(_BY_ID) == len(SKILLS), "duplicate skill id"


def get_skill(skill_id: str) -> Skill | None:
    return _BY_ID.get(skill_id)


def skills_for(grade: str | None = None, country: str | None = None) -> list[Skill]:
    return [s for s in SKILLS
            if (grade is None or s.grade == grade) and (country is None or country in s.countries)]
