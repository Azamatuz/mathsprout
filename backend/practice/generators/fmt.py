"""Number formatting shared by generators.

Prompts use a real minus sign (U+2212) for display; canonical answers use the
ASCII "-" (the checker accepts both).
"""
from decimal import Decimal
from fractions import Fraction

from ..problem import Problem

MINUS = "−"
TIMES = "×"
DIVIDE = "÷"


def neg(n) -> str:
    """-7 -> '−7' for prompts. Works for int, Fraction, Decimal and strings of them."""
    s = n if isinstance(n, str) else (frac_text(n) if isinstance(n, Fraction) else dec_text(n) if isinstance(n, Decimal) else str(n))
    return MINUS + s[1:] if s.startswith("-") else s


def par(n) -> str:
    """Wrap negatives in parentheses when they follow an operator: 5 − (−3)."""
    s = neg(n)
    return f"({s})" if s.startswith(MINUS) else s


def frac_text(f: Fraction) -> str:
    """Fraction(3, 4) -> '3/4', Fraction(2) -> '2', Fraction(-1, 2) -> '-1/2'."""
    return str(f)


def mixed_text(f: Fraction) -> str:
    """Fraction(15, 4) -> '3 3/4', Fraction(-3, 2) -> '-1 1/2', Fraction(3, 4) -> '3/4'."""
    if f.denominator == 1:
        return str(f.numerator)
    sign = "-" if f < 0 else ""
    whole, rest = divmod(abs(f.numerator), f.denominator)
    if whole == 0:
        return str(f)
    return f"{sign}{whole} {rest}/{f.denominator}"


def dec_text(d: Decimal) -> str:
    """Plain decimal without trailing zeros or exponent: 3.50 -> '3.5', 4.5E+4 -> '45000'."""
    d = d.normalize()
    text = format(d, "f")
    return "0" if text in ("-0", "") else text


def expr(text: str, answer: str) -> Problem:
    """A 'compute this' problem whose prompt is '<expression> = ?'."""
    return Problem(prompt=f"{text} = ?", answer=answer, parts={"kind": "expr"})
