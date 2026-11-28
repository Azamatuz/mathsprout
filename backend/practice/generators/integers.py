"""Integers and rational numbers with negatives (grades 6-7)."""
from decimal import Decimal
from fractions import Fraction

from ..problem import Problem
from .common import compare_symbol
from .fmt import DIVIDE, MINUS, TIMES, dec_text, expr, frac_text, neg, par


def compare_integers(rng) -> Problem:
    a = rng.randint(-20, 20)
    b = a if rng.random() < 0.1 else rng.randint(-20, 20)
    return Problem(
        prompt=f"{neg(a)} ○ {neg(b)}",
        answer=compare_symbol(a, b),
        parts={"kind": "compare", "a": neg(a), "b": neg(b)},
    )


def _with_negative(rng, low, high):
    """Two numbers in [low, high], at least one of them negative."""
    while True:
        a, b = rng.randint(low, high), rng.randint(low, high)
        if a < 0 or b < 0:
            return a, b


def int_addsub(rng) -> Problem:
    a, b = _with_negative(rng, -20, 20)
    if rng.random() < 0.5:
        return expr(f"{neg(a)} + {par(b)}", str(a + b))
    return expr(f"{neg(a)} {MINUS} {par(b)}", str(a - b))


def int_muldiv(rng) -> Problem:
    if rng.random() < 0.5:
        a, b = _with_negative(rng, -12, 12)
        return expr(f"{neg(a)} {TIMES} {par(b)}", str(a * b))
    while True:
        b = rng.choice([n for n in range(-12, 13) if n != 0])
        q = rng.randint(-12, 12)
        if b < 0 or q < 0:
            break
    return expr(f"{neg(b * q)} {DIVIDE} {par(b)}", str(q))


def _proper_fraction(rng) -> Fraction:
    d = rng.choice([2, 3, 4, 5, 6, 8])
    return Fraction(rng.choice([n for n in range(1 - d, d) if n != 0]), d)


def rational_ops(rng) -> Problem:
    """Fractions or decimals with negatives: −1/2 + 3/4, −0.5 × 1.2."""
    op = rng.choice(["+", "-", "*", "/"])
    if rng.random() < 0.5:
        a, b = _proper_fraction(rng), _proper_fraction(rng)
        value = {"+": a + b, "-": a - b, "*": a * b, "/": a / b}[op]
        answer = frac_text(value)
    else:
        op = op if op != "/" else "*"
        a = Decimal(rng.choice([n for n in range(-99, 100) if n])) / 10
        b = Decimal(rng.choice([n for n in range(-99, 100) if n])) / 10
        value = {"+": a + b, "-": a - b, "*": a * b}[op]
        answer = dec_text(value)
    symbol = {"+": "+", "-": MINUS, "*": TIMES, "/": DIVIDE}[op]
    return expr(f"{neg(a)} {symbol} {par(b)}", answer)
