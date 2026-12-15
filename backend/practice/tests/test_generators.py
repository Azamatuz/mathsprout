"""Every skill over 1000 seeds: answers verified independently (mostly by
re-reading the printed prompt), checker accepts the canonical answer, numbers
stay in the skill's range, and no sheet has duplicate problems."""
import ast
import math
import re
from decimal import ROUND_HALF_UP, Decimal
from fractions import Fraction

import pytest

from practice.checking import ANSWER_TYPES, check_answer, parse_rational
from practice.skills import SKILLS, get_skill, skills_for
from practice.worksheets import build_problems

SEEDS = range(1000)
SHEET = 12

# --- independent answer computation -------------------------------------------

ARITH = re.compile(r"^(\d+) ([+−×÷]) (\d+) = \?$")
MISSING = re.compile(r"^(\d+) \+ \? = (\d+)$")
BIGGER = re.compile(r"^Which is bigger: (\d+) or (\d+)\?$")
COMPARE = re.compile(r"^(\S+) ○ (\S+)$")
ROUND = re.compile(r"^Round (\d+) to the nearest (10|100)\.$")
COIN_VALUES = {"quarter": 25, "dime": 10, "nickel": 5, "penny": 1, "pennie": 1,
               "loonie": 100, "toonie": 200}


def to_ascii(text: str) -> str:
    return text.replace("\u2212", "-")


def safe_eval(text: str, x=None) -> Fraction:
    """Exact value of a printed expression such as '−3/4 ÷ (−1/2)', '3(x − 2) + 4',
    '10^−3' or '(2^3)^4'. Fractions written a/b are grouped first, so
    '2 ÷ 1/4' means 2 ÷ (1/4). Only + − × ÷ ^, brackets, numbers and x."""
    t = to_ascii(text)
    t = re.sub(r"(\d+)/(\d+)", r"(\1/\2)", t)
    t = t.replace("\u00d7", "*").replace("\u00f7", "/").replace("^", "**")
    t = re.sub(r"(\d)\s*(x|\()", r"\1*\2", t)      # 3x -> 3*x, 3( -> 3*(

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return Fraction(repr(n.value)) if isinstance(n.value, float) else Fraction(n.value)
        if isinstance(n, ast.Name) and n.id == "x":
            return Fraction(x)
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, ast.USub):
            return -ev(n.operand)
        if isinstance(n, ast.BinOp):
            left, right = ev(n.left), ev(n.right)
            if isinstance(n.op, ast.Pow):
                assert right.denominator == 1
                return left ** int(right)
            if isinstance(n.op, ast.Add):
                return left + right
            if isinstance(n.op, ast.Sub):
                return left - right
            if isinstance(n.op, ast.Mult):
                return left * right
            if isinstance(n.op, ast.Div):
                return left / right
        raise AssertionError(f"unexpected syntax in {text!r}: {ast.dump(n)}")

    return ev(ast.parse(t, mode="eval"))


def value(answer: str) -> Fraction:
    """The single exact value of a canonical answer string."""
    vals = set(parse_rational(answer))
    assert len(vals) == 1, f"ambiguous canonical answer {answer!r}"
    return vals.pop()


def money_text(cents):
    return "$%d.%02d" % divmod(cents, 100)


def independent_answer(p) -> str:
    kind = p.parts["kind"]
    if kind == "arith":
        a, op, b = ARITH.match(p.prompt).groups()
        a, b = int(a), int(b)
        assert p.parts["a"] == a and p.parts["b"] == b
        if op == "÷":
            assert a % b == 0, "division must come out even"
            return str(a // b)
        return str({"+": a + b, "−": a - b, "×": a * b}[op])
    if kind == "missing":
        a, total = map(int, MISSING.match(p.prompt).groups())
        return str(total - a)
    if kind == "count":
        return str(p.prompt.count(p.parts["emoji"]))
    if kind == "choose":
        return str(max(map(int, BIGGER.match(p.prompt).groups())))
    if kind == "sequence":
        items = [None if t == "?" else int(t) for t in p.prompt.split(", ")]
        known = [(i, v) for i, v in enumerate(items) if v is not None]
        (i1, v1), (i2, v2) = known[0], known[1]
        step = (v2 - v1) // (i2 - i1)
        blank = items.index(None)
        return str(v1 + step * (blank - i1))
    if kind == "compare":
        shown = COMPARE.match(p.prompt).groups()
        assert shown == (p.parts["a"], p.parts["b"])
        a, b = (Fraction(to_ascii(x)) for x in shown)
        return "<" if a < b else ">" if a > b else "="
    if kind == "round":
        n, place = map(int, ROUND.match(p.prompt).groups())
        q = (Decimal(n) / place).quantize(Decimal(1), rounding=ROUND_HALF_UP)
        return str(int(q) * place)
    if kind == "coins":
        words = p.prompt.removeprefix("How much money? ").split(", ")
        total = 0
        for w in words:
            count, name = w.split(" ")
            total += int(count) * COIN_VALUES[name.rstrip("s")]
        return money_text(total)
    if kind == "clock":
        return f"{p.parts['hour']}:{p.parts['minute']:02d}"
    # --- grades 4-8: verified by value, then the canonical answer is returned
    if kind == "expr":
        assert p.prompt.endswith(" = ?")
        assert safe_eval(p.prompt[:-4]) == value(p.answer), p.prompt
        return p.answer
    if kind == "divrem":
        a, b = map(int, re.match(r"^(\d+) ÷ (\d+) = \?$", p.prompt).groups())
        q, r = divmod(a, b)
        assert r > 0
        return f"{q} R {r}"
    if kind == "frac_missing":
        n, d, big_d = map(int, re.match(r"^(\d+)/(\d+) = \?/(\d+)$", p.prompt).groups())
        assert Fraction(int(p.answer), big_d) == Fraction(n, d)
        return p.answer
    if kind == "evaluate":
        text, x = re.match(r"^Find (.+) when x = (\d+)\.$", p.prompt).groups()
        return str(safe_eval(text, int(x)))
    if kind == "equation":
        left, right = p.prompt.split(" = ")
        x = value(p.answer)
        assert safe_eval(left, x) == safe_eval(right, x), f"{p.prompt} not true for x = {x}"
        assert safe_eval(left, x + 1) != safe_eval(right, x + 1), f"{p.prompt} has many solutions"
        return p.answer
    if kind == "exp_rule":
        left, right = p.prompt.split(" = ")
        base = int(right.removesuffix("^?"))
        assert safe_eval(left) == Fraction(base) ** int(p.answer)
        return p.answer
    if kind == "sqrt":
        n = int(re.match(r"^√(\d+) = \?$", p.prompt).group(1))
        root = math.isqrt(n)
        assert root * root == n
        return str(root)
    if kind == "sci_exp":
        standard, mantissa = re.match(r"^(\S+) = (\S+) × 10\^\?$", p.prompt).groups()
        assert 1 <= Decimal(mantissa) < 10
        assert Decimal(mantissa).scaleb(int(p.answer)) == Decimal(standard)
        return p.answer
    if kind == "ratio":
        terms = [p.answer if t == "?" else t for t in re.split(r" : | = ", p.prompt)]
        a, b, c, d = map(int, terms)
        assert a * d == b * c
        return p.answer
    if kind == "percent":
        pct, n = map(int, re.match(r"^(\d+)% of (\d+) = \?$", p.prompt).groups())
        return str(Fraction(pct * n, 100))
    if kind == "percent_change":
        word, n, pct = re.match(r"^(Increase|Decrease) (\d+) by (\d+)%\.$", p.prompt).groups()
        factor = 100 + int(pct) if word == "Increase" else 100 - int(pct)
        return str(Fraction(int(n) * factor, 100))
    if kind in ("gcf", "lcm"):
        which, a, b = re.match(r"^(GCF|LCM) of (\d+) and (\d+) = \?$", p.prompt).groups()
        return str((math.gcd if which == "GCF" else math.lcm)(int(a), int(b)))
    if kind == "triangle":
        numbers = list(map(int, re.findall(r"\d+", p.prompt)))
        sides = {k: p.parts[k] for k in "abc"}
        assert sorted(v for v in sides.values() if v is not None) == sorted(numbers)
        missing = [k for k, v in sides.items() if v is None]
        assert len(missing) == 1, "parts must not reveal the missing side"
        sides[missing[0]] = int(p.answer)
        assert sides["a"] ** 2 + sides["b"] ** 2 == sides["c"] ** 2
        return p.answer
    if kind == "slope":
        x1, y1, x2, y2 = map(int, re.findall(r"-?\d+", to_ascii(p.prompt)))
        return str(Fraction(y2 - y1, x2 - x1))
    if kind == "frac_to_dec":
        whole, n, d = re.match(r"^Write (?:(\d+) )?(\d+)/(\d+) as a decimal\.$", p.prompt).groups()
        exact = int(whole or 0) + Fraction(int(n), int(d))
        assert exact.denominator != 1 and Fraction(Decimal(p.answer)) == exact
        return p.answer
    if kind == "linear_table":
        pairs = [(int(x), int(to_ascii(y))) for x, y in re.findall(r"x = (\d+) → y = (\S+?)[;.]", p.prompt)]
        (x1, y1), (x2, y2), (x3, y3) = pairs
        assert y2 - y1 == y3 - y2, "the table must be linear"
        slope = y2 - y1
        ask = int(re.search(r"What is y when x = (\d+)\?$", p.prompt).group(1))
        return str(y1 + slope * (ask - x1))
    if kind == "circle":
        nums_ = [Decimal(n) for n in re.findall(r"\d+(?:\.\d+)?", p.prompt)]
        ask = p.parts["ask"]
        if ask == "r_to_d":
            return str(int(nums_[0]) * 2)
        if ask == "d_to_r":
            return str(int(nums_[0]) // 2)
        if ask == "circ_d":
            return str((nums_[0] * Decimal("3.14")).normalize())
        if ask == "circ_r":
            return str((2 * nums_[0] * Decimal("3.14")).normalize())
        angles = [int(a) for a in re.findall(r"(\d+)°", p.prompt)]
        assert sum(angles) < 360
        return str(360 - sum(angles))
    if kind == "stats":
        measure, listed = re.match(r"^Find the (mean|median|mode|range) of (.+)\.$", p.prompt).groups()
        data = [int(n) for n in listed.split(", ")]
        if measure == "mean":
            v = Fraction(sum(data), len(data))
        elif measure == "median":
            s = sorted(data)
            m = len(s) // 2
            v = Fraction(s[m]) if len(s) % 2 else Fraction(s[m - 1] + s[m], 2)
        elif measure == "mode":
            from collections import Counter
            counts = Counter(data).most_common()
            assert counts[0][1] >= 2 and (len(counts) == 1 or counts[1][1] < counts[0][1]), "one mode"
            v = Fraction(counts[0][0])
        else:
            v = Fraction(max(data) - min(data))
        assert value(p.answer) == v
        return p.answer
    raise AssertionError(f"no verifier for kind {kind}")


# --- per-skill range rules -----------------------------------------------------

def _ab(p):
    return p.parts.get("a"), p.parts.get("b")


def _frac_ok(p):
    a, b = (Fraction(x) for x in (p.parts["a"], p.parts["b"]))
    (n1, d1), (n2, d2) = (map(int, x.split("/")) for x in (p.parts["a"], p.parts["b"]))
    return ({d1, d2} <= {2, 3, 4, 6, 8} and 0 < a < 1 and 0 < b < 1 and (n1 == n2 or d1 == d2))


def _coins_ok(p, allowed):
    names = {c["name"] for c in p.parts["coins"]}
    return names <= allowed and sum(c["count"] for c in p.parts["coins"]) >= 2


def nums(p) -> list[Fraction]:
    """Every number printed in the prompt; a minus sign counts only when it is
    attached to the number (−7), not when it is an operator (5 − 3)."""
    return [Fraction(to_ascii(n)) for n in re.findall(r"[\u2212-]?\d+(?:\.\d+)?", p.prompt)]


def _decimals_ok(p, places=2):
    return all(len(t.split(".")[1]) <= places for t in re.findall(r"\d+\.\d+", p.prompt))


RANGES = {
    "k.count.objects": lambda p: 1 <= p.parts["count"] <= 20,
    "k.compare.bigger": lambda p: len(set(p.parts["options"])) == 2 and all(0 <= x <= 10 for x in p.parts["options"]),
    "k.add.within5": lambda p: min(_ab(p)) >= 0 and sum(_ab(p)) <= 5,
    "k.sub.within5": lambda p: 0 <= p.parts["b"] <= p.parts["a"] <= 5,
    "k.add.within10": lambda p: min(_ab(p)) >= 0 and sum(_ab(p)) <= 10,
    "g1.add.within20": lambda p: min(_ab(p)) >= 0 and sum(_ab(p)) <= 20,
    "g1.sub.within20": lambda p: 0 <= p.parts["b"] <= p.parts["a"] <= 20,
    "g1.add.missing": lambda p: 0 <= p.parts["a"] <= p.parts["total"] <= 20,
    "g1.add.tens": lambda p: all(x % 10 == 0 and x >= 10 for x in _ab(p)) and sum(_ab(p)) <= 100,
    "g1.compare.100": lambda p: all(0 <= int(x) <= 100 for x in _ab(p)),
    "g2.add.2digit.noregroup": lambda p: all(10 <= x <= 99 for x in _ab(p))
        and p.parts["a"] % 10 + p.parts["b"] % 10 < 10 and sum(_ab(p)) <= 99,
    "g2.add.2digit.regroup": lambda p: all(10 <= x <= 99 for x in _ab(p))
        and p.parts["a"] % 10 + p.parts["b"] % 10 >= 10 and sum(_ab(p)) <= 99,
    "g2.sub.2digit.noregroup": lambda p: 10 <= p.parts["b"] < p.parts["a"] <= 99
        and p.parts["a"] % 10 >= p.parts["b"] % 10,
    "g2.sub.2digit.regroup": lambda p: 10 <= p.parts["b"] < p.parts["a"] <= 99
        and p.parts["a"] % 10 < p.parts["b"] % 10,
    "g2.add.3digit": lambda p: all(100 <= x <= 999 for x in _ab(p)) and sum(_ab(p)) <= 999,
    "g2.skipcount": lambda p: all(x is None or 0 <= x < 200 for x in p.parts["items"])
        and p.parts["items"].count(None) == 1,
    "g2.money.coins.us": lambda p: _coins_ok(p, {"quarter", "dime", "nickel", "penny"}),
    "g2.money.coins.ca": lambda p: _coins_ok(p, {"toonie", "loonie", "quarter", "dime", "nickel"})
        and sum(c["cents"] * c["count"] for c in p.parts["coins"]) % 5 == 0,
    "g2.time.5min": lambda p: 1 <= p.parts["hour"] <= 12 and p.parts["minute"] % 5 == 0
        and 0 <= p.parts["minute"] < 60,
    "g3.mul.facts": lambda p: all(0 <= x <= 10 for x in _ab(p)),
    "g3.div.facts": lambda p: 1 <= p.parts["b"] <= 10 and 0 <= p.parts["a"] // p.parts["b"] <= 10,
    "g3.mul.tens": lambda p: sorted(_ab(p), key=lambda x: x % 10 == 0)[0] in range(2, 10)
        and max(_ab(p)) % 10 == 0 and max(_ab(p)) <= 90,
    "g3.round.10_100": lambda p: 100 <= p.parts["n"] <= 999 and p.parts["place"] in (10, 100),
    "g3.addsub.1000": lambda p: 100 <= p.parts["a"] <= 999
        and 0 <= int(p.answer) <= 1000,
    "g3.frac.compare": _frac_ok,
    # grades 4-8
    "g4.addsub.multidigit": lambda p: all(1000 <= x <= 99999 for x in _ab(p)) and int(p.answer) >= 0,
    "g4.mul.2x1": lambda p: 12 <= p.parts["a"] <= 99 and 2 <= p.parts["b"] <= 9,
    "g4.mul.2x2": lambda p: all(11 <= x <= 99 for x in _ab(p)),
    "g4.div.remainder": lambda p: 2 <= p.parts["b"] <= 9 and 10 <= p.parts["a"] // p.parts["b"] <= 120,
    "g4.frac.equivalent": lambda p: p.parts["n"] < p.parts["d"] and p.parts["D"] <= 60,
    "g4.frac.addsub.like": lambda p: len(set(nums(p)[1::2])) == 1 and value(p.answer) > 0,
    "g4.dec.compare": lambda p: all(0 < n < 11 for n in nums(p)) and _decimals_ok(p),
    "g5.mul.3x2": lambda p: 101 <= p.parts["a"] <= 999 and 11 <= p.parts["b"] <= 99,
    "g5.div.2digit": lambda p: 11 <= p.parts["b"] <= 49 and 12 <= int(p.answer) <= 99,
    "g5.frac.addsub.unlike": lambda p: all(n > 0 for n in nums(p)) and value(p.answer) > 0,
    "g5.frac.times.whole": lambda p: all(0 < n <= 12 for n in nums(p)) and value(p.answer) > 0,
    "g5.dec.addsub": lambda p: 0 <= value(p.answer) <= 200 and _decimals_ok(p),
    "g5.dec.mul": lambda p: all(0 < n <= 12 for n in nums(p)),
    "g5.order.ops": lambda p: 0 <= int(p.answer) and all(0 < n <= 200 for n in nums(p)),
    "g6.frac.divide": lambda p: value(p.answer) > 0 and all(0 < n <= 10 for n in nums(p)),
    "g6.ratio.missing": lambda p: all(1 <= t <= 108 for t in p.parts["terms"] if t is not None),
    "g6.percent.of": lambda p: p.parts["n"] <= 400 and value(p.answer).denominator == 1,
    "g6.int.compare": lambda p: all(-20 <= n <= 20 for n in nums(p)),
    "g6.expr.evaluate": lambda p: 1 <= p.parts["x"] <= 10 and int(p.answer) >= 0,
    "g6.exponents": lambda p: 0 <= int(p.answer) <= 1_000_000,
    "g6.gcf.lcm": lambda p: all(2 <= p.parts[k] <= 96 for k in "ab"),
    "g7.int.addsub": lambda p: all(-20 <= n <= 20 for n in nums(p)) and any(n < 0 for n in nums(p)),
    "g7.int.muldiv": lambda p: all(-144 <= n <= 144 for n in nums(p)) and (
        any(n < 0 for n in nums(p)) or value(p.answer) < 0),
    "g7.eq.onestep": lambda p: abs(int(p.answer)) <= 144,
    "g7.eq.twostep": lambda p: abs(int(p.answer)) <= 10,
    "g7.percent.change": lambda p: value(p.answer).denominator == 1 and value(p.answer) > 0,
    "g7.rational.ops": lambda p: all(abs(n) <= 10 for n in nums(p)),
    "g7.frac.to.dec": lambda p: p.parts["d"] in (2, 4, 5, 8, 10, 20, 25) and 0 < value(p.answer) < 6,
    "g7.linear.table": lambda p: 2 <= p.parts["rows"][1][1] - p.parts["rows"][0][1] <= 9 and 0 < int(p.answer) <= 120,
    "g7.circles": lambda p: 0 < value(p.answer) <= 360,
    "g7.stats.central": lambda p: 5 <= len(p.parts["data"]) <= 7 and all(1 <= n <= 20 for n in p.parts["data"]),
    "g8.eq.multistep": lambda p: abs(int(p.answer)) <= 10,
    "g8.squares.roots": lambda p: 1 <= int(p.answer) <= 400,
    "g8.exp.rules": lambda p: 0 < int(p.answer) <= 25,
    "g8.sci.notation": lambda p: all(Fraction(1, 100000) <= abs(n) <= 10_000_000 for n in nums(p) if n),
    "g8.pythagorean": lambda p: all(v is None or v <= 60 for v in (p.parts["a"], p.parts["b"], p.parts["c"]))
        and int(p.answer) <= 60,
    "g8.slope": lambda p: all(-9 <= c <= 9 for c in p.parts["p1"] + p.parts["p2"]),
}

MIXED = [s for s in SKILLS if s.id.endswith(".mixed")]
REGULAR = [s for s in SKILLS if not s.id.endswith(".mixed")]


def _fits(skill, p) -> bool:
    """Does a mixed-review problem satisfy this sibling skill's range rule?"""
    try:
        return bool(RANGES[skill.id](p))
    except (KeyError, TypeError, ValueError, AssertionError):  # a problem of another kind
        return False


def test_every_regular_skill_has_a_range_rule():
    assert {s.id for s in REGULAR} == set(RANGES)


@pytest.mark.parametrize("skill", SKILLS, ids=lambda s: s.id)
def test_skill_over_1000_seeds(skill):
    siblings = [s for s in REGULAR if s.grade == skill.grade]
    for seed in SEEDS:
        problems = build_problems(skill, seed, SHEET)
        assert len(problems) == SHEET
        keys = [p.dedupe_key() for p in problems]
        assert len(set(keys)) == SHEET, f"duplicate problem on seed {seed}"
        for p in problems:
            assert p.answer_type in ANSWER_TYPES
            assert p.answer == independent_answer(p), f"seed {seed}: {p.prompt} -> {p.answer}"
            assert check_answer(p.answer, p), f"checker rejects canonical {p.answer!r}"
            if skill in MIXED:
                assert any(_fits(s, p) for s in siblings), f"out of range: {p.prompt}"
            else:
                assert RANGES[skill.id](p), f"out of range: {p.prompt}"


@pytest.mark.parametrize("skill", SKILLS, ids=lambda s: s.id)
def test_same_seed_same_sheet(skill):
    a = build_problems(skill, 4242, SHEET)
    b = build_problems(skill, 4242, SHEET)
    assert [p.dedupe_key() for p in a] == [p.dedupe_key() for p in b]
    assert [p.answer for p in a] == [p.answer for p in b]


def test_different_seeds_differ():
    skill = get_skill("g3.mul.facts")
    assert [p.prompt for p in build_problems(skill, 1, SHEET)] != [p.prompt for p in build_problems(skill, 2, SHEET)]


def test_mixed_review_draws_several_skills():
    skill = get_skill("g1.mixed")
    types = {p.answer_type for seed in range(20) for p in build_problems(skill, seed, SHEET)}
    assert types == {"int", "comparison"}


def test_mixed_review_excludes_country_specific_skills():
    kinds = {p.parts["kind"] for seed in range(200) for p in build_problems(get_skill("g2.mixed"), seed, SHEET)}
    assert "coins" not in kinds


def test_safe_eval():
    assert safe_eval("2 \u00f7 1/4") == 8
    assert safe_eval("\u22123/4 \u00d7 (\u22121/2)") == Fraction(3, 8)
    assert safe_eval("3(x \u2212 2) + 4", x=5) == 13
    assert safe_eval("4.5 \u00d7 10^\u22123") == Fraction(45, 10000)
    assert safe_eval("(2^3)^4") == 2 ** 12


def test_catalog_shape():
    for grade in ["K", "1", "2", "3", "4", "5", "6", "7", "8"]:
        # Grade 7 has 10: the four Saskatchewan Grade 7 topics added in generator v3.
        assert 5 <= len(skills_for(grade, "US")) - 1 <= 10, f"grade {grade} should have 5-10 skills + mixed"
    assert {s.id for s in skills_for("2", "CA")} >= {"g2.money.coins.ca"}
    assert "g2.money.coins.us" not in {s.id for s in skills_for("2", "CA")}


def test_times_tables_are_mostly_2_to_10():
    """About 1 problem in 12 uses 0 or 1 (it was about 1 in 3)."""
    skill = get_skill("g3.mul.facts")
    problems = [p for seed in range(400) for p in build_problems(skill, seed, SHEET)]
    easy = sum(1 for p in problems if {0, 1} & set(_ab(p))) / len(problems)
    assert 0.04 < easy < 0.14, easy


def test_old_sheets_keep_their_problems():
    """Sheets made before generator v2 are rebuilt exactly as they were."""
    skill = get_skill("g3.mul.facts")
    old = [p.prompt for p in build_problems(skill, 123456, SHEET, version=1)]
    assert old[:3] == ["5 × 8 = ?", "2 × 5 = ?", "4 × 8 = ?"]
    assert old != [p.prompt for p in build_problems(skill, 123456, SHEET)]


def test_old_mixed_review_sheets_keep_their_problems():
    """Grade 7 mixed review gained four skills in v3; sheets made before stay the same."""
    skill = get_skill("g7.mixed")
    new_ids = {s.id for s in SKILLS if s.since == 3}
    assert new_ids == {"g7.frac.to.dec", "g7.linear.table", "g7.circles", "g7.stats.central"}
    old_kinds = {p.parts["kind"] for seed in range(300) for p in build_problems(skill, seed, SHEET, version=2)}
    assert not old_kinds & {"frac_to_dec", "linear_table", "circle", "stats"}
    new_kinds = {p.parts["kind"] for seed in range(300) for p in build_problems(skill, seed, SHEET)}
    assert new_kinds >= {"frac_to_dec", "linear_table", "circle", "stats"}
