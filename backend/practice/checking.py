"""Answer normalisation and comparison. Plain Python, server side only.

`evaluate()` returns a CheckResult (correct / skipped / feedback code);
`check_answer()` is the simple boolean wrapper used by tests.

Accepted forms per answer type are documented on each `_check_*` function and
exercised by practice/tests/test_checking.py.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from fractions import Fraction
from math import gcd

ANSWER_TYPES = (
    "int", "integer", "decimal", "fraction", "mixed", "remainder",
    "equation", "expression_value", "comparison", "time", "money", "measure",
)


@dataclass(frozen=True)
class CheckResult:
    correct: bool
    skipped: bool = False
    feedback: str | None = None  # e.g. "not_simplified" -> "Right! Can you simplify it?"


# --- normalisation helpers ------------------------------------------------------

# Unicode minus, en dash, em dash, full-width hyphen -> ASCII "-"
_MINUS = str.maketrans({"−": "-", "–": "-", "—": "-", "－": "-"})
# Regular, no-break, narrow no-break and thin spaces (French-Canadian thousands separators)
_SPACES = re.compile(r"[\s   ]+")

_INT = re.compile(r"^[+-]?\d+$")
_THOUSANDS = re.compile(r"^[+-]?[1-9]\d{0,2}(,\d{3})+$")   # 1,234 / 12,345,678
_DECIMAL = re.compile(r"^[+-]?(\d+\.?\d*|\.\d+)$")         # 3 / 3. / 3.5 / .5
_FRACTION = re.compile(r"^([+-]?\d+)/([+-]?\d+)$")
_MIXED = re.compile(r"^([+-]?)(\d+) (\d+)/(\d+)$")


def _basic(s: str | None) -> str:
    """Lowercase, unify minus signs, collapse whitespace to single spaces, trim."""
    s = (s or "").translate(_MINUS).lower()
    return _SPACES.sub(" ", s).strip()


def _compact(s: str | None) -> str:
    """Like _basic but with every space removed."""
    return _basic(s).replace(" ", "")


# Space as a thousands separator (French-Canadian style): 1 234 / 12 345,5
_SPACE_THOUSANDS = re.compile(r"^[+-]?\d{1,3}( \d{3})+([.,]\d+)?$")


def _number_text(s: str | None) -> str | None:
    """Normalise a typed number, removing only *meaningful* spaces: after a
    sign ('- 5'), around a slash ('3 / 4') and between thousands groups
    ('1 234'). Any other space makes it not a single number ('1 2', '1 1/12'),
    so None is returned."""
    s = _basic(s)
    s = re.sub(r"^([+-]) +", r"\1", s)
    s = re.sub(r" */ *", "/", s)
    if " " in s:
        if not _SPACE_THOUSANDS.match(s):
            return None
        s = s.replace(" ", "")
    return s


def parse_int(s: str | None) -> int | None:
    """'007' -> 7, '1,234' / '1 234' -> 1234, '-5' -> -5. Anything else -> None."""
    s = _number_text(s)
    if s is None:
        return None
    if _THOUSANDS.match(s):
        s = s.replace(",", "")
    return int(s) if _INT.match(s) else None


def decimal_candidates(s: str | None) -> list[Decimal]:
    """All sensible readings of a typed decimal.

    A lone comma may be a French-Canadian decimal comma ('3,5' = 3.5) or a
    thousands separator ('1,250' = 1250); both readings are returned and the
    caller accepts the answer if either matches.
    """
    s = _number_text(s)
    if s is None:
        return []
    if "," in s and "." in s:
        texts = [s.replace(",", "")]           # 1,234.5
    elif "," in s:
        texts = []
        if _THOUSANDS.match(s):
            texts.append(s.replace(",", ""))
        if s.count(",") == 1:
            texts.append(s.replace(",", "."))
    else:
        texts = [s]
    out = []
    for t in texts:
        if _DECIMAL.match(t):
            try:
                out.append(Decimal(t))
            except InvalidOperation:  # pragma: no cover - regex already guards this
                pass
    return out


def parse_fraction(s: str | None) -> tuple[Fraction, int, int] | None:
    """'3/4' -> (Fraction(3, 4), 3, 4). Whole numbers count as n/1."""
    s = _number_text(s)
    if s is None:
        return None
    m = _FRACTION.match(s)
    if m:
        num, den = int(m.group(1)), int(m.group(2))
        if den == 0:
            return None
        return Fraction(num, den), num, den
    n = parse_int(s)
    return (Fraction(n), n, 1) if n is not None else None


def parse_mixed(s: str | None) -> Fraction | None:
    """'1 1/2' -> 3/2, '-2 3/4' -> -11/4."""
    m = _MIXED.match(_basic(s))
    if not m:
        return None
    sign, whole, num, den = m.group(1), int(m.group(2)), int(m.group(3)), int(m.group(4))
    if den == 0:
        return None
    value = whole + Fraction(num, den)
    return -value if sign == "-" else value


def parse_rational(s: str | None) -> list[Fraction]:
    """Every exact-number reading: int, decimal, fraction or mixed number."""
    out: list[Fraction] = []
    mixed = parse_mixed(s)
    if mixed is not None:
        out.append(mixed)
    frac = parse_fraction(s)
    if frac is not None:
        out.append(frac[0])
    out.extend(Fraction(d) for d in decimal_candidates(s))
    return out


# --- per-type checkers ----------------------------------------------------------

def _check_int(given: str, expected: str, **_) -> CheckResult:
    """Exact integer: '7' == '007' == '+7'; '1,234' and '1 234' ok; '7.0' is not."""
    g = parse_int(given)
    return CheckResult(g is not None and g == int(expected))


def _check_decimal(given: str, expected: str, **_) -> CheckResult:
    """'0.5' == '0.50' == '.5' == '0,5'."""
    exp = Decimal(expected)
    return CheckResult(any(c == exp for c in decimal_candidates(given)))


def _check_fraction(given: str, expected: str, require_simplest: bool = False, **_) -> CheckResult:
    """'2/4' == '1/2' (unless the skill requires simplest form); '4/2' == '2'."""
    parsed = parse_fraction(given)
    exp = parse_fraction(expected)
    if parsed is None or exp is None or parsed[0] != exp[0]:
        return CheckResult(False)
    _, num, den = parsed
    if require_simplest and (gcd(num, den) != 1 or den < 0):
        # Same value, not in lowest terms. Counted as not correct for a skill
        # whose goal is simplifying; the UI says "Right! Can you simplify it?"
        return CheckResult(False, feedback="not_simplified")
    return CheckResult(True)


def _check_mixed(given: str, expected: str, **_) -> CheckResult:
    """'1 1/2' == '3/2' == '1.5'."""
    exp = parse_rational(expected)[0]
    return CheckResult(exp in parse_rational(given))


def _check_expression_value(given: str, expected: str, **_) -> CheckResult:
    """Any exact number equal to the expected value."""
    exp = parse_rational(expected)[0]
    return CheckResult(exp in parse_rational(given))


_REMAINDER = re.compile(r"^([+-]?\d+)r(\d+)$")


def _check_remainder(given: str, expected: str, **_) -> CheckResult:
    """'12 R 3' == '12r3' == '12 r 3' == '12R3'. Plain '12' is ok when the remainder is 0."""
    m_exp = _REMAINDER.match(_compact(expected))
    q_exp, r_exp = int(m_exp.group(1)), int(m_exp.group(2))
    g = _compact(given)
    m = _REMAINDER.match(g)
    if m:
        return CheckResult(int(m.group(1)) == q_exp and int(m.group(2)) == r_exp)
    n = parse_int(g)
    return CheckResult(r_exp == 0 and n == q_exp)


_EQ_LEFT = re.compile(r"^[a-z]=(.+)$")
_EQ_RIGHT = re.compile(r"^(.+)=[a-z]$")


def _check_equation(given: str, expected: str, **_) -> CheckResult:
    """'5' == 'x=5' == 'x = 5' == '5 = x'. The value may be a fraction or decimal."""
    exp_text = _compact(expected)
    m = _EQ_LEFT.match(exp_text)
    exp = parse_rational(m.group(1) if m else exp_text)[0]
    g = _compact(given)
    m = _EQ_LEFT.match(g) or _EQ_RIGHT.match(g)
    if m:
        g = m.group(1)
    return CheckResult(exp in parse_rational(g))


_COMPARISON = {"<": "<", ">": ">", "=": "=", "==": "=", "＜": "<", "＞": ">", "＝": "="}


def _check_comparison(given: str, expected: str, **_) -> CheckResult:
    """'<', '>' or '=' (full-width forms ok)."""
    return CheckResult(_COMPARISON.get(_compact(given)) == _COMPARISON[expected])


_TIME = re.compile(r"^(\d{1,2})[:h](\d{2})(am|pm|a\.m\.|p\.m\.)?$")


def _parse_time(s: str) -> tuple[int, int] | None:
    m = _TIME.match(_compact(s))
    if not m:
        return None
    hour, minute = int(m.group(1)), int(m.group(2))
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return hour % 12, minute   # clock-face times: 3:25 == 15:25; 12:00 == 0:00


def _check_time(given: str, expected: str, **_) -> CheckResult:
    """'3:25' == '03:25' == '3h25' (Québec style) == '3:25 pm'."""
    g = _parse_time(given)
    return CheckResult(g is not None and g == _parse_time(expected))


_CENTS = re.compile(r"^(\d+)(¢|c|cents?)$")
_DOLLARS = re.compile(r"^\$?(\d*)(?:[.,](\d{1,2}))?\$?$")


def money_cents_candidates(s: str | None) -> set[int]:
    """Readings of a money answer, in cents.

    '125¢' / '125 cents' -> 125; '$1.25' / '1.25' / '1,25 $' -> 125;
    a bare whole number like '85' could mean cents or dollars -> {85, 8500}.
    """
    s = _compact(s)
    if not s:
        return set()
    m = _CENTS.match(s)
    if m:
        return {int(m.group(1))}
    m = _DOLLARS.match(s)
    if not m or (m.group(1) == "" and m.group(2) is None):
        return set()
    dollars = int(m.group(1) or 0)
    if m.group(2) is not None:
        frac = m.group(2)
        cents = int(frac) * (10 if len(frac) == 1 else 1)
        return {dollars * 100 + cents}
    if "$" in s:
        return {dollars * 100}
    return {dollars, dollars * 100}  # bare whole number: ambiguous


def _check_money(given: str, expected: str, **_) -> CheckResult:
    """Expected is canonical ('$0.85', '$1.04'; '85¢' also parses). The web UI
    always sends '0.85'-style values; the rules below matter for typed input
    (API, future apps). A bare whole number is accepted
    as cents only when the amount is under $1, and as dollars only for whole
    dollar amounts - so '104' is not accepted for $1.04."""
    (exp,) = money_cents_candidates(expected)
    g = _compact(given)
    cands = money_cents_candidates(g)
    if _INT.match(g):  # bare number: pick the reading that is sensible
        n = int(g)
        sensible = set()
        if exp < 100:
            sensible.add(n)
        if exp % 100 == 0:
            sensible.add(n * 100)
        cands = sensible
    return CheckResult(exp in cands)


_UNIT = re.compile(r"\s*(cm|centimet(?:er|re)s?|°|degrees?|deg)\.?$", re.IGNORECASE)


def _check_measure(given: str, expected: str, **_) -> CheckResult:
    """A measurement or a data value: '12.56' == '12.56 cm', '120' == '120°' == '120 degrees',
    '13.5' == '13 1/2' == '27/2' == '13,5'. Only the unit words above may follow the number."""
    g = _UNIT.sub("", (given or "").strip())
    return CheckResult(_check_decimal(g, expected).correct or _check_expression_value(g, expected).correct)


_CHECKERS = {
    "int": _check_int,
    "integer": _check_int,        # same rule; negatives are allowed by parse_int
    "decimal": _check_decimal,
    "fraction": _check_fraction,
    "mixed": _check_mixed,
    "remainder": _check_remainder,
    "equation": _check_equation,
    "expression_value": _check_expression_value,
    "comparison": _check_comparison,
    "time": _check_time,
    "money": _check_money,
    "measure": _check_measure,
}


def evaluate(given: str | None, expected: str, answer_type: str, require_simplest: bool = False) -> CheckResult:
    """Check one typed answer against the canonical expected answer."""
    if not _compact(given):
        return CheckResult(False, skipped=True)
    try:
        checker = _CHECKERS[answer_type]
    except KeyError:
        raise ValueError(f"Unknown answer_type {answer_type!r}") from None
    return checker(given, expected, require_simplest=require_simplest)


def check_answer(given: str | None, problem, answer_type: str | None = None,
                 require_simplest: bool = False) -> bool:
    """Boolean convenience wrapper: is `given` correct for `problem`?"""
    return evaluate(given, problem.answer, answer_type or problem.answer_type, require_simplest).correct


def format_money(cents: int) -> str:
    """Canonical money string, always dollars: '$0.85', '$1.04'.
    Matches the UI's cash-register input, which sends '0.85'."""
    return f"${cents // 100}.{cents % 100:02d}"
